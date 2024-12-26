from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Account",
    "Name": "Clean Gifs",
    "Info": {
        "Help": "To Clean Recent Saved Gifs!",
        "Commands": {
            "{CMD}CGifs": {
                "Help": "To Delete Gifs",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "cleaning": "**{STR} The Saved Gifs Is Cleaning ...**",
    "cleaned": "**{STR} The Saved Gifs Has Been Cleaned!**",
}

@client.Command(command="CGifs")
async def cleangifs(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client(functions.messages.GetSavedGifsRequest(hash=0))
    await event.edit(client.getstrings(STRINGS)["cleaning"])
    for gif in result.gifs:
        gifid = types.InputDocument(id=gif.id, access_hash=gif.access_hash, file_reference=gif.file_reference)
        await event.client(functions.messages.SaveGifRequest(id=gifid, unsave=True))
    await event.edit(client.getstrings(STRINGS)["cleaned"])