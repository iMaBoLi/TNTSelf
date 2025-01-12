from TNTSelf import client
from telethon import functions, types
from datetime import datetime

__INFO__ = {
    "Category": "Groups",
    "Name": "Get Joins",
    "Info": {
        "Help": "To Get Last Joined Users!",
        "Commands": {
            "{CMD}GetJoins": {
                "Help": "Get Last Joins",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notacs": "**{STR} You Do Not Have Access To Get Recent Actions!**",
    "notusers": "**{STR} The Last Joined Users In {}** ( {} ) **Is Not Founded!**",
    "users": "**{STR} Last Joined Users:**\n\n**{STR} {}:** ( {} )\n\n",
}

@client.Command(command="GetJoins", chatid=True)
async def chatstats(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    cinfo = await event.client.get_entity(event.chatid)
    if not event.checkAdmin(chat=cinfo):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    ctype = "Channel" if (hasattr(cinfo, "broadcast") and cinfo.broadcast) else "Group"
    cmention = client.functions.mention(cinfo, custom=cinfo.title)
    joinusers = []
    nowday = datetime.now().day
    async for log in event.client.iter_admin_log(event.chatid, join=True, invite=True):
        logday = log.date.day
        if logday < (nowday - 2): break
        sender = await event.client.get_entity(log.user_id)
        sender.jointime = client.functions.convert_time(datetime.now().timestamp() - log.date.timestamp())
        joinusers.append(sender)
        if len(joinusers) == 20: break
    if not joinusers:
        return await event.edit(client.getstrings(STRINGS)["notusers"].format(ctype, cmention))
    text = client.getstrings(STRINGS)["users"].format(ctype, cmention)
    row = 1
    for juser in joinusers:
        mention = client.functions.mention(juser)
        text += f"**{row}:** ( {mention} - `{juser.id}` ) [ `{juser.jointime} Ago` ]\n"
        row += 1
    await event.edit(text)