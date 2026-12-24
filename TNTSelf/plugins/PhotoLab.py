from __future__ import annotations

import asyncio
import math
import os
import random
import re
import secrets
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFile, ImageOps
import pilgram

ImageFile.LOAD_TRUNCATED_IMAGES = True

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Photo Lab"
PILGRAM_FILTERS = {
    name: getattr(pilgram, attr)
    for name, attr in {
        "1977": "_1977", "aden": "aden", "brannan": "brannan",
        "brooklyn": "brooklyn", "clarendon": "clarendon", "earlybird": "earlybird",
        "gingham": "gingham", "hudson": "hudson", "inkwell": "inkwell",
        "kelvin": "kelvin", "lark": "lark", "lofi": "lofi", "maven": "maven",
        "mayfair": "mayfair", "moon": "moon", "nashville": "nashville",
        "perpetua": "perpetua", "reyes": "reyes", "rise": "rise",
        "slumber": "slumber", "stinson": "stinson", "toaster": "toaster",
        "valencia": "valencia", "walden": "walden", "willow": "willow",
        "xpro2": "xpro2",
    }.items() if hasattr(pilgram, attr)
}

def _sepia(image):
    return ImageOps.colorize(ImageOps.grayscale(image), "#34251c", "#f4d9a2")

def _warm(image):
    r, g, b = image.split()
    return Image.merge("RGB", (r.point(lambda x: min(255, int(x * 1.08))), g, b.point(lambda x: int(x * .88))))

def _cool(image):
    r, g, b = image.split()
    return Image.merge("RGB", (r.point(lambda x: int(x * .88)), g, b.point(lambda x: min(255, int(x * 1.10)))))

def _vintage(image):
    image = ImageEnhance.Color(image).enhance(.72)
    image = ImageEnhance.Contrast(image).enhance(.88)
    return Image.blend(_sepia(image), image, .48)

def _cinematic(image):
    image = ImageEnhance.Color(image).enhance(.82)
    image = ImageEnhance.Contrast(image).enhance(1.18)
    return _warm(image)

def _dramatic(image):
    return ImageEnhance.Contrast(ImageEnhance.Sharpness(image).enhance(1.35)).enhance(1.45)

def _fade(image):
    return ImageEnhance.Contrast(ImageEnhance.Brightness(image).enhance(1.08)).enhance(.72)

def _soft(image):
    return ImageEnhance.Sharpness(image.filter(ImageFilter.GaussianBlur(1.2))).enhance(.85)

def _hdr(image):
    return ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Sharpness(image).enhance(1.5)).enhance(1.35)).enhance(1.12)

