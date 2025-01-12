from TNTSelf import client
from telethon import functions, types
from datetime import datetime

__INFO__ = {
    "Category": "Groups",
    "Name": "Get Users",
    "Info": {
        "Help": "To Get Admins And Users List!",
        "Commands": {
            "{CMD}GetAdmins": {
                "Help": "Get Amdins List",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}GetRecents": {
                "Help": "Get Recent Users List",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}GetBots": {
                "Help": "Get Bots List",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}GetBans": {
                "Help": "Get Banned Users List",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
            "{CMD}GetKicks": {
                "Help": "Get Kicked Users List",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notacs": "**{STR} You Do Not Have Access To Get Users In Chat!**",
    "notusers": "**{STR} The {} Users In {}** ( {} ) **Is Not Founded!**",
    "users": "**{STR} {} Users:**\n\n**{STR} {}:** ( {} )\n\n",
}

@client.Command(command="Get(Admins|Recents|Bots|Bans|Kicks)", chatid=True)
async def getusers(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    ftype = event.pattern_match.group(1).title()
    cinfo = await event.client.get_entity(event.chatid)
    if ftype in ["Bans", "Kicks"] and not event.checkAdmin(chat=cinfo):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    ctype = "Channel" if (hasattr(cinfo, "broadcast") and cinfo.broadcast) else "Group"
    cmention = client.functions.mention(cinfo, custom=cinfo.title)
    users = []
    FILTERS = {
        "Admins": types.ChannelParticipantsAdmins,
        "Recents": types.ChannelParticipantsRecent,
        "Bots": types.ChannelParticipantsBots,
        "Bans": types.ChannelParticipantsBanned,
        "Kicks": types.ChannelParticipantsKicked,
    }
    filter = FILTERS[ftype]
    async for user in event.client.iter_participants(event.chatid, filter=filter):
        users.append(user)
    if not users:
        return await event.edit(client.getstrings(STRINGS)["notusers"].format(ftype, ctype, cmention))
    text = client.getstrings(STRINGS)["users"].format(ftype, ctype, cmention)
    row = 1
    for user in users:
        if not user: continue
        mention = client.functions.mention(user)
        text += f"**{row}:** ( {mention} - `{user.id}` )\n"
        row += 1
    await event.edit(text)