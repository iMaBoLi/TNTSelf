from TNTSelf import client
from pyrogram import enums, raw

__NAME__ = "Chat Info"
__INFO__ = {
    "Help": "To Get Information Of Chats!",
    "Commands": {
        "{CMD}CHInfo": {
            "Help": "To Get Chat Info",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        },
        "{CMD}CHID": {
            "Help": "To Get Chat ID",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        },
        "{CMD}CHProfile": {
            "Help": "To Get Chat Profile",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "info": "**{STR} {} Info:**\n\n**{STR} ID:** ( `{}` )\n**{STR} Title:** ( `{}` )\n**{STR} Username :** ( `{}` )\n\n**{STR} Members Count:** ( `{}` )\n**{STR} Administrators Count:** ( `{}` )\n**{STR} Bots Count:** ( `{}` )\n**{STR} Onlines Count:** ( `{}` )\n**{STR} Banned Count:** ( `{}` )\n**{STR} Kicked Count:** ( `{}` )\n**{STR} Description:** ( `{}` )",
    "id": "**{STR} {} ID:** ( `{}` )",
    "notprof": "**{STR} {} Profile Photos IS Empty!**",
    "profile": "**{STR} {} Profile Picture!**",
}

@client.Command(command="CH(iNfo|iD|Profile)", chatid=True)
async def chatinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    type = event.pattern_match.group(1).lower()
    cinfo = await event.client.get_chat(event.chatid)
    info = None
    try:
        peer = await event.client.resolve_peer(cinfo.id)
        if isinstance(peer, raw.types.InputPeerChannel):
            info = (await event.client.invoke(raw.functions.channels.GetFullChannel(channel=peer))).full_chat
        elif isinstance(peer, raw.types.InputPeerChat):
            info = (await event.client.invoke(raw.functions.messages.GetFullChat(chat_id=peer.chat_id))).full_chat
    except Exception:
        info = None
    ctype = "Channel" if cinfo.type == enums.ChatType.CHANNEL else "Group"
    members = getattr(info, "participants_count", None) or cinfo.members_count or "---"
    bans = getattr(info, "banned_count", None) or "---"
    admins = getattr(info, "admins_count", None) or "---"
    kicks = getattr(info, "kicked_count", None) or "---"
    onlines = getattr(info, "online_count", None) or "---"
    bot_info = getattr(info, "bot_info", None)
    bots = len(bot_info) if bot_info else "---"
    about = getattr(info, "about", None) or cinfo.description or "---"
    photo = cinfo.photo.big_file_id if cinfo.photo else None
    username = f"@{cinfo.username}" if cinfo.username else "---"
    text = client.getstrings(STRINGS)[type]
    if type == "info":
        text = text.format(ctype, cinfo.id, cinfo.title, username, members, admins, bots, onlines, bans, kicks, about)
        if not photo:
            await event.respond(text)
        else:
            await event.respond(text, file=photo)
        await event.delete()
    elif type == "profile":
        if not photo:
            await event.edit(client.getstrings(STRINGS)["notprof"].format(ctype))
        else:
            text = text.format(ctype)
            await event.respond(text, file=photo)
            await event.delete()
    elif type == "id":
        text = text.format(ctype, cinfo.id)
        await event.edit(text)