def _vignette(image):
    from PIL import ImageDraw
    overlay = Image.new("L", image.size, 0)
    draw = ImageDraw.Draw(overlay)
    margin = max(1, min(image.size) // 8)
    draw.ellipse((-margin, -margin, image.width + margin, image.height + margin), fill=255)
    mask = ImageOps.invert(overlay).filter(ImageFilter.GaussianBlur(max(image.size) // 7))
    dark = ImageEnhance.Brightness(image).enhance(.58)
    return Image.composite(dark, image, mask)

def _tint(dark, light):
    return lambda im: ImageOps.colorize(ImageOps.grayscale(im), dark, light)

def _channel_shift(im, dx=6):
    r, g, b = im.split()
    r = ImageChops.offset(r, dx, 0)
    b = ImageChops.offset(b, -dx, 0)
    return Image.merge("RGB", (r, g, b))

def _glitch(im):
    rng = random.Random(len(im.tobytes()[:2048]))
    out = _channel_shift(im, max(4, im.width // 120))
    for _ in range(9):
        y = rng.randrange(0, max(1, im.height - 4))
        h = rng.randrange(3, max(4, im.height // 18))
        shift = rng.randrange(-im.width // 12, im.width // 12)
        strip = out.crop((0, y, im.width, min(im.height, y + h)))
        out.paste(ImageChops.offset(strip, shift, 0), (0, y))
    return out

def _pixelate(im, blocks=64):
    w, h = im.size
    scale = max(1, max(w, h) // blocks)
    small = im.resize((max(1, w // scale), max(1, h // scale)), Image.BILINEAR)
    return small.resize((w, h), Image.NEAREST)

def _grain(im, amount=26):
    rng = random.Random(7)
    noise = Image.effect_noise(im.size, amount).convert("RGB")
    return ImageChops.add(ImageChops.multiply(im, Image.new("RGB", im.size, (235, 235, 235))), noise.point(lambda v: max(0, v - 110)))

def _pencil(im):
    import numpy as np
    gray = ImageOps.grayscale(im)
    blur = ImageOps.invert(gray).filter(ImageFilter.GaussianBlur(max(2, min(im.size) // 90)))
    g = np.asarray(gray, dtype="float32")
    b = np.asarray(blur, dtype="float32")
    dodge = np.clip(g * 255.0 / np.maximum(255.0 - b, 1.0), 0, 255).astype("uint8")
    return Image.fromarray(dodge).convert("RGB")

def _cartoon(im):
    flat = ImageOps.posterize(im.filter(ImageFilter.MedianFilter(7)), 3)
    edges = ImageOps.invert(ImageOps.grayscale(im).filter(ImageFilter.FIND_EDGES)).point(lambda v: 0 if v < 235 else 255).convert("RGB")
    return ImageChops.multiply(ImageEnhance.Color(flat).enhance(1.35), edges)

def _oil(im):
    return im.filter(ImageFilter.ModeFilter(5)).filter(ImageFilter.MedianFilter(5))

def _neon(im):
    edges = ImageOps.autocontrast(ImageOps.grayscale(im).filter(ImageFilter.FIND_EDGES), cutoff=1)
    glow = edges.filter(ImageFilter.GaussianBlur(3))
    return ImageChops.add(ImageOps.colorize(edges, "#000010", "#00f0ff"), ImageOps.colorize(glow, "#000000", "#ff00c8"))

def _bloom(im):
    bright = im.point(lambda v: v if v > 170 else 0).filter(ImageFilter.GaussianBlur(max(4, min(im.size) // 40)))
    return ImageChops.screen(im, bright)

def _dreamy(im):
    return Image.blend(im, im.filter(ImageFilter.GaussianBlur(max(3, min(im.size) // 60))), .45).point(lambda v: min(255, int(v * 1.08 + 6)))

def _teal_orange(im):
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.12 + (12 if v > 128 else -6))))
    g = g.point(lambda v: int(v * 0.98))
    b = b.point(lambda v: min(255, int(v * (1.14 if v < 128 else .9) + 5)))
    return ImageEnhance.Contrast(Image.merge("RGB", (r, g, b))).enhance(1.12)

def _golden(im):
    r, g, b = im.split()
    return ImageEnhance.Brightness(Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.15 + 10))), g.point(lambda v: min(255, int(v * 1.04))), b.point(lambda v: int(v * .78))))).enhance(1.05)

def _cyberpunk(im):
    r, g, b = ImageEnhance.Contrast(im).enhance(1.3).split()
    return Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.1 + 20))), g.point(lambda v: int(v * .78)), b.point(lambda v: min(255, int(v * 1.3 + 15)))))

def _matte(im):
    return ImageEnhance.Color(im.point(lambda v: int(25 + v * 0.88))).enhance(.9)

def _pastel(im):
    return ImageEnhance.Color(im.point(lambda v: int(60 + v * .76))).enhance(.9)

def _lomo(im):
    r, g, b = ImageEnhance.Contrast(im).enhance(1.35).split()
    return _vignette(Image.merge("RGB", (r.point(lambda v: min(255, int(v * 1.06))), g, b.point(lambda v: int(v * .92)))))

def _noir(im):
    return _vignette(ImageEnhance.Contrast(ImageOps.grayscale(im).convert("RGB")).enhance(1.6))

def _polaroid(im):
    pad = max(12, min(im.size) // 24)
    framed = ImageOps.expand(ImageEnhance.Color(_fade(im)).enhance(1.1), border=(pad, pad, pad, pad * 4), fill="#f6f2ea")
    return framed

def _tiltshift(im):
    blurred = im.filter(ImageFilter.GaussianBlur(max(3, min(im.size) // 70)))
    mask = Image.linear_gradient("L").resize(im.size).point(lambda v: int(255 * abs(v - 127) / 127))
    return Image.composite(blurred, im, mask)

def _vhs(im):
    out = _channel_shift(im, max(3, im.width // 150))
    scan = Image.new("L", im.size, 255)
    d = ImageDraw.Draw(scan)
    for y in range(0, im.height, 3):
        d.line((0, y, im.width, y), fill=205)
    return ImageChops.multiply(ImageEnhance.Color(out).enhance(1.25), Image.merge("RGB", (scan, scan, scan)))

def _halftone(im):
    gray = ImageOps.grayscale(im)
    step = max(6, min(im.size) // 90)
    out = Image.new("L", im.size, 255)
    d = ImageDraw.Draw(out)
    for y in range(0, im.height, step):
        for x in range(0, im.width, step):
            v = gray.getpixel((min(x + step // 2, im.width - 1), min(y + step // 2, im.height - 1)))
            rad = (1 - v / 255) * step * .72
            if rad > .6:
                d.ellipse((x + step / 2 - rad, y + step / 2 - rad, x + step / 2 + rad, y + step / 2 + rad), fill=0)
    return out.convert("RGB")

def _mirror_split(im):
    half = im.crop((0, 0, im.width // 2, im.height))
    out = im.copy()
    out.paste(ImageOps.mirror(half), (im.width - half.width, 0))
    return out

def _frost(im):
    rng = random.Random(3)
    px = im.load()
    out = im.copy()
    po = out.load()
    spread = max(2, min(im.size) // 150)
    for y in range(im.height):
        for x in range(im.width):
            po[x, y] = px[min(im.width - 1, max(0, x + rng.randint(-spread, spread))), min(im.height - 1, max(0, y + rng.randint(-spread, spread)))]
    return out.filter(ImageFilter.GaussianBlur(.8))

def _sharp_pro(im):
    return ImageEnhance.Contrast(im.filter(ImageFilter.UnsharpMask(max(2, min(im.size) // 300), 220, 2))).enhance(1.06)

def _rotate_square(im):
    side = min(im.size)
    return ImageOps.fit(im, (side, side), Image.LANCZOS)

EXTRA_FILTERS = {
    "glitch": _glitch, "rgbsplit": lambda im: _channel_shift(im, max(5, im.width // 90)), "pixel": _pixelate, "mosaic": lambda im: _pixelate(im, 28),
    "grain": _grain, "pencil": _pencil, "cartoon": _cartoon, "oil": _oil, "neon": _neon, "bloom": _bloom, "dreamy": _dreamy,
    "tealorange": _teal_orange, "golden": _golden, "cyberpunk": _cyberpunk, "matte": _matte, "pastel": _pastel, "lomo": _lomo,
    "noir": _noir, "polaroid": _polaroid, "tiltshift": _tiltshift, "vhs": _vhs, "halftone": _halftone, "mirrorsplit": _mirror_split,
    "frost": _frost, "sharppro": _sharp_pro, "square": _rotate_square,
    "blue": _tint("#02061f", "#9fd0ff"), "green": _tint("#031a0a", "#b4ffc0"), "red": _tint("#1f0202", "#ffb4b4"),
    "purple": _tint("#14031f", "#e2b8ff"), "pink": _tint("#2a0518", "#ffc2e0"), "amber": _tint("#1f1002", "#ffd38a"),
    "duotone": _tint("#1b1464", "#ff6a88"), "sunset": _tint("#2b0a3d", "#ffb36b"), "ocean": _tint("#012a4a", "#a9f0ff"),
    "autocontrast": lambda im: ImageOps.autocontrast(im, cutoff=1), "equalize": ImageOps.equalize,
    "bright": lambda im: ImageEnhance.Brightness(im).enhance(1.25), "dark": lambda im: ImageEnhance.Brightness(im).enhance(.75),
    "vivid": lambda im: ImageEnhance.Color(im).enhance(1.6), "muted": lambda im: ImageEnhance.Color(im).enhance(.5),
    "contrast": lambda im: ImageEnhance.Contrast(im).enhance(1.45), "rotate90": lambda im: im.rotate(-90, expand=True),
    "rotate180": lambda im: im.rotate(180), "upscale": lambda im: im.resize((im.width * 2, im.height * 2), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 110, 2)) if im.width * im.height < 4_000_000 else im,
}

CUSTOM_FILTERS = {
    "sepia": _sepia, "warm": _warm, "cool": _cool, "vintage": _vintage,
    "cinematic": _cinematic, "dramatic": _dramatic, "fade": _fade,
    "soft": _soft, "hdr": _hdr, "vignette": _vignette,
    "grayscale": ImageOps.grayscale, "gray": ImageOps.grayscale, "grey": ImageOps.grayscale, "bw": ImageOps.grayscale,
    "negative": ImageOps.invert, "mirror": ImageOps.mirror,
    "flip": ImageOps.flip, "sharpen": lambda im: im.filter(ImageFilter.UnsharpMask(2, 150, 3)),
    "blur": lambda im: im.filter(ImageFilter.GaussianBlur(5)),
    "contour": lambda im: im.filter(ImageFilter.CONTOUR),
    "emboss": lambda im: im.filter(ImageFilter.EMBOSS),
    "edge": lambda im: im.filter(ImageFilter.FIND_EDGES),
    "detail": lambda im: im.filter(ImageFilter.DETAIL),
    "smooth": lambda im: im.filter(ImageFilter.SMOOTH_MORE),
    "poster": lambda im: ImageOps.posterize(im, 4),
    "solar": lambda im: ImageOps.solarize(im, 128),
    **EXTRA_FILTERS,
}
FILTERS = {**PILGRAM_FILTERS, **CUSTOM_FILTERS}
ALIASES = {"blackwhite": "bw", "black-white": "bw", "gray": "grayscale", "grey": "grayscale"}
FILTER_NAMES = "|".join(sorted((re.escape(k) for k in FILTERS), key=len, reverse=True))

CREATIVE = sorted(set(CUSTOM_FILTERS))
__INFO__ = {
    "Help": "Unified Photo Lab: Glass-button Panel Plus Text Commands For Instagram Presets, Classic And Creative Effects With Adjustable Strength, Chains, Preview Sheet And Random Mode.",
    "Commands": {
        "{CMD}SPLab": {"Help": "Open The Glass-button Photo Lab Panel: Pick A Group, Tap Filters To Build A Chain, Set Strength And Press Apply.", "Reply": ["Photo"]},
        "{CMD}SP<Filter> [Strength]": {"Help": "Apply A Filter To A Replied Photo. Optional Strength 1-100 (Default 100).", "Reply": ["Photo"], "Vars": sorted(FILTERS)},
        "{CMD}SF<Filter> [Strength]": {"Help": "Instagram Preset Shortcut (Legacy Compatible).", "Reply": ["Photo"], "Vars": sorted(PILGRAM_FILTERS)},
        "{CMD}SPFilters": {"Help": "Show All Available Photo Filters."},
        "{CMD}SPPreview [Group]": {"Help": "Contact Sheet Of Filters On Your Photo. Group: Insta, Creative (Default Insta).", "Reply": ["Photo"]},
        "{CMD}SPRandom": {"Help": "Apply A Random Filter.", "Reply": ["Photo"]},
        "{CMD}SPChain <A>+<B>+<C>": {"Help": "Chain Several Filters, e.g. SPChain Vivid+Grain+Vignette.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})
MAX_PIXELS = 40_000_000


def _normalise(name):
    name = str(name or "").strip().lower().replace("_", "").replace("-", "")
    return ALIASES.get(name, name)

def _apply(image, name, strength=100):
    name = _normalise(name)
    if name not in FILTERS:
        raise ValueError("Unknown Filter")
    image = ImageOps.exif_transpose(image).convert("RGB")
    if image.width * image.height > MAX_PIXELS:
        raise ValueError("Image Is Too Large")
    result = FILTERS[name](image)
    if not isinstance(result, Image.Image):
        raise ValueError("Filter Returned An Invalid Image")
    result = result.convert("RGB")
    if strength < 100 and result.size == image.size:
        result = Image.blend(image, result, max(0, strength) / 100)
    return result

def _is_image(message):
    if not message:
        return False
    if getattr(message, "photo", None):
        return True
    mime = (getattr(getattr(message, "file", None), "mime_type", "") or "")
    return mime.startswith("image/")

def _cleanup(*paths):
    for path in paths:
        if path and os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass

async def _fetch_image(event):
    reply = getattr(event, "reply_message", None)
    if not _is_image(reply):
        await event.edit("**֍ ⚠️ Reply To A Photo First.**")
        return None
    return await reply.download_media(file=event.client.PATH)

async def _send(event, output, caption):
    await event.client.send_file(event.chat_id, output, caption=caption,
                                 reply_to=event.reply_message.id if getattr(event, "reply_message", None) else None)
    await event.delete()

async def _run_filter(event, requested, strength=100):
    name = _normalise(requested)
    if name not in FILTERS:
        return await event.edit("**֍ ❌ Filter Not Found. Use SPFilters.**")
    source = output = None
    try:
        await event.edit("**֍ 🎨 Processing Photo...**")
        source = await _fetch_image(event)
        if not source:
            return
        output = str(Path(event.client.PATH) / f"photolab-{secrets.token_hex(5)}.jpg")
        def work():
            with Image.open(source) as image:
                _apply(image, name, strength).save(output, "JPEG", quality=94, optimize=True)
        await asyncio.to_thread(work)
        label = name.title() + (f" · {strength}%" if strength < 100 else "")
        await _send(event, output, (f"✨ {label} Filter Applied.\n🧪 Photo Lab · {len(FILTERS)} Free Filters"))
    except Exception as exc:
        client.LOGS.exception("Photo Lab failed")
        await event.edit(("**֍ ❌ Photo Processing Failed:** ") + str(exc)[:180])
    finally:
        _cleanup(source, output)

def _strength(match, index=2):
    try:
        value = int(match.group(index)) if match.group(index) else 100
    except (IndexError, TypeError, ValueError):
        value = 100
    return max(1, min(100, value))

@client.Command(command=r"SP(" + FILTER_NAMES + r")(?:\s+(\d{1,3}))?")
async def photolab_filter(event):
    await _run_filter(event, event.pattern_match.group(1), _strength(event.pattern_match))

@client.Command(command=r"SF(" + "|".join(sorted((re.escape(k) for k in PILGRAM_FILTERS), key=len, reverse=True)) + r")(?:\s+(\d{1,3}))?")
async def instagram_filter_compat(event):
    await _run_filter(event, event.pattern_match.group(1), _strength(event.pattern_match))

@client.Command(command=r"SPRandom")
async def photolab_random(event):
    await _run_filter(event, random.choice(sorted(FILTERS)))

@client.Command(command=r"SPChain\s+([A-Za-z0-9_\-+ ]+)")
async def photolab_chain(event):
    names = [_normalise(n) for n in re.split(r"[+\s]+", event.pattern_match.group(1).strip()) if n]
    bad = [n for n in names if n not in FILTERS]
    if not names or bad or len(names) > 6:
        return await event.edit(("**֍ ❌ Invalid Filter:** ") + (", ".join(bad) or "1-6 Filters"))
    source = output = None
    try:
        await event.edit("**֍ 🎨 Processing...**")
        source = await _fetch_image(event)
        if not source:
            return
        output = str(Path(event.client.PATH) / f"photolab-{secrets.token_hex(5)}.jpg")
        def work():
            with Image.open(source) as image:
                current = ImageOps.exif_transpose(image).convert("RGB")
                for n in names:
                    current = _apply(current, n)
                current.save(output, "JPEG", quality=94, optimize=True)
        await asyncio.to_thread(work)
        await _send(event, output, "🔗 " + " → ".join(names))
    except Exception as exc:
        client.LOGS.exception("Photo Lab chain failed")
        await event.edit(("**֍ ❌ Processing Failed:** ") + str(exc)[:180])
    finally:
        _cleanup(source, output)

def _sheet(image, names, path):
    thumb = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), (240, 240), Image.LANCZOS)
    cols = 5
    rows = math.ceil(len(names) / cols)
    gap, label = 10, 26
    canvas = Image.new("RGB", (cols * (240 + gap) + gap, rows * (240 + label + gap) + gap), "#16181d")
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(names):
        x = gap + (i % cols) * (240 + gap)
        y = gap + (i // cols) * (240 + label + gap)
        try:
            tile = ImageOps.contain(_apply(thumb, name), (240, 240))
        except Exception:
            tile = thumb
        canvas.paste(tile, (x, y))
        draw.text((x + 4, y + 244), name, fill="white")
    canvas.save(path, "JPEG", quality=86, optimize=True)

@client.Command(command=r"SPPreview(?:\s+(insta|creative|all))?")
async def photolab_preview(event):
    group = (event.pattern_match.group(1) or "insta").lower()
    names = sorted(PILGRAM_FILTERS) if group == "insta" else CREATIVE if group == "creative" else sorted(FILTERS)
    names = [n for n in names if n not in ("gray", "grey")][:60]
    source = output = None
    try:
        await event.edit("**֍ 🖼 Building Preview Sheet...**")
        source = await _fetch_image(event)
        if not source:
            return
        output = str(Path(event.client.PATH) / f"photolab-sheet-{secrets.token_hex(5)}.jpg")
        def work():
            with Image.open(source) as image:
                _sheet(image, names, output)
        await asyncio.to_thread(work)
        await _send(event, output, ("🎞 Filter Preview; Apply With SP<name>."))
    except Exception as exc:
        client.LOGS.exception("Photo Lab preview failed")
        await event.edit(("**֍ ❌ Preview Failed:** ") + str(exc)[:180])
    finally:
        _cleanup(source, output)

@client.Command(command=r"SPFilters")
async def photolab_list(event):
    lines = ["🎨 " + ("Photo Lab Filters"), "",
             f"{len(set(FILTERS))} " + ("Free Filters"), "",
             f"📸 Instagram ({len(PILGRAM_FILTERS)})", " · ".join(sorted(PILGRAM_FILTERS)), "",
             f"🧪 Creative ({len(CUSTOM_FILTERS)})", " · ".join(CREATIVE), "",
             "Example: SPClarendon · SPVintage 60 · SPChain Vivid+Grain · SPPreview Creative"]
    await event.edit("\n".join(lines)[:3900])


# ----------------------------------------------------------------- glass-button panel
KEY = "PHOTOLAB_JOBS"
PAGE_SIZE = 12
STRENGTHS = (25, 50, 75, 100)
GROUPS = {
    "insta": ("📸 Insta", sorted(PILGRAM_FILTERS)),
    "classic": ("🎞 Classic", sorted(set(CUSTOM_FILTERS) - set(EXTRA_FILTERS) - {"gray", "grey", "bw"} | {"bw"})),
    "creative": ("🧪 Creative", sorted(EXTRA_FILTERS)),
}
MAX_CHAIN = 5
PANEL_TEXT = ("🎨 **Photo Lab**\n\n**Group:** `{group}`  **Page:** `{page}/{pages}`\n**Strength:** `{strength}%`\n"
              "**Chain:** {chain}\n\nTap Filters To Add Them To The Chain, Then Press Apply.")


def _pages(group):
    return max(1, math.ceil(len(GROUPS[group][1]) / PAGE_SIZE))


def lab_panel(job, token):
    group, page = job["group"], job["page"]
    chain = " → ".join(f"`{n}`" for n in job["chain"]) or "`(empty, original photo)`"
    body = PANEL_TEXT.format(group=group, page=page + 1, pages=_pages(group), strength=job["strength"], chain=chain)
    mark = lambda ok, label: f"✅ {label}" if ok else label
    sep = lambda: [Button.inline("──────────", f"PLSet:{token}:noop:x")]
    rows = [[Button.inline(mark(group == g, GROUPS[g][0]), f"PLSet:{token}:group:{g}") for g in GROUPS]]
    rows.append(sep())
    names = GROUPS[group][1][page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    for i in range(0, len(names), 3):
        rows.append([Button.inline(mark(n in job["chain"], n.title()), f"PLSet:{token}:add:{n}") for n in names[i:i + 3]])
    rows.append(sep())
    rows.append([Button.inline("⬅️", f"PLSet:{token}:page:-"), Button.inline(f"{page + 1}/{_pages(group)}", f"PLSet:{token}:noop:x"),
                 Button.inline("➡️", f"PLSet:{token}:page:+")])
    rows.append(sep())
    rows.append([Button.inline(mark(job["strength"] == v, f"{v}%"), f"PLSet:{token}:strength:{v}") for v in STRENGTHS])
    rows.append(sep())
    rows.append([Button.inline("↩️ Undo", f"PLSet:{token}:undo:x"), Button.inline("🧹 Clear", f"PLSet:{token}:clear:x"),
                 Button.inline("🎲 Random", f"PLSet:{token}:random:x")])
    rows.append(sep())
    rows.append([Button.inline("📄 File: " + ("On" if job["file"] else "Off"), f"PLSet:{token}:file:x")])
    rows.append(sep())
    rows.append([Button.inline("✅ Apply", f"PLApply:{token}"), Button.inline("❌ Cancel", f"PLCancel:{token}")])
    return body, rows


@client.Command(command=r"SPLab")
async def photolab_panel(event):
    await event.edit("**֍ 🎨 Opening Photo Lab...**")
    reply = getattr(event, "reply_message", None)
    if not _is_image(reply):
        return await event.edit("**֍ ⚠️ Reply To A Photo First.**")
    token = secrets.token_hex(nbytes=5)
    path = await reply.download_media(file=event.client.PATH + f"PhotoLab-{token}-src")
    jobs = event.client.DB.get_key(KEY) or {}
    jobs[token] = {"file": path, "chatid": event.chat_id, "reply_to": reply.id, "group": "insta", "page": 0,
                   "chain": [], "strength": 100, "asfile": False}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"PhotoLab:{token}")
    await res[0].click(event.chat_id, reply_to=reply.id)
    await event.delete()


@client.Inline(pattern=r"PhotoLab\:(.*)")
async def photolab_inline(event):
    token = event.pattern_match.group(1)
    job = (event.user.DB.get_key(KEY) or {}).get(token)
    if not job:
        return
    body, rows = lab_panel(_view(job), token)
    await event.answer([event.builder.article("TNTSelf - Photo Lab", text=body, buttons=rows)])


def _view(job):
    return {**job, "file": job.get("asfile", False), "path": job["file"]}


@client.Callback(data=r"PLSet\:(.*)\:(.*)\:(.*)")
async def photolab_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer("This Request Has Expired.", alert=True)
    if field == "group" and value in GROUPS:
        job["group"], job["page"] = value, 0
    elif field == "page":
        total = _pages(job["group"])
        job["page"] = (job["page"] + (1 if value == "+" else -1)) % total
    elif field == "add" and value in FILTERS:
        if len(job["chain"]) >= MAX_CHAIN:
            return await event.answer(f"Maximum {MAX_CHAIN} Filters In A Chain.", alert=True)
        job["chain"].append(value)
    elif field == "strength" and value.isdigit():
        job["strength"] = max(1, min(100, int(value)))
    elif field == "undo":
        if job["chain"]:
            job["chain"].pop()
    elif field == "clear":
        job["chain"] = []
    elif field == "random":
        job["chain"] = [random.choice(sorted(FILTERS))]
    elif field == "file":
        job["asfile"] = not job.get("asfile", False)
    else:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = lab_panel(_view(job), token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"PLCancel\:(.*)")
async def photolab_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        _cleanup(job.get("file"))
        event.user.DB.set_key(KEY, jobs)
    await event.edit("**֍ ❌ Photo Lab Request Cancelled.**")


@client.Callback(data=r"PLApply\:(.*)")
async def photolab_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer("This Request Has Expired.", alert=True)
    if not job["chain"]:
        return await event.answer("Tap At Least One Filter First.", alert=True)
    event.user.DB.set_key(KEY, jobs)
    output = str(Path(event.user.PATH) / f"photolab-{secrets.token_hex(5)}.jpg")
    chain, strength, source = list(job["chain"]), job["strength"], job["file"]
    try:
        await event.edit("**֍ 🎨 Processing Photo...**")
        def work():
            with Image.open(source) as image:
                current = ImageOps.exif_transpose(image).convert("RGB")
                for n in chain:
                    current = _apply(current, n, strength)
                current.save(output, "JPEG", quality=94, optimize=True)
        await asyncio.to_thread(work)
        await event.user.send_file(job["chatid"], output, caption="🔗 " + " → ".join(chain) + (f" · {strength}%" if strength < 100 else ""),
                                   force_document=job.get("asfile", False), reply_to=job.get("reply_to"))
        await event.edit("**֍ ✅ Done. Press Apply Again To Try Another Variation, Or Cancel To Finish.**",
                         buttons=lab_panel(_view(job), token)[1])
    except Exception as exc:
        client.LOGS.exception("Photo Lab panel failed")
        await event.edit("**֍ ❌ Processing Failed:** " + str(exc)[:180])
    finally:
        _cleanup(output)
