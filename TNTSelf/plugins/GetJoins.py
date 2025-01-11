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
    "notusers": "**{STR} The Last Joined Users In {}** ( {} ) **Is Not Founded!**",
    "users": "**{STR} Last Joined Users:**\n\n**{STR} {}:** ( {} )\n\n",
}

@client.Command(command="GetJoins", chatid=True)
async def chatstats(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    cinfo = await event.client.get_entity(event.chatid)
    ctype = "Channel" if (hasattr(cinfo, "broadcast") and cinfo.broadcast) else "Group"
    cmention = client.functions.mention(cinfo, custom=cinfo.title)
    joinusers = []
    nowday = datetime.now().day
    async for message in event.client.iter_messages(event.chatid):
        mesday = message.date.day
        if mesday < (nowday - 1): break
        if isinstance(message, types.MessageService):
            if isinstance(message.action, (types.MessageActionChatAddUser, types.MessageActionChatJoinedByLink)):
                message.sender.jointime = client.functions.convert_time(datetime.now().timestamp() - message.date.timestamp())
                joinusers.append(message.sender)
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