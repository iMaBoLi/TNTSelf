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
    "poem": "**{STR} The {} Audio!**\n\n**{STR} Title:** ( `{}` )\n**{STR} Artist:** ( `{}` )",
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
    publink = f'https://ganjgah.ir/api/audio/published/{poem["id"]}'
    audio = requests.get(publink)
    if audio:
        audio = audio.json()
        audiourl = audio["mp3Url"]
        auname = event.client.PATH + poem["fullTitle"] + ".mp3"
        await client.functions.download_file(audiourl, auname)
    rpoem = ""
    row = 1
    for line in poem["plainText"].split("\n"):
        if round(row % 2.00) == 0:
            rpoem += "     " + line + "\n\n"
        else:
            rpoem += line + "\n"
        row += 1
    caption = client.getstrings(STRINGS)["poem"].format(ptype, poem["fullTitle"], rpoem)
    send = await event.respond(caption=caption, file=imgname)
    if audio:
        attributes = [types.DocumentAttributeAudio(duration=0, voice=True)]
        audcaption = client.getstrings(STRINGS)["audpoem"].format(ptype, audio["audioTitle"], audio["audioArtist"])
        await event.client.send_file(event.chat_id, auname, caption=audcaption, attributes=attributes, reply_to=send.id)
        os.remove(auname)
    if imgname:
        os.remove(imgname)
    await event.delete()