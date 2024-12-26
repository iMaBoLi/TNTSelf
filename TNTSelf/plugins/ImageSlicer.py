from TNTSelf import client
import image_slicer
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "Image Slicer",
    "Info": {
        "Help": "To Create Slice Images With Tiles!",
        "Commands": {
            "{CMD}SSlice <Count>": {
                "Help": "To Slice Image",
                "Input": {
                    "<Count>": "Number For Tiles",
                },
                "Reply": ["Photo"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "slice": "**{STR} The Photo Was Sliced To** ( `{}` ) **Tiles!**"
}

@client.Command(command="SSlice (\\d*)")
async def sliceimage(event):
    await event.edit(client.STRINGS["wait"])
    tile = event.pattern_match.group(1)
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH + "PhotoTile.jpg")
    tiles = image_slicer.slice(photo, int(tile))
    photos = [event.client.PATH + str(tile).split(" - ")[1].replace(">", "") for tile in tiles]
    text = client.getstrings(STRINGS)["slice"].format(len(photos))
    for phs in list(client.functions.chunks(photos, 9)):
        await event.respond(text, file=phs)
    os.remove(photo)
    for ph in photos:
        os.remove(ph)
    await event.delete()