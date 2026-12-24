"""Offline background remover (OpenCV GrabCut + colour-key seeding). No websites, no API keys."""
import asyncio
import os
import re
import secrets

import cv2
import numpy as np
from PIL import Image, ImageColor, ImageFilter, ImageOps

from TNTSelf import client

__NAME__ = "RemoveBg"
__INFO__ = {
    "Help": "Remove Or Replace Photo Backgrounds Offline: Transparent PNG, Solid Color, Blurred Or Custom Background, "
            "Sticker Outline, Drop Shadow, Auto Crop And Mask Export.",
    "Commands": {
        "{CMD}RmBg [Options]": {
            "Help": "Cut Out The Subject And Send A Transparent PNG.",
            "Reply": ["Photo"],
            "Input": {"[Options]": "Fast | Hq | Border (Plain/Studio Backgrounds) | Feather=<0-12> | Crop | Shadow | "
                                   "Rect=<x,y,w,h in %> (Limit Where The Subject Is)"},
        },
        "{CMD}RmBgColor <Color> [Options]": {"Help": "Replace The Background With A Color (Name Or #hex).", "Reply": ["Photo"]},
        "{CMD}RmBgBlur [Radius] [Options]": {"Help": "Keep The Subject Sharp And Blur The Background (Portrait Mode).",
                                             "Reply": ["Photo"]},
        "{CMD}RmBgImage [Options]": {"Help": "Place The Subject On Your Saved Background (SetRmBgBack).", "Reply": ["Photo"]},
        "{CMD}SetRmBgBack": {"Help": "Save The Replied Photo As The Background Used By RmBgImage.", "Reply": ["Photo"]},
        "{CMD}RmBgOutline [Color] [Width]": {"Help": "Sticker Style: Cut Out With A Colored Outline (Default White).",
                                             "Reply": ["Photo"]},
        "{CMD}RmBgMask": {"Help": "Send The Black And White Subject Mask.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notcom": "**{STR} The Remove Background Not Completed!**\n**֍ Error:** ( `{}` )",
    "caption": "**{STR} Background Removed!**\n**֍ Mode:** `{}` · **Subject:** `{}%` Of The Image",
    "badcolor": "**{STR} Invalid Color.** Use A Name (`white`) Or Hex (`#ffffff`).",
    "setback": "**{STR} Background Image Saved!**",
    "noback": "**{STR} No Background Saved.** Use `SetRmBgBack` On A Photo First.",
    "nosubject": "**{STR} No Clear Subject Was Found.** Try `RmBg border` For Plain Backgrounds Or `RmBg hq`.",
}
WORK_SIDE = 900
ITERATIONS = {"fast": 3, "auto": 5, "hq": 9}


# --------------------------------------------------------------------- mask

def _border_background(lab):
    """Detect a plain background from the image border. Returns (bg_like mask, reliable)."""
    h, w = lab.shape[:2]
    band = max(3, int(min(h, w) * 0.03))
    border = np.concatenate([lab[:band].reshape(-1, 3), lab[-band:].reshape(-1, 3),
                             lab[:, :band].reshape(-1, 3), lab[:, -band:].reshape(-1, 3)])
    center = np.median(border, axis=0)
    spread = np.mean(np.linalg.norm(border - center, axis=1))
    distance = np.linalg.norm(lab - center, axis=2)
    limit = max(14.0, spread * 2.2)
    similar = (distance < limit).astype(np.uint8)
    # Keep only similar areas connected to the border.
    count, labels = cv2.connectedComponents(similar)
    touching = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    connected = np.isin(labels, list(touching)).astype(np.uint8) if touching else np.zeros_like(similar)
    return connected, spread < 22.0


def _largest_components(fg, keep_ratio=0.04):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if count <= 1:
        return fg
    areas = stats[1:, cv2.CC_STAT_AREA]
    biggest = areas.max()
    out = np.zeros_like(fg)
    for index, area in enumerate(areas, 1):
        if area >= biggest * keep_ratio:
            out[labels == index] = 1
    return out


def _fill_holes(fg, max_ratio=0.01):
    inverse = (1 - fg).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(inverse, connectivity=4)
    h, w = fg.shape
    out = fg.copy()
    for index in range(1, count):
        x, y, cw, ch, area = stats[index]
        touches = x == 0 or y == 0 or x + cw >= w or y + ch >= h
        if not touches and area < max_ratio * h * w:
            out[labels == index] = 1
    return out


def compute_alpha(image, mode="auto", feather=2, rect=None):
    """Return a float alpha mask (0..1) with the size of ``image`` (PIL RGB)."""
    full_w, full_h = image.size
    scale = min(1.0, WORK_SIDE / max(full_w, full_h))
    small = image.resize((max(1, int(full_w * scale)), max(1, int(full_h * scale))), Image.LANCZOS)
    bgr = cv2.cvtColor(np.array(small), cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_like, plain = _border_background(lab)

    if mode == "border":
        fg = (1 - bg_like).astype(np.uint8)
    else:
        if rect:
            rx, ry, rw, rh = rect
            box = (int(w * rx), int(h * ry), max(10, int(w * rw)), max(10, int(h * rh)))
        else:
            box = (int(w * 0.03), int(h * 0.03), int(w * 0.94), int(h * 0.94))
        mask = np.full((h, w), cv2.GC_BGD, np.uint8)
        x, y, bw, bh = box
        mask[y:y + bh, x:x + bw] = cv2.GC_PR_FGD
        if plain or mode == "hq":
            mask[bg_like == 1] = cv2.GC_BGD
        # Probable background near the frame, sure foreground in a small central ellipse.
        edge = max(2, int(min(h, w) * 0.02))
        mask[:edge], mask[-edge:], mask[:, :edge], mask[:, -edge:] = (cv2.GC_BGD,) * 4
        core = np.zeros((h, w), np.uint8)
        cv2.ellipse(core, (x + bw // 2, y + bh // 2), (max(2, bw // 8), max(2, bh // 8)), 0, 0, 360, 1, -1)
        mask[(core == 1) & (mask != cv2.GC_BGD)] = cv2.GC_FGD
        bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        try:
            cv2.grabCut(bgr, mask, None, bgd, fgd, ITERATIONS.get(mode, 5), cv2.GC_INIT_WITH_MASK)
        except cv2.error:
            return None
        fg = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, kernel)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, kernel)
    fg = _largest_components(fg)
    fg = _fill_holes(fg)
    if fg.sum() < 0.005 * h * w or fg.sum() > 0.985 * h * w:
        return None
    alpha = fg.astype(np.float32)
    alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8), iterations=1)  # avoid halos
    alpha = cv2.resize(alpha, (full_w, full_h), interpolation=cv2.INTER_CUBIC)
    sigma = max(0.8, feather * max(full_w, full_h) / 1400)
    alpha = cv2.GaussianBlur(alpha, (0, 0), sigma)
    # Sharpen the soft edge slightly so the cut-out is not ghostly.
    alpha = np.clip((alpha - 0.5) * 1.6 + 0.5, 0, 1)
    return alpha


def cutout(image, alpha):
    rgba = image.convert("RGBA")
    rgba.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
    return rgba


def subject_box(alpha):
    ys, xs = np.where(alpha > 0.1)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def add_shadow(rgba, offset=(18, 24), blur=22, opacity=0.5):
    pad = blur * 3 + max(offset)
    canvas = Image.new("RGBA", (rgba.width + pad * 2, rgba.height + pad * 2), (0, 0, 0, 0))
    shadow = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
    shadow.putalpha(rgba.split()[3].point(lambda v: int(v * opacity)))
    canvas.alpha_composite(shadow, (pad + offset[0], pad + offset[1]))
    canvas = canvas.filter(ImageFilter.GaussianBlur(blur)) if blur else canvas
    canvas.alpha_composite(rgba, (pad, pad))
    return canvas


def add_outline(rgba, color, width):
    alpha = np.array(rgba.split()[3])
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width * 2 + 1, width * 2 + 1))
    grown = cv2.dilate(alpha, kernel)
    pad = width + 2
    out = Image.new("RGBA", (rgba.width + pad * 2, rgba.height + pad * 2), (0, 0, 0, 0))
    ring = Image.new("RGBA", rgba.size, color + (255,))
    ring.putalpha(Image.fromarray(grown).filter(ImageFilter.GaussianBlur(0.8)))
    out.alpha_composite(ring, (pad, pad))
    out.alpha_composite(rgba, (pad, pad))
    return out


