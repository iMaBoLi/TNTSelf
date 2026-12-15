import asyncio
import math
import os
import re
import secrets

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from TNTSelf import client

__NAME__ = "Dot Photo"
__INFO__ = {
    "Help": "To Convert Photos To Halftone Dot Art, Black Dots On A White Background!",
    "Commands": {
        "{CMD}SDots [Options]": {
            "Help": "To Convert Photo To Black Dots On White Background",
            "Input": {
                "[Options]": "size=8 (4-40) angle=45 shape=circle|square|diamond|line contrast=1.3 (0.5-3) invert color file (send uncompressed)"
            },
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "dots": "**{STR} The Photo Converted To Dots!**\n\n**{STR} Size:** ( `{}` )  **Shape:** ( `{}` )  **Angle:** ( `{}` )",
    "error": "**{STR} The Photo Could Not Be Converted:**\n\n`{}`",
}
MAX_SIDE = 2400
SUPER = 2
SHAPES = ("circle", "square", "diamond", "line")


def _parse(text):
    opts = {"size": 8, "angle": 45.0, "shape": "circle", "contrast": 1.3, "invert": False, "color": False, "file": False}
    for token in text.split():
        low = token.lower()
        if low in ("invert", "inv", "negative"):
            opts["invert"] = True
        elif low in ("file", "document"):
            opts["file"] = True
        elif low in ("color", "colour"):
            opts["color"] = True
        elif low in SHAPES:
            opts["shape"] = low
        elif low.isdigit():
            opts["size"] = int(low)
        elif "=" in low:
            key, value = low.split("=", 1)
            try:
                number = float(value)
            except ValueError:
                if key == "shape" and value in SHAPES:
                    opts["shape"] = value
                continue
            if key in ("size", "s", "cell"):
                opts["size"] = int(number)
            elif key in ("angle", "a"):
                opts["angle"] = number
            elif key in ("contrast", "c"):
                opts["contrast"] = number
    opts["size"] = max(4, min(40, opts["size"]))
    opts["contrast"] = max(0.5, min(3.0, opts["contrast"]))
    opts["angle"] = opts["angle"] % 90
    return opts


def _dots(source, output, opts):
    with Image.open(source) as raw:
        img = ImageOps.exif_transpose(raw)
        if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
            base = Image.new("RGBA", img.size, "white")
            base.alpha_composite(img.convert("RGBA"))
            img = base
        img = img.convert("RGB")
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    width, height = img.size
    cell = opts["size"]
    gray = ImageOps.autocontrast(ImageOps.grayscale(img), cutoff=1)
    lum = np.asarray(gray, dtype=np.float32) / 255.0
    lum = np.clip((lum - 0.5) * opts["contrast"] + 0.5, 0, 1)
    dark = 1.0 - lum if not opts["invert"] else lum
    rgb = np.asarray(img, dtype=np.uint8)
    paper, ink = ((0, 0, 0), (255, 255, 255)) if opts["invert"] else ((255, 255, 255), (0, 0, 0))
    canvas = Image.new("RGB", (width * SUPER, height * SUPER), paper)
    draw = ImageDraw.Draw(canvas)
    theta = math.radians(opts["angle"])
    cos, sin = math.cos(theta), math.sin(theta)
    cx, cy = width / 2, height / 2
    reach = int(math.hypot(width, height) / cell / 2) + 2
    half = cell / 2
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            u, v = i * cell, j * cell
            x, y = cx + u * cos - v * sin, cy + u * sin + v * cos
            if x < -cell or y < -cell or x > width + cell or y > height + cell:
                continue
            x0, y0 = min(width - 1, int(max(0, x - half))), min(height - 1, int(max(0, y - half)))
            x1, y1 = int(min(width, x + half)) + 1, int(min(height, y + half)) + 1
            if x1 <= x0 or y1 <= y0:
                continue
            d = float(dark[y0:y1, x0:x1].mean())
            if d < 0.03:
                continue
            color = tuple(int(c) for c in rgb[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)) if opts["color"] else ink
            s = SUPER
            shape = opts["shape"]
            if shape == "circle":
                r = half * 1.42 * math.sqrt(d)
                draw.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=color)
            else:
                r = half * math.sqrt(d) * (1.42 if shape == "diamond" else 1.0)
                if shape == "line":
                    r = half * d
                    pts = [(-half * 1.05, -r), (half * 1.05, -r), (half * 1.05, r), (-half * 1.05, r)]
                elif shape == "diamond":
                    pts = [(0, -r), (r, 0), (0, r), (-r, 0)]
                else:
                    pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
                draw.polygon([((x + px * cos - py * sin) * s, (y + px * sin + py * cos) * s) for px, py in pts], fill=color)
    out = canvas.resize((width, height), Image.LANCZOS)
    out.save(output, "PNG")


@client.Command(command=r"SDots(?:\s+(.*))?", limitCmd=30)
async def dotphoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    opts = _parse(event.pattern_match.group(1) or "")
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + f"DotPhoto-{secrets.token_hex(4)}.png"
    try:
        await asyncio.to_thread(_dots, photo, newphoto, opts)
        caption = client.getstrings(STRINGS)["dots"].format(opts["size"], opts["shape"], int(opts["angle"]))
        await event.client.send_file(event.chat_id, newphoto, caption=caption, force_document=opts["file"],
                                     reply_to=event.reply_message.id)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[-300:].replace("`", "'")))
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)
