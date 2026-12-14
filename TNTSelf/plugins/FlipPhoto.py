import asyncio
import os
import secrets
from PIL import Image, ImageOps
from TNTSelf import client

__NAME__ = "Flip Photo"
__INFO__ = {
    "Help": "To Filp Vertically|Horizontally Photos!",
    "Commands": {
        "{CMD}SVFlip": {
            "Help": "To Flip Vertically Photo",
            "Reply": ["Photo"]
        },
        "{CMD}SHFlip": {
            "Help": "To Flip Horizontally Photo",
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "flip": "**{STR} The Photo Was {} Flipped!**"
}

def _flip(source, output, mode):
    with Image.open(source) as img:
        newimg = ImageOps.mirror(img) if mode == "H" else ImageOps.flip(img)
        if output.lower().endswith((".jpg", ".jpeg")) and newimg.mode not in ("RGB", "L"):
            newimg = newimg.convert("RGB")
        newimg.save(output)

@client.Command(command="S(H|V)Flip")
async def flipphoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    flipmode = event.pattern_match.group(1).upper()
    token = secrets.token_hex(nbytes=8)
    photo = await event.reply_message.download_media(event.client.PATH + f"Flip-{token}-{flipmode}.jpg")
    newphoto = event.client.PATH + "Fliped-" + os.path.basename(photo)
    try:
        await asyncio.to_thread(_flip, photo, newphoto, flipmode)
        caption = client.getstrings(STRINGS)["flip"].format("Horizontally" if flipmode == "H" else "Vertically")
        await event.client.send_file(event.chat_id, newphoto, caption=caption)
        await event.delete()
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)
