from TNTSelf import client
from telethon import types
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
    "poem": "**{STR} {} Source:** ( `{}` )\n\n`{}`"
}

@client.Command(command="S(Poem|Faal)")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    ptype = event.pattern_match.group(1).title()
    if ptype == "Poem":
        poem = await client.functions.request("https://ganjgah.ir/api/ganjoor/poem/random", re_json=True)
    else:
        poem = await client.functions.request("https://ganjgah.ir/api/ganjoor/hafez/faal", re_json=True)
    audio = await client.functions.request(f'https://ganjgah.ir/api/audio/published/{poem["id"]}', re_json=True)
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
    attributes = [types.DocumentAttributeAudio(duration=7, voice=False, title=poem["title"], performer=audio["audioArtist"])]
    caption = client.getstrings(STRINGS)["poem"].format(ptype, poem["fullTitle"], rpoem)
    await event.client.send_file(event.chat_id, auname, caption=caption, attributes=attributes)
    await event.delete()
    os.remove(auname)