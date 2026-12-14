import asyncio
import os
from PIL import Image, ImageOps
from TNTSelf import client

__NAME__ = "Invert Photo"
__INFO__ = {
    "Help": "To Invert Colors For Your Photo!",
    "Commands": {
        "{CMD}SInvert": {
            "Help": "To Invert Photo",
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "invert": "**{STR} The Photo Colors Has Been Inverted!**"
}

def _invert(source, output):
    with Image.open(source) as img:
        # ImageOps.invert only supports L / RGB, so keep alpha aside.
        alpha = img.getchannel("A") if img.mode in ("RGBA", "LA", "PA") else None
        newimg = ImageOps.invert(img.convert("RGB"))
        if alpha is not None:
            newimg.putalpha(alpha)
            newimg.save(output)
        else:
            newimg.save(output)

@client.Command(command="SInvert")
async def invertphoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + "InvertPhoto.png"
    try:
        await asyncio.to_thread(_invert, photo, newphoto)
        caption = client.getstrings(STRINGS)["invert"]
        await event.client.send_file(event.chat_id, newphoto, caption=caption)
        await event.delete()
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)
