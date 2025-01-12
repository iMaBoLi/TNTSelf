from TNTSelf import client
from telethon import types
import requests
import os

__INFO__ = {
    "Category": "Funs",
    "Name": "Poem",
    "Info": {
        "Help": "To Get Random Poem And Faal!",
        "Commands": {
            "{CMD}SPoem": {
                "Help": "To Get Random Poem",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "poem": "**{STR} Poem Source:** ( `{}` )\n\n`{}`",
}

@client.Command(command="SPoem")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    poem = requests.get("https://ganjgah.ir/api/ganjoor/poem/random").json()
    imageslink = f'https://ganjgah.ir/api/ganjoor/poem/{poem["id"]}/images'
    images = requests.get(imageslink).json()
    imgname = None
    if images:
        imgurl = images[0]["thumbnailImageUrl"]
        imgname = event.client.PATH + poem["fullTitle"] + ".jpg"
        await client.functions.download_file(imgurl, imgname)
    rpoem = ""
    row = 1
    for line in poem["plainText"].split("\n"):
        if round(row % 2.00) == 0:
            rpoem += "     " + line + "\n\n"
        else:
            rpoem += line + "\n"
        if round(row % 15.00) == 0: continue
        row += 1
    caption = client.getstrings(STRINGS)["poem"].format(poem["fullTitle"], rpoem)
    send = await event.respond(caption, file=imgname)
    if imgname:
        os.remove(imgname)
    await event.delete()