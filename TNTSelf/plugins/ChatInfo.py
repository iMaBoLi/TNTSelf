from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Groups",
    "Name": "Chat Info",
    "Info": {
        "Help": "To Get Information Of Chats!",
        "Commands": {
            "{CMD}CInfo": {
                "Help": "To Get Chat Info",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "chat": "**{STR} Chat Info:**\n\n**{STR} ID:** ( `{}` )\n**{STR} Title:** ( `{}` )\n**{STR} Username :** ( `{}` )\n\n**{STR} Messages Count:** ( `{}` )\n\n**{STR} Members Count:** ( `{}` )\n**{STR} Administrators Count:** ( `{}` )\n**{STR} Bots Count:** ( `{}` )\n**{STR} Onlines Count:** ( `{}` )\n**{STR} Banned Count:** ( `{}` )\n**{STR} Kicked Count:** ( `{}` )\n**{STR} Description:** ( `{}` )",
}

@client.Command(command="CInfo", chatid=True)
async def chatinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    cinfo = await event.client.get_entity(event.chatid)
    if isinstance(cinfo, types.Channel):
        info = (await event.client(functions.channels.GetFullChannelRequest(cinfo.id))).full_chat
    else:
        info = (await event.client(functions.messages.GetFullChatRequest(cinfo.id))).full_chat
    history = await event.client(functions.messages.GetHistoryRequest(peer=event.chatid, offset_id=0, offset_date=None, add_offset=-0, limit=0, max_id=0, min_id=0, hash=0))
    members = getattr(info, "participants_count", None) or "---"
    bans = getattr(info, "banned_count", None) or "---"
    admins = getattr(info, "admins_count", None) or "---"
    kicks = getattr(info, "kicked_count", None) or "---"
    onlines = getattr(info, "online_count", None) or "---"
    bots = len(info.bot_info) if info.bot_info else "---"
    username = f"@{cinfo.username}" if hasattr(cinfo, "username") else "---"
    chatinfo = client.getstrings(STRINGS)["chat"].format(cinfo.id, cinfo.title, username, history.count, members, admins, bots, onlines, bans, kicks, (info.about or "---"))
    if isinstance(cinfo.photo, types.ChatPhotoEmpty):
        await event.respond(chatinfo)
    else:
        await event.respond(chatinfo, file=info.chat_photo)
    await event.delete()
