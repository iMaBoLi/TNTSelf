from TNTSelf import client
from pyrogram import raw

__NAME__ = "Clean Gifs"
__INFO__ = {
    "Help": "To Clean Recent Saved Gifs!",
    "Commands": {
        "{CMD}CGifs": {
            "Help": "To Delete Gifs"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "cleaning": "**{STR} The Saved Gifs Is Cleaning ...**",
    "cleaned": "**{STR} The Saved Gifs Has Been Cleaned!**",
}

@client.Command(command="CGifs")
async def cleangifs(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.invoke(raw.functions.messages.GetSavedGifs(hash=0))
    await event.edit(client.getstrings(STRINGS)["cleaning"])
    for gif in result.gifs:
        gifid = raw.types.InputDocument(id=gif.id, access_hash=gif.access_hash, file_reference=gif.file_reference)
        await event.client.invoke(raw.functions.messages.SaveGif(id=gifid, unsave=True))
    await event.edit(client.getstrings(STRINGS)["cleaned"])