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
            "{CMD}SFaal": {
                "Help": "To Get Random Faal",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "poem": "**{STR} {} Source:** ( `{}` )\n\n`{}`",
}

@client.Command(command="S(Poem|Faal)")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    ptype = event.pattern_match.group(1).title()
    if ptype == "Poem":
        poem = requests.get("https://ganjgah.ir/api/ganjoor/poem/random").json()
    else:
        poem = requests.get("https://ganjgah.ir/api/ganjoor/hafez/faal").json()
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
    caption = client.getstrings(STRINGS)["poem"].format(ptype, poem["fullTitle"], rpoem)
    send = await event.respond(caption, file=imgname)
    if imgname:
        os.remove(imgname)
    await event.delete()