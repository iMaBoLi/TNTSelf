import asyncio
import math
import os
import secrets

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageOps

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Round Photo"
__INFO__ = {
    "Help": "To Cut Photos Into Circles, Hearts, Stars And More Shapes With Glass Buttons For Border, Shadow, Background, Zoom And Output!",
    "Commands": {
        "{CMD}RPhoto [Shape]": {
            "Help": "To Open The Round Photo Panel, Then Choose Your Settings And Press Create",
            "Input": {
                "[Shape]": "circle, rounded, heart, star, hexagon, triangle, diamond, squircle (default circle)"
            },
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "panel": "**{STR} Round Photo Panel**\n\n**{STR} Shape:** ( `{}` )  **Zoom:** ( `{}` )  **Rotate:** ( `{}` )\n**{STR} Border:** ( `{}` )  **Border Color:** ( `{}` )\n**{STR} Shadow:** ( `{}` )  **Background:** ( `{}` )\n**{STR} Output:** ( `{}` )\n\n**{STR} Choose Your Settings, Then Press Create:**",
    "expired": "This request has expired.",
    "cancel": "**{STR} The Round Photo Request Was Cancelled!**",
    "working": "**{STR} Creating The Photo . . .**",
    "done": "**{STR} The Photo Was Created!**",
    "failed": "**{STR} Could Not Create The Photo:**\n\n`{}`",
}

KEY = "ROUNDPHOTO_JOBS"
SHAPES = ("circle", "rounded", "squircle", "heart", "star", "hexagon", "triangle", "diamond")
SHAPE_ICONS = {"circle": "⚪ Circle", "rounded": "🔲 Rounded", "squircle": "🟦 Squircle", "heart": "❤️ Heart",
               "star": "⭐ Star", "hexagon": "⬢ Hexagon", "triangle": "🔺 Triangle", "diamond": "🔶 Diamond"}
ZOOMS = (100, 125, 150, 200)
ROTATES = (0, 90, 180, 270)
BORDERS = (0, 6, 14, 28)
COLORS = {"white": "⚪", "black": "⚫", "gold": "🟡", "red": "🔴", "dodgerblue": "🔵", "limegreen": "🟢"}
BACKGROUNDS = {"none": "🔳 None", "white": "⬜ White", "black": "⬛ Black", "blur": "🌫 Blur"}
OUTPUTS = {"sticker": "🏷 Sticker", "photo": "🖼 Photo", "file": "📄 PNG File"}
STICKER_SIDE = 512
MAX_SIDE = 1600


def default_opts(shape="circle"):
    return {"shape": shape if shape in SHAPES else "circle", "zoom": 100, "rotate": 0, "border": 0, "bcolor": "white",
            "shadow": False, "bg": "none", "out": "sticker", "flip": False}


def _polygon(points, size):
    return [(size / 2 + x * size / 2, size / 2 + y * size / 2) for x, y in points]


def shape_mask(shape, size):
    """Anti-aliased square mask of the given shape (drawn 4x then downsampled)."""
    big = size * 4
    mask = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask)
    if shape == "circle":
        draw.ellipse((0, 0, big - 1, big - 1), fill=255)
    elif shape == "rounded":
        draw.rounded_rectangle((0, 0, big - 1, big - 1), radius=big // 6, fill=255)
    elif shape == "squircle":
        pts = []
        for step in range(360):
            t = math.radians(step)
            c, s = math.cos(t), math.sin(t)
            pts.append((math.copysign(abs(c) ** 0.5, c), math.copysign(abs(s) ** 0.5, s)))
        draw.polygon(_polygon(pts, big - 1), fill=255)
    elif shape == "heart":
        pts = []
        for step in range(361):
            t = math.radians(step)
            x = 16 * math.sin(t) ** 3
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((x / 17.5, (y + 1.5) / 17.5))
        draw.polygon(_polygon(pts, big - 1), fill=255)
    elif shape == "star":
        pts = []
        for k in range(10):
            r = 1.0 if k % 2 == 0 else 0.44
            a = math.radians(-90 + k * 36)
            pts.append((r * math.cos(a), r * math.sin(a)))
        draw.polygon(_polygon(pts, big - 1), fill=255)
    elif shape == "hexagon":
        pts = [(math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))) for k in range(6)]
        draw.polygon(_polygon(pts, big - 1), fill=255)
    elif shape == "triangle":
        draw.polygon([(big / 2, 0), (big - 1, big - 1), (0, big - 1)], fill=255)
    elif shape == "diamond":
        draw.polygon([(big / 2, 0), (big - 1, big / 2), (big / 2, big - 1), (0, big / 2)], fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def render(source, output, opts):
    with Image.open(source) as raw:
        img = ImageOps.exif_transpose(raw)
        if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
            base = Image.new("RGBA", img.size, (255, 255, 255, 0))
            base.alpha_composite(img.convert("RGBA"))
            img = base
        img = img.convert("RGBA")
    if opts["flip"]:
        img = ImageOps.mirror(img)
    if opts["rotate"]:
        img = img.rotate(-opts["rotate"], expand=True)
    sticker = opts["out"] == "sticker"
    side = STICKER_SIDE if sticker else min(MAX_SIDE, max(256, min(img.size)))
    pad = int(side * 0.06) if opts["shadow"] else 0
    inner = side - pad * 2
    border = int(inner * opts["border"] / 512) if opts["border"] else 0
    face = inner - border * 2
    if opts["bg"] == "blur":
        backdrop = ImageOps.fit(img.convert("RGB"), (inner, inner), Image.LANCZOS).filter(ImageFilter.GaussianBlur(inner // 28))
    zoom = opts["zoom"] / 100
    crop = ImageOps.fit(img, (face, face), Image.LANCZOS)
    if zoom > 1:
        cut = int(face * (1 - 1 / zoom) / 2)
        crop = crop.crop((cut, cut, face - cut, face - cut)).resize((face, face), Image.LANCZOS)
    mask = shape_mask(opts["shape"], face)
    alpha = ImageChops.multiply(crop.getchannel("A"), mask)
    tile = Image.new("RGBA", (inner, inner), (0, 0, 0, 0))
    outer_mask = shape_mask(opts["shape"], inner)
    if border:
        color = ImageColor.getrgb(opts["bcolor"])
        tile.paste(Image.new("RGBA", (inner, inner), color + (255,)), (0, 0), outer_mask)
    if opts["bg"] in ("white", "black"):
        fill = (255, 255, 255, 255) if opts["bg"] == "white" else (0, 0, 0, 255)
        tile.paste(Image.new("RGBA", (face, face), fill), (border, border), mask)
    elif opts["bg"] == "blur":
        tile.paste(backdrop.crop((border, border, border + face, border + face)).convert("RGBA"), (border, border), mask)
    face_img = crop.copy()
    face_img.putalpha(alpha)
    tile.alpha_composite(face_img, (border, border))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    if opts["shadow"]:
        shade = Image.new("L", (side, side), 0)
        shade.paste(outer_mask.point(lambda v: int(v * 0.6)), (pad, pad + pad // 2))
        shade = shade.filter(ImageFilter.GaussianBlur(max(2, pad // 2)))
        canvas.paste((0, 0, 0, 255), (0, 0), shade)
    canvas.alpha_composite(tile, (pad, pad))
    if opts["out"] == "photo":
        flat = Image.new("RGB", canvas.size, (255, 255, 255))
        flat.paste(canvas, mask=canvas.getchannel("A"))
        flat.save(output, "JPEG", quality=95)
    elif opts["out"] == "file":
        canvas.save(output, "PNG")
    else:
        canvas.save(output, "WEBP", lossless=True)


def ext_of(out):
    return {"sticker": "webp", "photo": "jpg", "file": "png"}[out]


def panel(job, token):
    o = job["opts"]
    yn = lambda v: "On" if v else "Off"
    body = client.getstrings(STRINGS)["panel"].format(o["shape"], f"{o['zoom']}%", f"{o['rotate']}°", o["border"], o["bcolor"],
                                                      yn(o["shadow"]), o["bg"], o["out"])
    mark = lambda ok, label: f"✅ {label}" if ok else label
    btn = lambda ok, label, field, value: Button.inline(mark(ok, label), f"RPSet:{token}:{field}:{value}")
    sep = lambda: [Button.inline("──────────", f"RPSet:{token}:noop:x")]
    rows = [[btn(o["shape"] == v, SHAPE_ICONS[v], "shape", v) for v in SHAPES[i:i + 2]] for i in range(0, len(SHAPES), 2)]
    rows.append(sep())
    rows.append([btn(o["zoom"] == v, f"🔍 {v}%", "zoom", v) for v in ZOOMS])
    rows.append(sep())
    rows.append([btn(o["rotate"] == v, f"🔄 {v}°", "rotate", v) for v in ROTATES])
    rows.append(sep())
    rows.append([btn(o["border"] == v, f"▭ {v}", "border", v) for v in BORDERS])
    rows.append(sep())
    rows.append([btn(o["bcolor"] == v, icon, "bcolor", v) for v, icon in COLORS.items()])
    rows.append(sep())
    rows.append([btn(o["bg"] == v, label, "bg", v) for v, label in BACKGROUNDS.items()])
    rows.append(sep())
    rows.append([btn(o["out"] == v, label, "out", v) for v, label in OUTPUTS.items()])
    rows.append(sep())
    rows.append([Button.inline(f"🌓 Shadow: {yn(o['shadow'])}", f"RPSet:{token}:shadow:x"),
                 Button.inline(f"↔️ Flip: {yn(o['flip'])}", f"RPSet:{token}:flip:x"),
                 Button.inline("♻️ Reset", f"RPSet:{token}:reset:x")])
    rows.append(sep())
    rows.append([Button.inline("✅ Create", f"RPApply:{token}"), Button.inline("❌ Cancel", f"RPCancel:{token}")])
    return body, rows


def _cleanup(*paths):
    for path in paths:
        if path and os.path.exists(path):
            os.remove(path)


@client.Command(command=r"RPhoto(?: (\w+))?")
async def roundphoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    token = secrets.token_hex(nbytes=5)
    photo = await event.reply_message.download_media(event.client.PATH + f"RoundPhoto-{token}-src")
    jobs = event.client.DB.get_key(KEY) or {}
    jobs[token] = {"file": photo, "chatid": event.chat_id, "reply_to": event.reply_message.id,
                   "opts": default_opts((event.pattern_match.group(1) or "circle").lower())}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"RoundPhoto:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Inline(pattern=r"RoundPhoto\:(.*)")
async def roundphoto_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Round Photo", text=body, buttons=rows)])


@client.Callback(data=r"RPSet\:(.*)\:(.*)\:(.*)")
async def roundphoto_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    o = job["opts"]
    try:
        if field == "shape" and value in SHAPES:
            o["shape"] = value
        elif field == "zoom" and int(value) in ZOOMS:
            o["zoom"] = int(value)
        elif field == "rotate" and int(value) in ROTATES:
            o["rotate"] = int(value)
        elif field == "border" and int(value) in BORDERS:
            o["border"] = int(value)
        elif field == "bcolor" and value in COLORS:
            o["bcolor"] = value
        elif field == "bg" and value in BACKGROUNDS:
            o["bg"] = value
        elif field == "out" and value in OUTPUTS:
            o["out"] = value
        elif field in ("shadow", "flip"):
            o[field] = not o[field]
        elif field == "reset":
            job["opts"] = default_opts()
        else:
            return await event.answer()
    except ValueError:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"RPCancel\:(.*)")
async def roundphoto_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        _cleanup(job.get("file"))
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"RPApply\:(.*)")
async def roundphoto_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    strings = client.getstrings(STRINGS)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    event.user.DB.set_key(KEY, jobs)
    opts = job["opts"]
    output = event.user.PATH + f"RoundPhoto-{token}.{ext_of(opts['out'])}"
    try:
        await event.edit(strings["working"])
        await asyncio.to_thread(render, job["file"], output, opts)
        if opts["out"] == "sticker":
            await event.user.send_sticker(job["chatid"], output, reply_to_message_id=job.get("reply_to"))
        else:
            await event.user.send_file(job["chatid"], output, force_document=opts["out"] == "file", reply_to=job.get("reply_to"))
        await event.edit(strings["done"])
    except Exception as exc:
        await event.edit(strings["failed"].format(str(exc).replace("`", "'")[-150:]))
    finally:
        _cleanup(job.get("file"), output)
