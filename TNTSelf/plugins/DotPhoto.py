import asyncio
import math
import os
import random
import re
import secrets

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Dot Photo"
__INFO__ = {
    "Help": "To Convert Photos To Halftone Dot Art With Glass Buttons For Size, Shape, Angle, Contrast, Colors And More!",
    "Commands": {
        "{CMD}SDots [Options]": {
            "Help": "To Open The Dot Photo Panel, Then Choose Your Settings And Press Create",
            "Input": {
                "[Options]": "size=8 (4-40) angle=45 shape=circle|square|diamond|line contrast=1.3 (0.5-3) invert color file (send uncompressed)"
            },
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "panel": "**{STR} Dot Photo Panel**\n\n**{STR} Size:** ( `{}` )  **Shape:** ( `{}` )  **Angle:** ( `{}` )\n**{STR} Contrast:** ( `{}` )  **Paper:** ( `{}` )\n**{STR} Color:** ( `{}` )  **Invert:** ( `{}` )  **File:** ( `{}` )\n\n**{STR} Choose Your Settings, Then Press Create:**",
    "expired": "This request has expired.",
    "cancel": "**{STR} The Dot Photo Request Was Cancelled!**",
    "working": "**{STR} Creating The Dots . . .**",
    "dots": "**{STR} The Photo Converted To Dots!**\n\n**{STR} Size:** ( `{}` )  **Shape:** ( `{}` )  **Angle:** ( `{}` )",
    "error": "**{STR} The Photo Could Not Be Converted:**\n\n`{}`",
}
MAX_SIDE = 2400
SUPER = 2
SHAPES = ("circle", "square", "diamond", "line", "ring", "cross", "hex")


def _parse(text):
    opts = {"size": 8, "angle": 45.0, "shape": "circle", "contrast": 1.3, "invert": False, "color": False, "file": False, "paper": "white"}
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
    papers = {"white": (255, 255, 255), "cream": (247, 240, 222), "gray": (200, 200, 205), "black": (0, 0, 0)}
    paper = papers.get(opts.get("paper", "white"), (255, 255, 255))
    ink = (0, 0, 0) if sum(paper) > 380 else (255, 255, 255)
    if opts["invert"]:
        paper, ink = ink, paper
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
            if shape in ("circle", "ring"):
                r = half * 1.42 * math.sqrt(d)
                box = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
                if shape == "ring":
                    draw.ellipse(box, outline=color, width=max(1, int(r * s * 0.35)))
                else:
                    draw.ellipse(box, fill=color)
            elif shape == "hex":
                r = half * 1.3 * math.sqrt(d)
                pts = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
                draw.polygon([((x + px * cos - py * sin) * s, (y + px * sin + py * cos) * s) for px, py in pts], fill=color)
            elif shape == "cross":
                r = half * 1.3 * math.sqrt(d)
                t = max(0.4, r * 0.35)
                for pts in ([(-r, -t), (r, -t), (r, t), (-r, t)], [(-t, -r), (t, -r), (t, r), (-t, r)]):
                    draw.polygon([((x + px * cos - py * sin) * s, (y + px * sin + py * cos) * s) for px, py in pts], fill=color)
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


KEY = "DOTPHOTO_JOBS"
SIZE_VALUES = (4, 6, 8, 12, 16, 24, 32)
ANGLES = (0, 15, 30, 45, 60, 75)
CONTRASTS = (0.8, 1.0, 1.3, 1.8, 2.5)
PAPERS = ("white", "cream", "gray", "black")
SHAPE_ICONS = {"circle": "⚫ Circle", "square": "⬛ Square", "diamond": "🔶 Diamond", "line": "➖ Line",
               "ring": "⭕ Ring", "cross": "➕ Cross", "hex": "⬢ Hex"}
PAPER_ICONS = {"white": "⬜", "cream": "🟨", "gray": "🔘", "black": "⬛"}


def panel(job, token):
    o = job["opts"]
    yn = lambda v: "On" if v else "Off"
    body = client.getstrings(STRINGS)["panel"].format(o["size"], o["shape"], int(o["angle"]), o["contrast"], o["paper"],
                                                      yn(o["color"]), yn(o["invert"]), yn(o["file"]))
    mark = lambda ok, label: f"✅ {label}" if ok else label
    btn = lambda ok, label, field, value: Button.inline(mark(ok, label), f"DPSet:{token}:{field}:{value}")
    sep = lambda: [Button.inline("──────────", f"DPSet:{token}:noop:x")]
    shapes = list(SHAPES)
    rows = [[btn(o["shape"] == v, SHAPE_ICONS[v], "shape", v) for v in shapes[i:i + 3]] for i in range(0, len(shapes), 3)]
    rows.append(sep())
    rows.append([btn(o["size"] == v, str(v), "size", v) for v in SIZE_VALUES[:4]])
    rows.append([btn(o["size"] == v, str(v), "size", v) for v in SIZE_VALUES[4:]] +
                [Button.inline("➖", f"DPSet:{token}:sizestep:-"), Button.inline("➕", f"DPSet:{token}:sizestep:+")])
    rows.append(sep())
    rows.append([btn(int(o["angle"]) == v, f"{v}°", "angle", v) for v in ANGLES])
    rows.append(sep())
    rows.append([btn(o["contrast"] == v, f"◐ {v}", "contrast", v) for v in CONTRASTS])
    rows.append(sep())
    rows.append([btn(o["paper"] == v, PAPER_ICONS[v], "paper", v) for v in PAPERS])
    rows.append(sep())
    rows.append([Button.inline(f"🎨 Color: {yn(o['color'])}", f"DPSet:{token}:color:x"),
                 Button.inline(f"🔄 Invert: {yn(o['invert'])}", f"DPSet:{token}:invert:x"),
                 Button.inline(f"📄 File: {yn(o['file'])}", f"DPSet:{token}:file:x")])
    rows.append(sep())
    rows.append([Button.inline("🎲 Random", f"DPSet:{token}:random:x"), Button.inline("♻️ Reset", f"DPSet:{token}:reset:x")])
    rows.append([Button.inline("✅ Create", f"DPApply:{token}"), Button.inline("❌ Cancel", f"DPCancel:{token}")])
    return body, rows


@client.Command(command=r"SDots(?:\s+(.*))?", limitCmd=30)
async def dotphoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    opts = _parse(event.pattern_match.group(1) or "")
    token = secrets.token_hex(nbytes=5)
    photo = await event.reply_message.download_media(event.client.PATH + f"DotPhoto-{token}-src")
    jobs = event.client.DB.get_key(KEY) or {}
    jobs[token] = {"file": photo, "chatid": event.chat_id, "opts": opts, "reply_to": event.reply_message.id}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"DotPhoto:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Inline(pattern=r"DotPhoto\:(.*)")
async def dotphoto_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Dot Photo", text=body, buttons=rows)])


@client.Callback(data=r"DPSet\:(.*)\:(.*)\:(.*)")
async def dotphoto_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    o = job["opts"]
    try:
        if field == "shape" and value in SHAPES:
            o["shape"] = value
        elif field == "size":
            o["size"] = max(4, min(40, int(value)))
        elif field == "sizestep":
            o["size"] = max(4, min(40, o["size"] + (2 if value == "+" else -2)))
        elif field == "angle":
            o["angle"] = float(int(value))
        elif field == "contrast":
            o["contrast"] = float(value)
        elif field == "paper" and value in PAPERS:
            o["paper"] = value
        elif field in ("color", "invert", "file"):
            o[field] = not o[field]
        elif field == "random":
            o.update(shape=random.choice(SHAPES), size=random.choice(SIZE_VALUES), angle=float(random.choice(ANGLES)),
                     contrast=random.choice(CONTRASTS), paper=random.choice(PAPERS), color=random.random() < 0.4)
        elif field == "reset":
            o.update(_parse(""))
        else:
            return await event.answer()
    except ValueError:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


def _cleanup(*paths):
    for path in paths:
        if path and os.path.exists(path):
            os.remove(path)


@client.Callback(data=r"DPCancel\:(.*)")
async def dotphoto_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        _cleanup(job.get("file"))
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"DPApply\:(.*)")
async def dotphoto_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    strings = client.getstrings(STRINGS)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    event.user.DB.set_key(KEY, jobs)
    opts = job["opts"]
    output = event.user.PATH + f"DotPhoto-{token}.png"
    try:
        await event.edit(strings["working"])
        await asyncio.to_thread(_dots, job["file"], output, opts)
        caption = strings["dots"].format(opts["size"], opts["shape"], int(opts["angle"]))
        await event.user.send_file(job["chatid"], output, caption=caption, force_document=opts["file"],
                                   reply_to=job.get("reply_to"))
        await event.delete()
    except Exception as exc:
        await event.edit(strings["error"].format(str(exc)[-300:].replace("`", "'")))
    finally:
        _cleanup(job.get("file"), output)
