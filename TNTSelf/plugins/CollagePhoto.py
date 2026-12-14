from TNTSelf import client
from PIL import Image, ImageDraw, ImageOps
import asyncio
import os
import secrets

__NAME__ = "Collage Photo"
__INFO__ = {
    "Help": "To Create Collage Photo For Your Photos!",
    "Commands": {
        "{CMD}SCollage <Count>": {
            "Help": "To Create A Fancy Collage From The Replied Photo And The Photos After It",
            "Input": {"<Count>": "Number Of Messages To Scan (default 6, max 50)"},
            "Reply": ["Photo"]
        },
        "{CMD}SCollageGrid <Count> <Columns>": {
            "Help": "To Create A Neat Grid Collage Of Equal Cropped Squares",
            "Input": {"<Count>": "Number Of Messages To Scan", "<Columns>": "Columns 1-8 (default auto)"},
            "Reply": ["Photo"]
        },
        "{CMD}SCollageRound <Count>": {
            "Help": "To Create A Grid Collage With Rounded Corners On A Gradient Background",
            "Input": {"<Count>": "Number Of Messages To Scan"},
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "downphotos": "**{STR} Downloading Selected Photos ...**",
    "creatingcollage": "**{STR} The Download Photos Completed!**\n\n**{STR} Photos Count:** ( `{}` )\n\n`{STR} Creating Collage ...`",
    "createdcollage": "**{STR} The Collage Photo Is Created For Your Selected Photos!**\n\n**{STR} Photos Count:** ( `{}` )",
    "error": "**{STR} An error occurred while creating the collage: {}**",
    "nophotos": "**{STR} No Photos Found After The Replied Message!**",
    "toofew": "**{STR} At Least 2 Photos Are Needed!**",
}

MAX_SCAN = 50
CELL = 480


async def collect_photos(event, count, token):
    """Download the replied photo plus photos in the following messages. Returns local paths."""
    first = event.reply_message.id
    messages = await event.client.get_messages(event.chat_id, ids=list(range(first, first + max(1, min(count, MAX_SCAN)))))
    photos = []
    for index, message in enumerate(messages):
        if message and message.media and "Photo" in str(message.mediatype()):
            path = await message.download_media(event.client.PATH + f"ClgPhoto-{token}-{index}")
            if path:
                photos.append(path)
    return photos


def cleanup(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def square_collage(paths, output, columns=None, rounded=False):
    """Equal square cells, cover-cropped. Optional rounded corners over a gradient."""
    total = len(paths)
    columns = columns or (1 if total == 1 else 2 if total <= 4 else 3 if total <= 9 else 4 if total <= 16 else 5)
    columns = max(1, min(columns, 8, total))
    rows = -(-total // columns)
    gap = 16 if rounded else 8
    width, height = columns * CELL + (columns + 1) * gap, rows * CELL + (rows + 1) * gap
    if rounded:
        canvas = Image.linear_gradient("L").resize((width, height))
        canvas = ImageOps.colorize(canvas, "#1f1c2c", "#928dab")
    else:
        canvas = Image.new("RGB", (width, height), "white")
    for index, path in enumerate(paths):
        with Image.open(path) as img:
            tile = ImageOps.fit(ImageOps.exif_transpose(img).convert("RGB"), (CELL, CELL), Image.LANCZOS)
        x, y = gap + (index % columns) * (CELL + gap), gap + (index // columns) * (CELL + gap)
        if rounded:
            mask = Image.new("L", (CELL, CELL), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, CELL - 1, CELL - 1), radius=48, fill=255)
            canvas.paste(tile, (x, y), mask)
        else:
            canvas.paste(tile, (x, y))
    canvas.save(output)


async def run(event, count, mode, columns=None):
    count = max(1, min(count, MAX_SCAN))
    token = secrets.token_hex(nbytes=5)
    photos, output = [], event.client.PATH + f"CollagePhoto-{token}.png"
    try:
        await event.edit(client.getstrings(STRINGS)["downphotos"])
        photos = await collect_photos(event, count, token)
        if not photos:
            return await event.edit(client.getstrings(STRINGS)["nophotos"])
        if len(photos) < 2:
            return await event.edit(client.getstrings(STRINGS)["toofew"])
        await event.edit(client.getstrings(STRINGS)["creatingcollage"].format(len(photos)))
        if mode == "fancy":
            await client.functions.PhotoCollage(photos, output).create_collage()
        else:
            await asyncio.to_thread(square_collage, photos, output, columns, mode == "round")
        caption = client.getstrings(STRINGS)["createdcollage"].format(len(photos))
        await event.client.send_file(event.chat_id, output, force_document=True, caption=caption,
                                     progress_callback=event.progress(upload=True, filename=output))
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Collage failed")
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[:80]))
    finally:
        cleanup(output, *photos)


@client.Command(command=r"SCollage (\d*)", limitCmd=300)
async def collagephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    await asyncio.create_task(createcollage(event))


async def createcollage(event):
    await run(event, int(event.pattern_match.group(1) or 6), "fancy")


@client.Command(command=r"SCollageGrid (\d*) ?(\d*)", limitCmd=300)
async def collagegrid(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    await run(event, int(event.pattern_match.group(1) or 6), "grid", int(event.pattern_match.group(2) or 0) or None)


@client.Command(command=r"SCollageRound (\d*)", limitCmd=300)
async def collageround(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    await run(event, int(event.pattern_match.group(1) or 6), "round")
