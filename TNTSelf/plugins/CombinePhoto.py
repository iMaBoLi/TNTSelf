from TNTSelf import client
from PIL import Image, ImageOps
import asyncio
import os
import secrets

from .CollagePhoto import collect_photos, cleanup

__NAME__ = "Combine Photo"
__INFO__ = {
    "Help": "To Create Combine Photo For Your Photos!",
    "Commands": {
        "{CMD}SCVer <Count>": {
            "Help": "To Vertical Combine (all photos get the same width, no stretching)",
            "Input": {"<Count>": "Number Of Messages To Scan (default 2, max 50)"},
            "Reply": ["Photo"]
        },
        "{CMD}SCHor <Count>": {
            "Help": "To Horizontal Combine (all photos get the same height, no stretching)",
            "Input": {"<Count>": "Number Of Messages To Scan (default 2, max 50)"},
            "Reply": ["Photo"]
        },
        "{CMD}SCVerDark <Count>": {
            "Help": "To Vertical Combine On A Dark Background",
            "Input": {"<Count>": "Number Of Messages To Scan"},
            "Reply": ["Photo"]
        },
        "{CMD}SCHorDark <Count>": {
            "Help": "To Horizontal Combine On A Dark Background",
            "Input": {"<Count>": "Number Of Messages To Scan"},
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "vercoming": "**{STR} Comining Your Photos In Vertical Mode ...**\n**{STR} Photo Count:** ( `{}` )",
    "vercom": "**{STR} The Selected Photos Is Combined In Vertical Mode!**\n**{STR} Photo Count:** ( `{}` )",
    "horcoming": "**{STR} Comining Your Photos In Horizontal Mode ...**\n**{STR} Photo Count:** ( `{}` )",
    "horcom": "**{STR} The Selected Photos Is Combined In Horizontal Mode!**\n**{STR} Photo Count:** ( `{}` )",
    "nophotos": "**{STR} No Photos Found After The Replied Message!**",
    "toofew": "**{STR} At Least 2 Photos Are Needed!**",
    "error": "**{STR} Combine Failed:** `{}`",
}

GAP = 10
MAX_SIDE = 6000


def combine(paths, output, vertical, background):
    images = []
    for path in paths:
        with Image.open(path) as img:
            images.append(ImageOps.exif_transpose(img).convert("RGB"))
    if vertical:
        size = min(max(img.width for img in images), 2000)
        images = [img.resize((size, max(1, round(img.height * size / img.width)))) for img in images]
        width, height = size + 2 * GAP, sum(img.height for img in images) + GAP * (len(images) + 1)
    else:
        size = min(max(img.height for img in images), 2000)
        images = [img.resize((max(1, round(img.width * size / img.height)), size)) for img in images]
        width, height = sum(img.width for img in images) + GAP * (len(images) + 1), size + 2 * GAP
    if max(width, height) > MAX_SIDE:
        scale = MAX_SIDE / max(width, height)
        images = [img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale)))) for img in images]
        width, height = int(width * scale), int(height * scale)
    canvas = Image.new("RGB", (width, height), background)
    cursor = GAP
    for img in images:
        if vertical:
            canvas.paste(img, (GAP, cursor))
            cursor += img.height + GAP
        else:
            canvas.paste(img, (cursor, GAP))
            cursor += img.width + GAP
    canvas.save(output)


async def run(event, vertical, background):
    count = int(event.pattern_match.group(1) or 2)
    token = secrets.token_hex(nbytes=5)
    name = "VerCombine" if vertical else "HorCombine"
    key = "ver" if vertical else "hor"
    photos, newphoto = [], event.client.PATH + f"{name}-{token}.png"
    try:
        photos = await collect_photos(event, count, token)
        if not photos:
            return await event.edit(client.getstrings(STRINGS)["nophotos"])
        if len(photos) < 2:
            return await event.edit(client.getstrings(STRINGS)["toofew"])
        await event.edit(client.getstrings(STRINGS)[key + "coming"].format(len(photos)))
        await asyncio.to_thread(combine, photos, newphoto, vertical, background)
        await event.client.send_file(event.chat_id, newphoto, force_document=True, progress_callback=event.progress(upload=True),
                                     caption=client.getstrings(STRINGS)[key + "com"].format(len(photos)))
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Combine failed")
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[:80]))
    finally:
        cleanup(newphoto, *photos)


async def prepare(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        await event.edit(reply)
        return False
    return True


@client.Command(command=r"SCVer (\d*)", limitCmd=120)
async def verticalcombine(event):
    if await prepare(event):
        await run(event, True, "white")


@client.Command(command=r"SCHor (\d*)", limitCmd=120)
async def horizontalcombine(event):
    if await prepare(event):
        await run(event, False, "white")


@client.Command(command=r"SCVerDark (\d*)", limitCmd=120)
async def verticalcombinedark(event):
    if await prepare(event):
        await run(event, True, "#15151b")


@client.Command(command=r"SCHorDark (\d*)", limitCmd=120)
async def horizontalcombinedark(event):
    if await prepare(event):
        await run(event, False, "#15151b")
