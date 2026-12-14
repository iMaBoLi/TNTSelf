from TNTSelf import client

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
    await event.client.clear_recent_stickers()
    await event.edit(client.getstrings(STRINGS)["cleaned"])