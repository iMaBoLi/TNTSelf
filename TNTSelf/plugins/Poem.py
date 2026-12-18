from TNTSelf import client
import asyncio
import requests
from TNTSelf.functions import httpclient
import os

__NAME__ = "Poem"
__INFO__ = {
    "Help": "To Get Random Poem!",
    "Commands": {
        "{CMD}SPoem": {
            "Help": "To Get Random Poem"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "poem": "**{STR} Poem Source:** ( `{}` )\n\n`{}`",
}

@client.Command(command="SPoem")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    poem = (await asyncio.to_thread(httpclient.get, "https://ganjgah.ir/api/ganjoor/poem/random", timeout=20)).json()
    images = (await asyncio.to_thread(httpclient.get, f'https://ganjgah.ir/api/ganjoor/poem/{poem["id"]}/images', timeout=20)).json()
    imgname = None
    if images:
        imgurl = images[0]["thumbnailImageUrl"]
        imgname = event.client.PATH + f'Poem-{poem["id"]}.jpg'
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
    try:
        if imgname and os.path.exists(imgname) and len(caption) <= 1000:
            await event.client.send_file(event.chat_id, imgname, caption=caption)
        else:
            if imgname and os.path.exists(imgname):
                await event.client.send_file(event.chat_id, imgname)
            await event.client.send_message(event.chat_id, caption[:4000])
    finally:
        if imgname and os.path.exists(imgname):
            os.remove(imgname)
    await event.delete()