def parse_options(text):
    opts = {"mode": "auto", "feather": 2, "crop": False, "shadow": False, "rect": None, "rest": []}
    for token in (text or "").split():
        low = token.lower()
        if low in ITERATIONS or low == "border":
            opts["mode"] = low
        elif low in ("crop", "shadow"):
            opts[low] = True
        elif re.fullmatch(r"feather=\d+", low):
            opts["feather"] = max(0, min(int(low[8:]), 12))
        elif re.fullmatch(r"rect=[\d.]+,[\d.]+,[\d.]+,[\d.]+", low):
            x, y, w, h = (min(1.0, max(0.0, float(v) / 100)) for v in low[5:].split(","))
            if w > 0.05 and h > 0.05:
                opts["rect"] = (x, y, min(w, 1 - x), min(h, 1 - y))
        else:
            opts["rest"].append(token)
    return opts


def render(path, output, kind, opts, extra=None):
    """Create the result file. Returns (final_path, subject_percent) or (None, 0)."""
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    alpha = compute_alpha(image, opts["mode"], opts["feather"], opts["rect"])
    if alpha is None and opts["mode"] != "border":
        alpha = compute_alpha(image, "border", opts["feather"], opts["rect"])
    if alpha is None:
        return None, 0
    percent = round(float((alpha > 0.5).mean()) * 100)
    cut = cutout(image, alpha)
    if kind == "mask":
        Image.fromarray((alpha * 255).astype(np.uint8)).save(output, "PNG")
        return output, percent
    if kind == "blur":
        radius = max(2, int(extra or 12)) * max(image.size) / 1200
        blurred = image.filter(ImageFilter.GaussianBlur(radius)).convert("RGBA")
        blurred.alpha_composite(cut)
        blurred.convert("RGB").save(output, "JPEG", quality=95)
        return output, percent
    if kind == "color":
        base = Image.new("RGBA", image.size, extra + (255,))
        base.alpha_composite(cut)
        base.convert("RGB").save(output, "JPEG", quality=95)
        return output, percent
    if kind == "image":
        back = Image.open(extra).convert("RGB")
        scale = max(image.width / back.width, image.height / back.height)
        back = back.resize((round(back.width * scale), round(back.height * scale)), Image.LANCZOS)
        left, top = (back.width - image.width) // 2, (back.height - image.height) // 2
        base = back.crop((left, top, left + image.width, top + image.height)).convert("RGBA")
        base.alpha_composite(cut)
        base.convert("RGB").save(output, "JPEG", quality=95)
        return output, percent
    if opts["crop"] or kind == "outline":
        box = subject_box(alpha)
        if box:
            cut = cut.crop(box)
    if kind == "outline":
        color, width = extra
        cut = add_outline(cut, color, width)
    if opts["shadow"]:
        cut = add_shadow(cut)
    cut.save(output, "PNG")
    return output, percent


