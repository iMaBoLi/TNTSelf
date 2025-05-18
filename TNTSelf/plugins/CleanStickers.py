from TNTSelf import client
from telethon import functions, types

__NAME__ = "Clean Stickers"
__INFO__ = {
    "Help": "To Clean Recent Saved Stickers!",
    "Commands": {
        "{CMD}CStickers": {
            "Help": "To Clean Stickers"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "cleaned": "**{STR} The Saved Stickers Has Been Cleaned!**",
}

@client.Command(command="CStickers")
async def cleanstickers(event):
    await event.edit(client.STRINGS["wait"])
    await event.client(functions.messages.ClearRecentStickersRequest(attached=False))
    await event.edit(client.getstrings(STRINGS)["cleaned"])