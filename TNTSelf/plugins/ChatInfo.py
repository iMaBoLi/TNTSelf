from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Groups",
    "Name": "Chat Info",
    "Info": {
        "Help": "To Get Information Of Chats!",
        "Commands": {
            "{CMD}CHInfo": {
                "Help": "To Get Chat Info",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}CHID": {
                "Help": "To Get Chat ID",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}CHProfile": {
                "Help": "To Get Chat Profile",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "info": "**{STR} {} Info:**\n\n**{STR} ID:** ( `{}` )\n**{STR} Title:** ( `{}` )\n**{STR} Username :** ( `{}` )\n\n**{STR} Members Count:** ( `{}` )\n**{STR} Administrators Count:** ( `{}` )\n**{STR} Bots Count:** ( `{}` )\n**{STR} Onlines Count:** ( `{}` )\n**{STR} Banned Count:** ( `{}` )\n**{STR} Kicked Count:** ( `{}` )\n**{STR} Description:** ( `{}` )",
    "id": "**{STR} {} ID:** ( `{}` )",
    "notprof": "**{STR} {} Profile Photos iS Empty!**",
    "profile": "**{STR} {} Profile Picture!**",
}

@client.Command(command="CH(iNfo|iD|Profile)", chatid=True)
async def chatinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    type = event.pattern_match.group(1).lower()
    cinfo = await event.client.get_entity(event.chatid)
    if isinstance(cinfo, types.Channel):
        info = await event.client(functions.channels.GetFullChannelRequest(cinfo.id))
    else:
        info = await event.client(functions.messages.GetFullChatRequest(cinfo.id))
    info = info.full_chat
    ctype = "Channel" if (hasattr(cinfo, "broadcast") and cinfo.broadcast) else "Group"
    members = getattr(info, "participants_count", None) or "---"
    bans = getattr(info, "banned_count", None) or "---"
    admins = getattr(info, "admins_count", None) or "---"
    kicks = getattr(info, "kicked_count", None) or "---"
    onlines = getattr(info, "online_count", None) or "---"
    bots = len(info.bot_info) if info.bot_info else "---"
    username = f"@{cinfo.username}" if hasattr(cinfo, "username") else "---"
    text = client.getstrings(STRINGS)[type]
    if type == "info":
        text = text.format(ctype, cinfo.id, cinfo.title, username, members, admins, bots, onlines, bans, kicks, (info.about or "---"))
        if isinstance(cinfo.photo, types.ChatPhotoEmpty):
            await event.respond(text)
        else:
            await event.respond(text, file=info.chat_photo)
        await event.delete()
    elif type == "profile":
        if isinstance(cinfo.photo, types.ChatPhotoEmpty):
            await event.edit(client.getstrings(STRINGS)["notprof"].format(ctype))
        else:
            text = text.format(ctype)
            await event.respond(text, file=info.chat_photo)
            await event.delete()
    elif type == "id":
        text = text.format(ctype, cinfo.id)
        await event.edit(text)