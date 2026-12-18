from TNTSelf import client
from pyrogram import enums, raw
from pyrogram.errors import FloodWait

__NAME__ = "Invite VC"
__INFO__ = {
    "Help": "To Invite Users To Voice Chat!",
    "Commands": {
        "{CMD}InviteVc": {
            "Help": "To Invite Users"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notcall": "**{STR} The Voice Chat Is Not Found In This Chat!**",
    "notuser": "**{STR} The Users To Invite In To Voice Chat Is Not Found!**",
    "notflood": "**{STR} The Flood Wait Error Is Coming Please Wait And Try Again ...**",
    "inviting": "**{STR} Inviting** ( `{}` ) **Users To Voice Chat ...**",
    "invited": "**{STR} Invited** ( `{}` ) **Users To Voice Chat Completed!**"
}

@client.Command(command="InviteVc")
async def invitevc(event):
    await event.edit(client.STRINGS["wait"])
    peer = await event.client.resolve_peer(event.chat_id)
    if isinstance(peer, raw.types.InputPeerChannel):
        info = (await event.client.invoke(raw.functions.channels.GetFullChannel(channel=peer))).full_chat
    elif isinstance(peer, raw.types.InputPeerChat):
        info = (await event.client.invoke(raw.functions.messages.GetFullChat(chat_id=peer.chat_id))).full_chat
    else:
        return await event.edit(client.getstrings(STRINGS)["notcall"])
    if not info.call:
        return await event.edit(client.getstrings(STRINGS)["notcall"])
    users = []
    async for member in event.client.get_chat_members(event.chat_id, filter=enums.ChatMembersFilter.RECENT, limit=50):
        if member.user and not member.user.is_bot and not member.user.is_self:
            users.append(await event.client.resolve_peer(member.user.id))
    if not users:
        return await event.edit(client.getstrings(STRINGS)["notuser"])
    await event.edit(client.getstrings(STRINGS)["inviting"].format(len(users)))
    invited = 0
    try:
        await event.client.invoke(raw.functions.phone.InviteToGroupCall(call=info.call, users=users))
        invited = len(users)
    except FloodWait:
        return await event.edit(client.getstrings(STRINGS)["notflood"])
    except:
        pass
    await event.edit(client.getstrings(STRINGS)["invited"].format(invited))