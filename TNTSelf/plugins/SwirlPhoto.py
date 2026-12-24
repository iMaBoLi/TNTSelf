import asyncio
import os
import secrets

import numpy as np
from PIL import Image, ImageOps

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Swirl Photo"
__INFO__ = {
    "Help": "To Swirl, Pinch, Bulge Or Ripple Your Photo With A Glass Button Panel For Mode, Strength, Radius, Center, Falloff, Quality And Output!",
    "Commands": {
        "{CMD}Swirl [Num]": {
            "Help": "To Open The Swirl Panel, Then Tune Everything With Buttons And Press Apply (You Can Apply Many Times)",
            "Input": {"[Num]": "Start Degrees For Swirl (-9999 To 9999, Default 360)"},
            "Reply": ["Photo"]
        },
        "{CMD}SwirlR <Num> <Radius>": {
            "Help": "To Open The Panel With Start Degrees And Radius",
            "Input": {"<Num>": "Degrees For Swirl", "<Radius>": "Percent Of The Photo Size, 10-150 (Default 100)"},
            "Reply": ["Photo"]
        },
        "{CMD}SwirlNow [Num] [Radius]": {
            "Help": "To Swirl The Photo Directly Without The Panel",
            "Input": {"[Num]": "Degrees (Default 360)", "[Radius]": "Percent, 10-150 (Default 100)"},
            "Reply": ["Photo"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "panel": "**{STR} Swirl Photo Panel**\n\n**{STR} Mode:** ( `{}` )  **{}:** ( `{}` )\n**{STR} Radius:** ( `{}%` )  **Center:** ( `{}` )\n**{STR} Falloff:** ( `{}` )  **Smooth:** ( `{}` )  **File:** ( `{}` )\n\n**{STR} Choose Your Settings, Then Press Apply:**",
    "done": "**{STR} The Photo Was Created:** ( `{}` )",
    "failed": "**{STR} The Photo Could Not Be Created:**\n\n`{}`",
    "expired": "This Request Has Expired.",
    "cancel": "**{STR} The Swirl Request Was Cancelled!**",
    "working": "⏳ Working...",
}

KEY = "SWIRLPHOTO_JOBS"
MAX_SIDE = 1600
MODES = ("swirl", "pinch", "bulge", "ripple")
MODE_ICONS = {"swirl": "🌀 Swirl", "pinch": "🤏 Pinch", "bulge": "🔍 Bulge", "ripple": "🌊 Ripple"}
DEGREES = (-720, -360, -180, -90, 90, 180, 360, 720)
AMOUNTS = (25, 50, 75, 100)
RADII = (25, 50, 75, 100, 150)
CENTERS = ("TL", "TC", "TR", "ML", "MC", "MR", "BL", "BC", "BR")
CENTER_ICONS = {"TL": "↖️", "TC": "⬆️", "TR": "↗️", "ML": "⬅️", "MC": "⏺", "MR": "➡️", "BL": "↙️", "BC": "⬇️", "BR": "↘️"}
FALLOFFS = ("linear", "smooth", "sharp", "flat")
FALLOFF_ICONS = {"linear": "📐 Linear", "smooth": "〰️ Smooth", "sharp": "⚡ Sharp", "flat": "⬛ Flat"}


def default_opts(degrees=360, radius=100):
    return {"mode": "swirl", "degrees": degrees, "amount": 75, "radius": radius, "center": "MC",
            "falloff": "linear", "smooth": True, "file": False}


def falloff(t, kind):
    t = np.clip(t, 0, 1)
    if kind == "smooth":
        return t * t * (3 - 2 * t)
    if kind == "sharp":
        return t * t
    if kind == "flat":
        return (t > 0).astype(np.float32)
    return t


def sample(array, sx, sy, smooth):
    height, width = array.shape[:2]
    if not smooth:
        xi = np.clip(np.rint(sx), 0, width - 1).astype(np.int32)
        yi = np.clip(np.rint(sy), 0, height - 1).astype(np.int32)
        return array[yi, xi]
    sx = np.clip(sx, 0, width - 1)
    sy = np.clip(sy, 0, height - 1)
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)
    wx = (sx - x0)[..., None].astype(np.float32)
    wy = (sy - y0)[..., None].astype(np.float32)
    src = array.astype(np.float32)
    top = src[y0, x0] * (1 - wx) + src[y0, x1] * wx
    bottom = src[y1, x0] * (1 - wx) + src[y1, x1] * wx
    return np.clip(top * (1 - wy) + bottom * wy, 0, 255).astype(np.uint8)


def distort(path, opts, output):
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGB")
    if max(image.size) > MAX_SIDE:
        image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    array = np.asarray(image)
    height, width = array.shape[:2]
    fx = {"L": 0.25, "C": 0.5, "R": 0.75}[opts["center"][1]]
    fy = {"T": 0.25, "M": 0.5, "B": 0.75}[opts["center"][0]]
    cx, cy = (width - 1) * fx, (height - 1) * fy
    radius = max(4.0, min(width, height) / 2 * opts["radius"] / 100)
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    dx, dy = xs - cx, ys - cy
    dist = np.sqrt(dx * dx + dy * dy)
    weight = falloff(1 - dist / radius, opts["falloff"])
    mode = opts["mode"]
    if mode == "swirl":
        angle = np.radians(opts["degrees"]) * weight
        cos, sin = np.cos(angle), np.sin(angle)
        sx, sy = cx + dx * cos + dy * sin, cy - dx * sin + dy * cos
    elif mode in ("pinch", "bulge"):
        amount = opts["amount"] / 100
        scale = 1 + amount * weight if mode == "pinch" else np.maximum(0.15, 1 - 0.85 * amount * weight)
        sx, sy = cx + dx * scale, cy + dy * scale
    else:
        amount = opts["amount"] / 100
        wavelength = max(8.0, radius / 6)
        offset = np.sin(dist / wavelength * 2 * np.pi) * amount * radius * 0.07 * weight
        safe = np.maximum(dist, 1e-3)
        sx, sy = xs + dx / safe * offset, ys + dy / safe * offset
    result = Image.fromarray(sample(array, sx, sy, opts["smooth"]))
    if opts["file"]:
        result.save(output, "PNG")
    else:
        result.save(output, "JPEG", quality=92)


def label_of(opts):
    if opts["mode"] == "swirl":
        return f"{opts['degrees']}°"
    return f"{opts['mode']} {opts['amount']}%"


def panel(job, token):
    o = job["opts"]
    yn = lambda v: "On" if v else "Off"
    strength_name = "Degrees" if o["mode"] == "swirl" else "Amount"
    strength = f"{o['degrees']}°" if o["mode"] == "swirl" else f"{o['amount']}%"
    body = client.getstrings(STRINGS)["panel"].format(o["mode"], strength_name, strength, o["radius"], o["center"], o["falloff"],
                                                      yn(o["smooth"]), yn(o["file"]))
    mark = lambda ok, label: f"✅ {label}" if ok else label
    btn = lambda ok, label, field, value: Button.inline(mark(ok, label), f"SWSet:{token}:{field}:{value}")
    sep = lambda: [Button.inline("──────────", f"SWSet:{token}:noop:x")]
    rows = [[btn(o["mode"] == m, MODE_ICONS[m], "mode", m) for m in MODES[:2]],
            [btn(o["mode"] == m, MODE_ICONS[m], "mode", m) for m in MODES[2:]], sep()]
    if o["mode"] == "swirl":
        rows.append([btn(o["degrees"] == v, f"{v}°", "degrees", v) for v in DEGREES[:4]])
        rows.append([btn(o["degrees"] == v, f"{v}°", "degrees", v) for v in DEGREES[4:]])
        rows.append([Button.inline("➖ 45°", f"SWSet:{token}:step:-45"), Button.inline("🔄 Flip", f"SWSet:{token}:flipdir:x"),
                     Button.inline("➕ 45°", f"SWSet:{token}:step:45")])
    else:
        rows.append([btn(o["amount"] == v, f"{v}%", "amount", v) for v in AMOUNTS])
    rows.append(sep())
    rows.append([btn(o["radius"] == v, f"⭕ {v}%", "radius", v) for v in RADII])
    rows.append(sep())
    for i in range(0, 9, 3):
        rows.append([btn(o["center"] == c, CENTER_ICONS[c], "center", c) for c in CENTERS[i:i + 3]])
    rows.append(sep())
    rows.append([btn(o["falloff"] == f, FALLOFF_ICONS[f], "falloff", f) for f in FALLOFFS[:2]])
    rows.append([btn(o["falloff"] == f, FALLOFF_ICONS[f], "falloff", f) for f in FALLOFFS[2:]])
    rows.append(sep())
    rows.append([Button.inline(f"✨ Smooth: {yn(o['smooth'])}", f"SWSet:{token}:smooth:x"),
                 Button.inline(f"📄 File: {yn(o['file'])}", f"SWSet:{token}:file:x")])
    rows.append([Button.inline("🎲 Random", f"SWSet:{token}:random:x"), Button.inline("♻️ Reset", f"SWSet:{token}:reset:x")])
    rows.append(sep())
    rows.append([Button.inline("✅ Apply", f"SWApply:{token}"), Button.inline("❌ Close", f"SWCancel:{token}")])
    return body, rows


def cleanup(*paths):
    for path in paths:
        if path and os.path.exists(path):
            os.remove(path)


async def open_panel(event, opts):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    token = secrets.token_hex(nbytes=5)
    photo = await event.reply_message.download_media(event.client.PATH + f"SwirlPhoto-{token}-src")
    jobs = event.client.DB.get_key(KEY) or {}
    for old in list(jobs)[:-10]:
        cleanup(jobs.pop(old, {}).get("file"))
    jobs[token] = {"file": photo, "chatid": event.chat_id, "reply_to": event.reply_message.id, "opts": opts}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"SwirlPhoto:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Command(command=r"Swirl(?: (\-?\d+))?")
async def swirlphoto(event):
    degrees = max(-9999, min(int(event.pattern_match.group(1) or 360), 9999))
    await open_panel(event, default_opts(degrees))


@client.Command(command=r"SwirlR (\-?\d+) (\d+)")
async def swirlradius(event):
    degrees = max(-9999, min(int(event.pattern_match.group(1)), 9999))
    radius = max(10, min(int(event.pattern_match.group(2)), 150))
    await open_panel(event, default_opts(degrees, radius))


@client.Command(command=r"SwirlNow(?: (\-?\d+))?(?: (\d+))?")
async def swirlnow(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    strings = client.getstrings(STRINGS)
    opts = default_opts(max(-9999, min(int(event.pattern_match.group(1) or 360), 9999)),
                        max(10, min(int(event.pattern_match.group(2) or 100), 150)))
    photo = output = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        output = event.client.PATH + f"SwirlImage-{secrets.token_hex(3)}.jpg"
        await asyncio.to_thread(distort, photo, opts, output)
        await event.client.send_file(event.chat_id, output, caption=strings["done"].format(label_of(opts)))
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Swirl failed")
        await event.edit(strings["failed"].format(str(exc).replace("`", "'")[-150:]))
    finally:
        cleanup(photo, output)


@client.Inline(pattern=r"SwirlPhoto\:(.*)")
async def swirlphoto_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Swirl Photo", text=body, buttons=rows)])


@client.Callback(data=r"SWSet\:(.*)\:(.*)\:(.*)")
async def swirlphoto_set(event):
    import random
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    o = job["opts"]
    try:
        if field == "mode" and value in MODES:
            o["mode"] = value
        elif field == "degrees":
            o["degrees"] = max(-9999, min(int(value), 9999))
        elif field == "step":
            o["degrees"] = max(-9999, min(o["degrees"] + int(value), 9999))
        elif field == "flipdir":
            o["degrees"] = -o["degrees"]
        elif field == "amount" and int(value) in AMOUNTS:
            o["amount"] = int(value)
        elif field == "radius" and int(value) in RADII:
            o["radius"] = int(value)
        elif field == "center" and value in CENTERS:
            o["center"] = value
        elif field == "falloff" and value in FALLOFFS:
            o["falloff"] = value
        elif field in ("smooth", "file"):
            o[field] = not o[field]
        elif field == "random":
            o.update(degrees=random.choice(DEGREES), amount=random.choice(AMOUNTS), radius=random.choice(RADII),
                     center=random.choice(CENTERS), falloff=random.choice(FALLOFFS), mode=random.choice(MODES))
        elif field == "reset":
            job["opts"] = default_opts()
        else:
            return await event.answer()
    except ValueError:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"SWCancel\:(.*)")
async def swirlphoto_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        cleanup(job.get("file"))
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"SWApply\:(.*)")
async def swirlphoto_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    strings = client.getstrings(STRINGS)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    await event.answer(strings["working"])
    opts = job["opts"]
    output = event.user.PATH + f"SwirlPhoto-{token}-{secrets.token_hex(2)}." + ("png" if opts["file"] else "jpg")
    try:
        await asyncio.to_thread(distort, job["file"], opts, output)
        await event.user.send_file(job["chatid"], output, caption=strings["done"].format(label_of(opts)),
                                   force_document=opts["file"], reply_to=job.get("reply_to"))
    except Exception as exc:
        client.LOGS.exception("Swirl failed")
        await event.user.send_message(job["chatid"], strings["failed"].format(str(exc).replace("`", "'")[-150:]),
                                      reply_to_message_id=job.get("reply_to"))
    finally:
        cleanup(output)
