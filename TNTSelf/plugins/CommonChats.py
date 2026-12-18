from TNTSelf import client

__NAME__ = "Common Chats"
__INFO__ = {
    "Help": "To List The Groups And Channels You Share With A User!",
    "Commands": {
        "{CMD}UCommon": {
            "Help": "To List Common Chats With A User",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "empty": "**{STR} You Have No Common Chats With This User!**",
    "list": "**{STR} Common Chats With** ( {} ) **:** ( `{}` )\n\n",
    "error": "**{STR} Could Not Get Common Chats:** `{}`",
}


@client.Command(command="UCommon", userid=True)
async def commonchats(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    strings = client.getstrings(STRINGS)
    try:
        user = await event.client.get_users(event.userid)
        chats = await event.client.get_common_chats(event.userid)
    except Exception as exc:
        return await event.edit(strings["error"].format(str(exc)[:200]))
    if not chats:
        return await event.edit(strings["empty"])
    text = strings["list"].format(client.functions.mention(user), len(chats))
    for number, chat in enumerate(chats[:60], 1):
        name = chat.title or chat.first_name or str(chat.id)
        link = f" · @{chat.username}" if chat.username else ""
        text += f"**{number}.** {name}{link} · `{chat.id}`\n"
    await event.edit(text)