# --------------------------------------------------------------------- commands

async def _process(event, kind, extra=None, text="", background=None):
    strings = client.getstrings(STRINGS)
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo", "File"]):
        return await event.edit(reply)
    opts = parse_options(text)
    token = secrets.token_hex(nbytes=3)
    folder = event.client.PATH
    ext = "jpg" if kind in ("blur", "color", "image") else "png"
    output = folder + f"RemoveBG-{token}.{ext}"
    temp = [output]
    try:
        photo = await event.reply_message.download_media(folder + f"RmBgSrc-{token}")
        if not photo:
            return await event.edit(strings["notcom"].format("Download Failed"))
        temp.append(photo)
        if kind == "image":
            info = event.client.DB.get_key("RMBG_BACK")
            if not info:
                return await event.edit(strings["noback"])
            try:
                message = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
                background = await message.download_media(folder + f"RmBgBack-{token}")
                temp.append(background)
            except Exception:
                return await event.edit(strings["noback"])
            extra = background
        final, percent = await asyncio.to_thread(render, photo, output, kind, opts, extra)
        if not final:
            return await event.edit(strings["nosubject"])
        caption = strings["caption"].format(opts["mode"], percent)
        if ext == "jpg":
            await event.client.send_file(event.chat_id, final, caption=caption)
        else:
            await event.client.send_file(event.chat_id, final, force_document=True, caption=caption)
        await event.delete()
    except Exception as exc:
        client.LOGS.warning("RemoveBg failed: %s", type(exc).__name__)
        await event.edit(strings["notcom"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in temp:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass


@client.Command(command=r"RmBg(?: ([\s\S]*))?", limitCmd=30)
async def rmbg(event):
    await _process(event, "cut", text=event.pattern_match.group(1) or "")


@client.Command(command=r"RmBgColor (\S+)(?: ([\s\S]*))?", limitCmd=30)
async def rmbgcolor(event):
    try:
        color = ImageColor.getrgb(event.pattern_match.group(1))[:3]
    except ValueError:
        return await event.edit(client.getstrings(STRINGS)["badcolor"])
    await _process(event, "color", color, event.pattern_match.group(2) or "")


@client.Command(command=r"RmBgBlur(?: (\d+))?(?: ([\s\S]*))?", limitCmd=30)
async def rmbgblur(event):
    radius = int(event.pattern_match.group(1) or 12)
    await _process(event, "blur", min(radius, 60), event.pattern_match.group(2) or "")


@client.Command(command=r"RmBgImage(?: ([\s\S]*))?", limitCmd=30)
async def rmbgimage(event):
    await _process(event, "image", text=event.pattern_match.group(1) or "")


@client.Command(command=r"RmBgOutline(?: (\S+))?(?: (\d+))?", limitCmd=30)
async def rmbgoutline(event):
    spec = event.pattern_match.group(1) or "white"
    width = event.pattern_match.group(2)
    if spec.isdigit() and not width:
        spec, width = "white", spec
    try:
        color = ImageColor.getrgb(spec)[:3]
    except ValueError:
        return await event.edit(client.getstrings(STRINGS)["badcolor"])
    await _process(event, "outline", (color, max(2, min(int(width or 12), 60))))


@client.Command(command="RmBgMask", limitCmd=30)
async def rmbgmask(event):
    await _process(event, "mask")


@client.Command(command="SetRmBgBack")
async def setrmbgback(event):
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    event.client.DB.set_key("RMBG_BACK", await event.reply_message.save())
    await event.edit(client.getstrings(STRINGS)["setback"])
