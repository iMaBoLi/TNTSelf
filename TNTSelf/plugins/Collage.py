from TNTSelf import client
from TNTSelf.compat import Button
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps
import asyncio
import math
import os
import random
import re
import secrets

__NAME__ = "Collage Studio"
__INFO__ = {
    "Help": "Professional photo collage maker with a glass-button panel: 9 layouts, backgrounds, gaps, rounded corners, borders, shadows and more.",
    "Commands": {
        "{CMD}SCollage [Count] [Layout] [Options]": {
            "Help": "Open the glass-button collage panel for the replied photo and the photos after it, then press Create.",
            "Input": {
                "[Count]": "Messages to scan after the reply (default 6, max 50)",
                "[Layout]": "grid, mosaic, masonry, hero, polaroid, film, circle, heart, stack (default mosaic)",
                "[Options]": "bg=<color|#hex|gradient|blur|dark|white>  gap=<0-80>  round=<0-200>  "
                             "border=<0-30>  cols=<1-8>  shadow  file (send uncompressed)  shuffle",
            },
            "Reply": ["Photo"],
            "Note": "Example: SCollage 8 polaroid bg=blur   |   SCollage 12 grid cols=4 round=40 bg=#202030 shadow",
        },
        "{CMD}SCollageLayouts": {"Help": "Show every layout and option as text."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "downphotos": "**{STR} Downloading Selected Photos ...**",
    "creatingcollage": "**{STR} Photos Count:** ( `{}` )\n\n`{STR} Creating {} Collage ...`",
    "createdcollage": "**{STR} Your Collage Is Ready!**\n\n**{STR} Photos:** ( `{}` )  **Layout:** ( `{}` )",
    "error": "**{STR} An error occurred while creating the collage: {}**",
    "nophotos": "**{STR} No Photos Found After The Replied Message!**",
    "panel": "**{STR} Collage Studio**\n\n**{STR} Photos:** ( `{}` )  **Layout:** ( `{}` )\n**{STR} Background:** ( `{}` )  **Gap:** ( `{}` )  **Round:** ( `{}` )\n**{STR} Border:** ( `{}` )  **Columns:** ( `{}` )\n**{STR} Shadow:** ( `{}` )  **Shuffle:** ( `{}` )  **File:** ( `{}` )\n\n**{STR} Choose Your Settings, Then Press Create:**",
    "expired": "This request has expired.",
    "cancel": "**{STR} The Collage Request Was Cancelled!**",
    "toofew": "**{STR} At Least 2 Photos Are Needed!**",
    "layouts": (
        "**🖼 Collage Studio**\n\n"
        "`grid` neat equal squares\n`mosaic` rows that keep every aspect ratio\n"
        "`masonry` Pinterest-style columns\n`hero` first photo large, others around it\n"
        "`polaroid` tilted instant photos\n`film` film strips\n`circle` round tiles\n"
        "`heart` grid shaped like a heart\n`stack` messy pile of photos\n\n"
        "**Options:** `bg=` color name, #hex, gradient, blur, dark, white\n"
        "`gap=` `round=` `border=` `cols=` `shadow` `file` `shuffle`"
    ),
}

MAX_SCAN = 50
LAYOUTS = ("grid", "mosaic", "masonry", "hero", "polaroid", "film", "circle", "heart", "stack")
PALETTE = [(232, 67, 147), (102, 204, 255), (255, 153, 51), (76, 175, 80), (156, 39, 176), (33, 150, 243),
           (0, 150, 136), (63, 81, 181), (255, 87, 34), (0, 188, 212), (255, 20, 147), (75, 0, 130)]
MAX_PHOTO_SIDE = 2560
MAX_FILE_SIDE = 6000


# --------------------------------------------------------------- download helpers (shared with CombinePhoto)

async def collect_photos(event, count, token):
    """Download the replied photo plus photos in the following messages. Returns local paths."""
    first = event.reply_message.id
    messages = await event.client.get_messages(event.chat_id, ids=list(range(first, first + max(1, min(count, MAX_SCAN)))))
    photos = []
    for index, message in enumerate(messages):
        if message and message.media and "Photo" in str(message.mediatype()):
            path = None
            for attempt in range(3):
                try:
                    path = await message.download_media(event.client.PATH + f"ClgPhoto-{token}-{index}")
                    break
                except (TimeoutError, asyncio.TimeoutError):
                    await asyncio.sleep(2 * (attempt + 1))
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


# --------------------------------------------------------------- option parsing

def parse_args(text):
    opts = {"count": 6, "layout": "mosaic", "bg": "gradient", "gap": None, "round": None, "border": 0,
            "cols": None, "shadow": False, "file": False, "shuffle": False}
    for word in (text or "").split():
        low = word.lower()
        if low.isdigit():
            opts["count"] = max(2, min(int(low), MAX_SCAN))
        elif low in LAYOUTS:
            opts["layout"] = low
        elif low in ("shadow", "file", "shuffle"):
            opts[low] = True
        elif "=" in low:
            key, value = low.split("=", 1)
            if key == "bg":
                opts["bg"] = value or "gradient"
            elif key in ("gap", "round", "border", "cols") and value.isdigit():
                opts[key] = int(value)
    opts["gap"] = None if opts["gap"] is None else max(0, min(opts["gap"], 80))
    opts["round"] = None if opts["round"] is None else max(0, min(opts["round"], 200))
    opts["border"] = max(0, min(opts["border"], 30))
    opts["cols"] = None if not opts["cols"] else max(1, min(opts["cols"], 8))
    return opts


# --------------------------------------------------------------- drawing helpers

def load_images(paths, limit=1600):
    images = []
    for path in paths:
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img).convert("RGB")
                img.thumbnail((limit, limit), Image.LANCZOS)
                images.append(img.copy())
        except Exception:
            continue
    return images


def color_of(spec):
    try:
        return ImageColor.getrgb(spec if spec.startswith("#") or not re.fullmatch(r"[0-9a-f]{6}", spec) else "#" + spec)
    except ValueError:
        return None


def make_background(size, spec, images):
    width, height = size
    if spec in ("gradient", "random"):
        c1, c2 = random.sample(PALETTE, 2)
        base = Image.linear_gradient("L").resize((width, height))
        if random.random() < 0.5:
            base = base.rotate(90, expand=True).resize((width, height))
        return ImageOps.colorize(base, c1, c2).convert("RGB")
    if spec == "blur" and images:
        bg = ImageOps.fit(images[0], (width, height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
        return Image.blend(bg, Image.new("RGB", (width, height), (0, 0, 0)), 0.25)
    if spec == "dark":
        return Image.new("RGB", size, (24, 24, 30))
    if spec == "white":
        return Image.new("RGB", size, (255, 255, 255))
    color = color_of(spec)
    return Image.new("RGB", size, color or (255, 255, 255))


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=min(radius, min(size) // 2), fill=255)
    return mask


def put_tile(canvas, tile, xy, radius=0, border=0, shadow=False):
    """Paste a tile with optional border, rounded corners and drop shadow."""
    if border:
        tile = ImageOps.expand(tile, border=border, fill=(255, 255, 255))
    mask = rounded_mask(tile.size, radius) if radius else None
    x, y = int(xy[0]), int(xy[1])
    if shadow:
        pad = 24
        glow = Image.new("L", (tile.width + pad * 2, tile.height + pad * 2), 0)
        ImageDraw.Draw(glow).rounded_rectangle((pad, pad, pad + tile.width, pad + tile.height),
                                               radius=min(radius, min(tile.size) // 2), fill=150)
        glow = glow.filter(ImageFilter.GaussianBlur(10))
        canvas.paste((0, 0, 0), (x - pad + 6, y - pad + 8), glow)
    canvas.paste(tile, (x, y), mask)


def fit(img, size):
    return ImageOps.fit(img, (max(1, int(size[0])), max(1, int(size[1]))), Image.LANCZOS)


def place(canvas, images, rects, gap, opts, radius_default):
    radius = radius_default if opts["round"] is None else opts["round"]
    for img, (x, y, w, h) in zip(images, rects):
        tile = fit(img, (w - gap - opts["border"] * 2, h - gap - opts["border"] * 2))
        put_tile(canvas, tile, (x + gap, y + gap), radius, opts["border"], opts["shadow"])


# --------------------------------------------------------------- layouts (return rect lists in layout space)

def rects_grid(n, cols, cell=480):
    rows = -(-n // cols)
    return [((i % cols) * cell, (i // cols) * cell, cell, cell) for i in range(n)], cols * cell, rows * cell


def auto_cols(n):
    return 1 if n == 1 else 2 if n <= 4 else 3 if n <= 9 else 4 if n <= 16 else 5


def rects_mosaic(images, width=1800, target=380):
    rects, row, y = [], [], 0
    aspects = [img.width / img.height for img in images]

    def flush(items, last=False):
        nonlocal y
        total = sum(a for _, a in items)
        height = width / total
        if last and height > target * 1.5:
            height = target
        x = 0
        for idx, a in items:
            w = a * height
            rects.append((idx, (x, y, w, height)))
            x += w
        y += height

    for idx, a in enumerate(aspects):
        row.append((idx, a))
        if sum(x for _, x in row) * target >= width:
            flush(row)
            row = []
    if row:
        flush(row, last=True)
    rects.sort(key=lambda item: item[0])
    return [r for _, r in rects], width, y


def rects_masonry(images, cols, col_w=560):
    heights = [0] * cols
    rects = []
    for img in images:
        c = heights.index(min(heights))
        h = col_w * img.height / img.width
        h = max(col_w * 0.6, min(h, col_w * 1.8))
        rects.append((c * col_w, heights[c], col_w, h))
        heights[c] += h
    return rects, cols * col_w, max(heights)


def rects_hero(n):
    rects = [(0, 0, 1200, 1200)]
    extra = n - 1
    for i in range(min(2, extra)):
        rects.append((1200, i * 600, 600, 600))
    rest = extra - min(2, extra)
    for i in range(rest):
        rects.append(((i % 3) * 600, 1200 + (i // 3) * 600, 600, 600))
    height = 1200 + (-(-rest // 3)) * 600 if rest else 1200
    return rects, 1800, height


# --------------------------------------------------------------- special layouts (draw directly)

def build_polaroid(images, opts):
    n = len(images)
    cols = opts["cols"] or max(2, math.ceil(math.sqrt(n)))
    rows = -(-n // cols)
    cell_w, cell_h = 520, 600
    canvas_size = (cols * cell_w + 120, rows * cell_h + 120)
    canvas = make_background(canvas_size, opts["bg"], images).convert("RGBA")
    for i, img in enumerate(images):
        photo = fit(img, (400, 400))
        card = Image.new("RGBA", (440, 500), (252, 252, 250, 255))
        card.paste(photo, (20, 20))
        card = card.rotate(random.uniform(-14, 14), expand=True, resample=Image.BICUBIC)
        cx = 60 + (i % cols) * cell_w + cell_w // 2 + random.randint(-25, 25)
        cy = 60 + (i // cols) * cell_h + cell_h // 2 + random.randint(-25, 25)
        alpha = card.split()[3]
        glow = alpha.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.55))
        canvas.paste((0, 0, 0), (cx - card.width // 2 + 8, cy - card.height // 2 + 10), glow)
        canvas.alpha_composite(card, (max(0, cx - card.width // 2), max(0, cy - card.height // 2)))
    return canvas.convert("RGB")


def build_stack(images, opts):
    side = 1800
    canvas = make_background((side, side), opts["bg"], images).convert("RGBA")
    for img in images:
        size = random.randint(620, 900)
        tile = ImageOps.contain(img, (size, size))
        tile = ImageOps.expand(tile, border=opts["border"] or 14, fill=(255, 255, 255)).convert("RGBA")
        tile = tile.rotate(random.uniform(-25, 25), expand=True, resample=Image.BICUBIC)
        x = random.randint(0, max(0, side - tile.width))
        y = random.randint(0, max(0, side - tile.height))
        glow = tile.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6))
        canvas.paste((0, 0, 0), (x + 8, y + 12), glow)
        canvas.alpha_composite(tile, (x, y))
    return canvas.convert("RGB")


def build_film(images, opts):
    per_row = opts["cols"] or 5
    frame_w, frame_h, strip_pad = 420, 320, 70
    strip_h = frame_h + strip_pad * 2
    rows = -(-len(images) // per_row)
    width = per_row * (frame_w + 30) + 30
    canvas = Image.new("RGB", (width, rows * (strip_h + 30) + 30), (36, 36, 40))
    draw = ImageDraw.Draw(canvas)
    for r in range(rows):
        top = 30 + r * (strip_h + 30)
        draw.rectangle((0, top, width, top + strip_h), fill=(12, 12, 12))
        for hx in range(20, width, 46):
            for hy in (top + 20, top + strip_h - 48):
                draw.rounded_rectangle((hx, hy, hx + 26, hy + 28), radius=5, fill=(230, 230, 225))
        for c in range(per_row):
            i = r * per_row + c
            if i >= len(images):
                break
            canvas.paste(fit(images[i], (frame_w, frame_h)), (30 + c * (frame_w + 30), top + strip_pad))
    return canvas


def build_heart(images, opts):
    cols = opts["cols"] or 8
    cell = 220
    size = cols * cell
    canvas = Image.new("RGB", (size, size))
    for i in range(cols * cols):
        tile = fit(images[i % len(images)], (cell, cell))
        canvas.paste(tile, ((i % cols) * cell, (i // cols) * cell))
    mask = Image.new("L", (size, size), 0)
    points = []
    for step in range(361):
        t = math.radians(step)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((size / 2 + x * size / 36, size / 2.2 - y * size / 36))
    ImageDraw.Draw(mask).polygon(points, fill=255)
    margin = 60
    bg = make_background((size + margin * 2, size + margin * 2), opts["bg"], images)
    glow = mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.5))
    bg.paste((0, 0, 0), (margin + 6, margin + 10), glow)
    bg.paste(canvas, (margin, margin), mask)
    return bg


# --------------------------------------------------------------- main builder

def build(paths, output, opts):
    images = load_images(paths)
    if len(images) < 2:
        raise ValueError("At least 2 readable photos are required")
    if opts["shuffle"]:
        random.shuffle(images)
    layout = opts["layout"]
    n = len(images)
    if layout == "polaroid":
        result = build_polaroid(images, opts)
    elif layout == "stack":
        result = build_stack(images, opts)
    elif layout == "film":
        result = build_film(images, opts)
    elif layout == "heart":
        result = build_heart(images, opts)
    else:
        gap = 16 if opts["gap"] is None else opts["gap"]
        radius = 0
        if layout == "grid" or layout == "circle":
            cols = opts["cols"] or auto_cols(n)
            rects, w, h = rects_grid(n, min(cols, n))
            if layout == "circle":
                radius = 10000
        elif layout == "masonry":
            rects, w, h = rects_masonry(images, opts["cols"] or (2 if n <= 4 else 3 if n <= 12 else 4))
        elif layout == "hero":
            rects, w, h = rects_hero(n)
        else:
            rects, w, h = rects_mosaic(images)
        canvas = make_background((int(w + gap), int(h + gap)), opts["bg"], images)
        place(canvas, images, rects, gap, opts, radius)
        result = canvas
    limit = MAX_FILE_SIDE if opts["file"] else MAX_PHOTO_SIDE
    if max(result.size) > limit:
        result.thumbnail((limit, limit), Image.LANCZOS)
    if opts["file"]:
        result.save(output, "PNG")
    else:
        result.save(output, "JPEG", quality=92)


KEY = "COLLAGE_JOBS"
BGS = ["gradient", "blur", "dark", "white", "black", "pink", "skyblue", "gold"]
BG_ICONS = {"gradient": "🌈", "blur": "🌫", "dark": "🌑", "white": "⬜", "black": "⬛", "pink": "🌸", "skyblue": "🌊", "gold": "🌟"}
LAYOUT_ICONS = {"grid": "▦", "mosaic": "🧩", "masonry": "🧱", "hero": "👑", "polaroid": "📸", "film": "🎞",
                "circle": "⚪", "heart": "❤️", "stack": "🗂"}
GAPS, ROUNDS, BORDERS, COLS = ("a", "0", "8", "16", "32"), ("a", "0", "20", "40", "80"), ("0", "6", "14", "24"), ("a", "2", "3", "4", "5")


def _label(value):
    return "Auto" if value is None else str(value)


def panel(job, token):
    strings = client.getstrings(STRINGS)
    o = job["opts"]
    yn = lambda v: "On" if v else "Off"
    body = strings["panel"].format(len(job["photos"]), o["layout"], o["bg"], _label(o["gap"]), _label(o["round"]),
                                   o["border"], _label(o["cols"]), yn(o["shadow"]), yn(o["shuffle"]), yn(o["file"]))
    mark = lambda ok, label: f"✅ {label}" if ok else label
    btn = lambda ok, label, field, value: Button.inline(mark(ok, label), f"CLSet:{token}:{field}:{value}")
    sep = lambda: [Button.inline("──────────", f"CLNoop:{token}")]
    rows = []
    for i in range(0, len(LAYOUTS), 3):
        rows.append([btn(o["layout"] == l, f"{LAYOUT_ICONS[l]} {l.title()}", "layout", l) for l in LAYOUTS[i:i + 3]])
    rows.append(sep())
    for i in range(0, len(BGS), 4):
        rows.append([btn(o["bg"] == b, BG_ICONS[b], "bg", b) for b in BGS[i:i + 4]])
    rows.append(sep())
    rows.append([btn(_label(o["gap"]) == ("Auto" if v == "a" else v), f"↔ {'Auto' if v == 'a' else v}", "gap", v) for v in GAPS])
    rows.append([btn(_label(o["round"]) == ("Auto" if v == "a" else v), f"◜ {'Auto' if v == 'a' else v}", "round", v) for v in ROUNDS])
    rows.append(sep())
    rows.append([btn(str(o["border"]) == v, f"🖼 {v}", "border", v) for v in BORDERS])
    rows.append([btn(_label(o["cols"]) == ("Auto" if v == "a" else v), f"▥ {'Auto' if v == 'a' else v}", "cols", v) for v in COLS])
    rows.append(sep())
    rows.append([Button.inline(f"🌓 Shadow: {yn(o['shadow'])}", f"CLSet:{token}:shadow:x"),
                 Button.inline(f"🔀 Shuffle: {yn(o['shuffle'])}", f"CLSet:{token}:shuffle:x"),
                 Button.inline(f"📄 File: {yn(o['file'])}", f"CLSet:{token}:file:x")])
    rows.append(sep())
    rows.append([Button.inline("✅ Create", f"CLApply:{token}"), Button.inline("❌ Cancel", f"CLCancel:{token}")])
    return body, rows


def _num(value):
    return None if value == "a" else int(value)


@client.Command(command=r"SCollage(?: ([\s\S]*))?", limitCmd=300)
async def collagephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    opts = parse_args(event.pattern_match.group(1))
    strings = client.getstrings(STRINGS)
    token = secrets.token_hex(nbytes=5)
    await event.edit(strings["downphotos"])
    photos = await collect_photos(event, opts["count"], token)
    if not photos:
        return await event.edit(strings["nophotos"])
    if len(photos) < 2:
        cleanup(*photos)
        return await event.edit(strings["toofew"])
    jobs = event.client.DB.get_key(KEY) or {}
    jobs[token] = {"photos": photos, "chatid": event.chat_id, "opts": opts, "reply_to": event.reply_message.id}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"Collage:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Inline(pattern=r"Collage\:(.*)")
async def collage_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Collage Studio", text=body, buttons=rows)])


@client.Callback(data=r"CLSet\:(.*)\:(.*)\:(.*)")
async def collage_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    o = job["opts"]
    if field == "layout" and value in LAYOUTS:
        o["layout"] = value
    elif field == "bg" and value in BGS:
        o["bg"] = value
    elif field == "gap" and value in GAPS:
        o["gap"] = _num(value)
    elif field == "round" and value in ROUNDS:
        o["round"] = _num(value)
    elif field == "border" and value in BORDERS:
        o["border"] = int(value)
    elif field == "cols" and value in COLS:
        o["cols"] = _num(value)
    elif field in ("shadow", "shuffle", "file"):
        o[field] = not o[field]
    else:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"CLNoop\:(.*)")
async def collage_noop(event):
    await event.answer()


@client.Callback(data=r"CLCancel\:(.*)")
async def collage_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        cleanup(*job["photos"])
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"CLApply\:(.*)")
async def collage_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    strings = client.getstrings(STRINGS)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    event.user.DB.set_key(KEY, jobs)
    opts = job["opts"]
    output = event.user.PATH + f"Collage-{token}." + ("png" if opts["file"] else "jpg")
    try:
        await event.edit(strings["creatingcollage"].format(len(job["photos"]), opts["layout"]))
        await asyncio.to_thread(build, job["photos"], output, opts)
        caption = strings["createdcollage"].format(len(job["photos"]), opts["layout"])
        await event.user.send_file(job["chatid"], output, force_document=opts["file"], caption=caption,
                                   reply_to=job.get("reply_to"))
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Collage failed")
        await event.edit(strings["error"].format(str(exc)[:80]))
    finally:
        cleanup(output, *job["photos"])


@client.Command(command="SCollageLayouts")
async def collagelayouts(event):
    await event.edit(client.getstrings(STRINGS)["layouts"])
