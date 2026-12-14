from TNTSelf import client
import asyncio
import os
import secrets

import numpy as np
from PIL import Image

__NAME__ = "Swirl Photo"
__INFO__ = {
    "Help": "To Swirl Your Photo!",
    "Commands": {
        "{CMD}Swirl <Num>": {
            "Help": "To Swirl Photo (negative numbers twist the other way)",
            "Input": {"<Num>": "Degrees For Swirl (-9999 to 9999, default 360)"},
            "Reply": ["Photo"]
        },
        "{CMD}SwirlR <Num> <Radius>": {
            "Help": "To Swirl Only The Center Part Of The Photo",
            "Input": {"<Num>": "Degrees For Swirl", "<Radius>": "Percent Of The Photo Size, 10-100 (default 100)"},
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "swirl": "**{STR} The Photo Was Swirled To** ( `{}°` )",
    "swirlr": "**{STR} The Photo Was Swirled To** ( `{}°` ) **With Radius** ( `{}%` )",
    "failed": "**{STR} The Photo Could Not Be Swirled!**",
}

MAX_SIDE = 1600


def swirl_image(path, degrees, radius_percent, output):
    """Swirl around the image center. Strength falls off linearly to zero at the radius."""
    image = Image.open(path).convert("RGB")
    if max(image.size) > MAX_SIDE:
        image.thumbnail((MAX_SIDE, MAX_SIDE))
    array = np.asarray(image)
    height, width = array.shape[:2]
    cx, cy = (width - 1) / 2, (height - 1) / 2
    radius = min(width, height) / 2 * radius_percent / 100
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    dx, dy = xs - cx, ys - cy
    dist = np.sqrt(dx * dx + dy * dy)
    angle = np.radians(degrees) * np.clip(1 - dist / radius, 0, None)
    cos, sin = np.cos(angle), np.sin(angle)
    src_x = np.clip(np.rint(cx + dx * cos + dy * sin), 0, width - 1).astype(np.int32)
    src_y = np.clip(np.rint(cy - dx * sin + dy * cos), 0, height - 1).astype(np.int32)
    Image.fromarray(array[src_y, src_x]).save(output, quality=92)


async def do_swirl(event, degree, radius):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    degree = max(-9999, min(degree, 9999))
    radius = max(10, min(radius, 100))
    photo = newphoto = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        newphoto = event.client.PATH + f"SwirlImage-{secrets.token_hex(3)}-{degree}.jpg"
        await asyncio.to_thread(swirl_image, photo, degree, radius, newphoto)
        key = "swirl" if radius == 100 else "swirlr"
        caption = client.getstrings(STRINGS)[key].format(*((degree,) if radius == 100 else (degree, radius)))
        await event.client.send_file(event.chat_id, newphoto, caption=caption)
        await event.delete()
    except Exception:
        client.LOGS.exception("Swirl failed")
        await event.edit(client.getstrings(STRINGS)["failed"])
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command="Swirl (\\-?\\d*)")
async def swirlphoto(event):
    await do_swirl(event, int(event.pattern_match.group(1) or 360), 100)


@client.Command(command="SwirlR (\\-?\\d+) (\\d+)")
async def swirlradius(event):
    await do_swirl(event, int(event.pattern_match.group(1)), int(event.pattern_match.group(2)))
