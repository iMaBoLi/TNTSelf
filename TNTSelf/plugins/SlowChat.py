from TNTSelf import client
from telethon import functions

__INFO__ = {
    "Category": "Groups",
    "Name": "Slow Mode",
    "Info": {
        "Help": "To Setting Slow Mode In Chats!",
        "Commands": {
            "{CMD}SetSlow <Time>": {
                "Help": "To Set Slow Mode Time",
                "Input": {
                    "<Time>": "Message Link 1",
                },
                "Vars": ["10s", "30s", "1m", "5m", "15m", "1h"],
            },
            "{CMD}UnSlow": {
                "Help": "To Disable Slow Mode",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setslow": "**{STR} The Slow Mode Was Set To** ( `{}` ) **In This Chat!**",
    "unslow": "**{STR} The Slow Mode Has Been Disabled In This Chat!**",
}

@client.Command(command=r"SetSlow (10s|30s|1m|5m|15m|1h)")
async def setslowmode(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    if not event.checkAdmin(change_info=True):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    slowtime = int(event.pattern_match.group(1))
    SLOWS = {
        "10s": 10,
        "30s": 30,
        "1m": 60,
        "5m": 300,
        "15m": 900,
        "1h": 3600,
    }
    slowtime = SLOWS[slowtime.lower()]
    result = await event.client(functions.channels.ToggleSlowModeRequest(channel=event.chat_id, seconds=slowtime))
    await event.edit(client.getstrings(STRINGS)["setslow"].format(slowtime))

@client.Command(command=r"UnSlow")
async def unslowmode(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    if not event.checkAdmin(change_info=True):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    result = await event.client(functions.channels.ToggleSlowModeRequest(channel=event.chatid, seconds=0))
    await event.edit(client.getstrings(STRINGS)["unslow"])