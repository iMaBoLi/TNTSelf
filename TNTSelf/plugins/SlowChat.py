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

@client.Command(command=r"SetSlow (10|30|60|300|900|3600)", chatid=True)
async def setslowmode(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    slowtime = int(event.pattern_match.group(1))
    result = await event.client(functions.channels.ToggleSlowModeRequest(channel=event.chatid, seconds=slowtime))
    await event.edit(client.getstrings(STRINGS)["setslow"].format(slowtime))

@client.Command(command=r"UnSlow", chatid=True)
async def unslowmode(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    result = await event.client(functions.channels.ToggleSlowModeRequest(channel=event.chatid, seconds=0))
    await event.edit(client.getstrings(STRINGS)["unslow"])