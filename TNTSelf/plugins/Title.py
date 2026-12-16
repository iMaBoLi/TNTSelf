from pyrogram import enums

from TNTSelf import client

__NAME__ = "Title"
__INFO__ = {
    "Help": "To Set A Custom Title (Rank) For Users In Groups!",
    "Commands": {
        "{CMD}Title <Title>": {
            "Help": "To Set Title For A Replied User",
            "Getid": "Reply To A User Or Write Title <UserID/UserName> <Title>"
        },
        "{CMD}Title <User> <Title>": {
            "Help": "To Set A Custom Title For A User In This Group",
            "Input": {
                "<User>": "UserID Or UserName",
                "<Title>": "Title Text (Max 16 Characters)"
            },
            "Note": "Users who are not admins are promoted with no extra permissions so they can have a title."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notacs": "**{STR} You Do Not Have Access To Set Titles!**",
    "usage": "**{STR} Reply To A User Or Write** `Title <UserID/UserName> <Title>`**!**",
    "long": "**{STR} The Title Is Too Long!** Telegram allows 16 characters.",
    "baduser": "**{STR} User Not Found!** ( `{}` )",
    "done": "**{STR} The Title Of** {} **Was Set To** ( `{}` )**!**",
    "error": "**{STR} Could Not Set The Title For** {}**!**\n**Error:** ( `{}` )"
}


@client.Command(command=r"Title(?:\s+([\s\S]+))?")
async def settitle(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    if not await event.checkAdmin(add_admins=True):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    raw = (event.pattern_match.group(1) or "").strip()
    if event.is_reply:
        target = event.reply_message.sender_id
        title = raw
    else:
        parts = raw.split(None, 1)
        if len(parts) < 2:
            return await event.edit(client.getstrings(STRINGS)["usage"])
        target, title = parts[0], parts[1].strip()
    if not title:
        return await event.edit(client.getstrings(STRINGS)["usage"])
    if len(title) > 16:
        return await event.edit(client.getstrings(STRINGS)["long"])
    try:
        info = await event.client.get_entity(int(target) if str(target).lstrip("-").isdigit() else target)
    except Exception:
        return await event.edit(client.getstrings(STRINGS)["baduser"].format(target))
    mention = client.functions.mention(info)
    try:
        member = await event.client.get_chat_member(event.chat_id, info.id)
        if member.status not in (enums.ChatMemberStatus.OWNER, enums.ChatMemberStatus.ADMINISTRATOR):
            await event.client.promote_chat_member(event.chat_id, info.id)
        await event.client.set_administrator_title(event.chat_id, info.id, title)
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(mention, error))
    await event.edit(client.getstrings(STRINGS)["done"].format(mention, title))
