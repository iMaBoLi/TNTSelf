from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import pilgram

from TNTSelf import client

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

CUSTOM_FILTERS = {
    "sepia": _sepia, "warm": _warm, "cool": _cool, "vintage": _vintage,
    "cinematic": _cinematic, "dramatic": _dramatic, "fade": _fade,
    "soft": _soft, "hdr": _hdr, "vignette": _vignette,
    "grayscale": ImageOps.grayscale, "bw": ImageOps.grayscale,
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
}
FILTERS = {**PILGRAM_FILTERS, **CUSTOM_FILTERS}
ALIASES = {"blackwhite": "bw", "black-white": "bw", "gray": "grayscale", "grey": "grayscale"}
FILTER_NAMES = "|".join(sorted((re.escape(k) for k in FILTERS), key=len, reverse=True))

__INFO__ = {
    "Help": "Unified photo editor with Instagram presets and classic effects.",
    "Help_fa": "ویرایشگر یکپارچه عکس با فیلترهای اینستاگرامی و افکت‌های کلاسیک.",
    "Commands": {
        "{CMD}SP<Filter>": {"Help": "Apply a Photo Lab filter to a replied photo.", "Help_fa": "اعمال فیلتر روی عکس ریپلای‌شده.", "Reply": ["Photo"], "Vars": sorted(FILTERS)},
        "{CMD}SF<Filter>": {"Help": "Instagram preset shortcut (legacy compatible).", "Help_fa": "میانبر فیلترهای اینستاگرامی؛ سازگار با دستور قدیمی.", "Reply": ["Photo"], "Vars": sorted(PILGRAM_FILTERS)},
        "{CMD}SPFilters": {"Help": "Show all available photo filters.", "Help_fa": "نمایش فهرست فیلترهای عکس."},
    },
}
client.HELP.update({__NAME__: __INFO__})

def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False

def _normalise(name):
    name = str(name or "").strip().lower().replace("_", "").replace("-", "")
    return ALIASES.get(name, name)

def _apply(image, name):
    name = _normalise(name)
    if name not in FILTERS:
        raise ValueError("Unknown filter")
    image = ImageOps.exif_transpose(image).convert("RGB")
    result = FILTERS[name](image)
    if not isinstance(result, Image.Image):
        raise ValueError("Filter returned an invalid image")
    return result.convert("RGB")

async def _run_filter(event, requested):
    reply = getattr(event, "reply_message", None)
    if not reply or not getattr(reply, "photo", None):
        return await event.edit("⚠️ به یک عکس ریپلای کن." if _fa(event) else "⚠️ Reply to a photo first.")
    name = _normalise(requested)
    if name not in FILTERS:
        return await event.edit("❌ فیلتر پیدا نشد. دستور SPFilters را بزن." if _fa(event) else "❌ Filter not found. Use SPFilters.")
    token = secrets.token_hex(5)
    source = output = None
    await event.edit("🎨 در حال پردازش عکس..." if _fa(event) else "🎨 Processing photo...")
    try:
        source = await reply.download_media(file=event.client.PATH)
        if not source:
            raise RuntimeError("Download failed")
        output = str(Path(event.client.PATH) / f"photolab-{token}.jpg")
        with Image.open(source) as image:
            _apply(image, name).save(output, "JPEG", quality=94, optimize=True)
        label = name.replace("_", " ").title()
        caption = (f"✨ فیلتر {label} اعمال شد.\n🧪 Photo Lab · {len(FILTERS)} فیلتر رایگان"
                   if _fa(event) else f"✨ {label} filter applied.\n🧪 Photo Lab · {len(FILTERS)} free filters")
        await event.client.send_file(event.chat_id, output, caption=caption)
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Photo Lab failed")
        await event.edit(("❌ پردازش عکس ناموفق بود: " if _fa(event) else "❌ Photo processing failed: ") + str(exc)[:180])
    finally:
        for path in (source, output):
            if path and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

@client.Command(command=r"SP(" + FILTER_NAMES + r")")
async def photolab_filter(event):
    await _run_filter(event, event.pattern_match.group(1))

@client.Command(command=r"SF(" + "|".join(sorted((re.escape(k) for k in PILGRAM_FILTERS), key=len, reverse=True)) + r")")
async def instagram_filter_compat(event):
    await _run_filter(event, event.pattern_match.group(1))

@client.Command(command=r"SPBw")
async def photolab_bw(event):
    await _run_filter(event, "bw")

@client.Command(command=r"SPFilters")
async def photolab_list(event):
    sections = [("📸 Instagram", sorted(PILGRAM_FILTERS)), ("🧪 Creative", sorted(CUSTOM_FILTERS))]
    lines = ["🎨 " + ("فیلترهای Photo Lab" if _fa(event) else "Photo Lab filters"), "",
             f"{len(FILTERS)} " + ("فیلتر رایگان" if _fa(event) else "free filters"), ""]
    for label, values in sections:
        lines.extend([label, " · ".join(values), ""])
    lines.append("نمونه: SPClarendon یا SPVintage" if _fa(event) else "Example: SPClarendon or SPVintage")
    await event.edit("\n".join(lines)[:3900])
