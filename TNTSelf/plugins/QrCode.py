import asyncio
import os
import secrets

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageColor, ImageDraw

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "QrCode"
__INFO__ = {
    "Help": "To Create And Read QR Codes With Styles, Colors And Logo!",
    "Commands": {
        "{CMD}SQrCode <Text>": {"Help": "To Create A QR Code ( Text Or Reply )", "Reply": ["Text"]},
        "{CMD}RQrCode": {"Help": "To Read QR Codes From Photo, Sticker, File, Gif Or Video", "Reply": ["Media"]},
        "{CMD}QrLogo <Text>": {"Help": "To Create A QR Code With The Replied Photo In The Center", "Reply": ["Photo"]},
        "{CMD}QrBg <Text>": {"Help": "To Create A QR Code On The Replied Photo", "Reply": ["Photo"]},
        "{CMD}QrFile <Text>": {"Help": "To Get The QR Code As PNG And SVG Files", "Reply": ["Text"]},
        "{CMD}QrSticker <Text>": {"Help": "To Get The QR Code As A Sticker", "Reply": ["Text"]},
        "{CMD}QrBatch": {"Help": "To Create One QR Code For Each Line ( Max 20 )", "Reply": ["Text"]},
        "{CMD}QrWifi <SSID>|<Password>|<WPA-WEP-nopass>": {"Help": "To Create A Wi-Fi QR Code"},
        "{CMD}QrContact <Name>|<Phone>|<Email>|<Company>": {"Help": "To Create A Contact Card QR Code"},
        "{CMD}QrPhone <Phone>": {"Help": "To Create A Call QR Code"},
        "{CMD}QrSms <Phone>|<Text>": {"Help": "To Create A SMS QR Code"},
        "{CMD}QrMail <Email>|<Subject>|<Body>": {"Help": "To Create An Email QR Code"},
        "{CMD}QrGeo <Lat>|<Long>": {"Help": "To Create A Location QR Code ( Or Reply A Location )"},
        "{CMD}QrEvent <Title>|<Start>|<End>|<Place>": {"Help": "To Create A Calendar QR Code", "Input": {"<Start>": "Like 2026-01-30 18:00"}},
        "{CMD}QrTg <UserName>": {"Help": "To Create A Telegram Profile QR Code"},
        "{CMD}QrColor <FG> <BG>": {"Help": "To Set Colors ( Name Or #Hex )"},
        "{CMD}QrGradient <Color1> <Color2>": {"Help": "To Set A Gradient, Or `Off`"},
        "{CMD}QrStyle <Square-Dots-Rounded-Gapped-VBars-HBars>": {"Help": "To Set The Shape"},
        "{CMD}QrSize <4-30>": {"Help": "To Set The Size Of Each Square"},
        "{CMD}QrBorder <0-10>": {"Help": "To Set The Border"},
        "{CMD}QrLevel <L-M-Q-H>": {"Help": "To Set Error Correction Level"},
        "{CMD}QrSettings": {"Help": "To Getting QR Settings"},
        "{CMD}QrReset": {"Help": "To Reset QR Settings"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "caption": "**{STR} The QrCode Image Is Created!**",
    "notqr": "**{STR} The QrCode Is Not Founded!**",
    "readqr": "**{STR} QrCode Data ( {} ):**\n\n`{}`",
    "readqrs": "**{STR} QrCode Data ({} Codes):**\n\n{}",
    "set": "**{STR} The QrCode {} Was Set To** ( `{}` )",
    "badcolor": "**{STR} Invalid Color!** Use A Name ( `red` ) Or Hex ( `#ff0000` ).",
    "usage": "**{STR} Usage:** `{}`",
    "long": "**{STR} The Text Is Too Long For A QrCode!**",
    "error": "**{STR} The QrCode Is Not Created!**\n**{STR} Error:** ( `{}` )",
    "reset": "**{STR} The QrCode Settings Were Reset!**",
    "settings": "**{STR} QrCode Settings:**\n\n**Style:** ( `{}` )\n**Colors:** ( `{}` On `{}` )\n**Gradient:** ( `{}` )\n**Size:** ( `{}` )\n**Border:** ( `{}` )\n**Level:** ( `{}` )",
}

DEFAULTS = {"style": "square", "fg": "black", "bg": "white", "gradient": None, "size": 12, "border": 3, "level": "H"}
LEVELS = {"L": qrcode.constants.ERROR_CORRECT_L, "M": qrcode.constants.ERROR_CORRECT_M,
          "Q": qrcode.constants.ERROR_CORRECT_Q, "H": qrcode.constants.ERROR_CORRECT_H}


def text(name):
    return client.getstrings(STRINGS)[name]


def settings(db):
    return {**DEFAULTS, **(db.get_key("QR_CFG") or {})}


def save(db, **changes):
    db.set_key("QR_CFG", {**(db.get_key("QR_CFG") or {}), **changes})


def _matrix(data, cfg, level=None):
    code = qrcode.QRCode(error_correction=LEVELS[level or cfg["level"]], border=int(cfg["border"]))
    code.add_data(data)
    code.make(fit=True)
    return code.get_matrix()


def _is_eye(row, col, count, border):
    """The three finder squares must stay solid so every scanner can find the code."""
    r, c, last = row - border, col - border, count - 2 * border - 7
    return (0 <= r < 7 and (0 <= c < 7 or last <= c < last + 7)) or (last <= r < last + 7 and 0 <= c < 7)


def _draw_mask(matrix, cfg):
    box, style, border = int(cfg["size"]), cfg["style"], int(cfg["border"])
    count = len(matrix)
    scale = 4  # drawn large and shrunk for smooth edges
    b = box * scale
    mask = Image.new("L", (count * b, count * b), 0)
    draw = ImageDraw.Draw(mask)

    def dark(r, c):
        return 0 <= r < count and 0 <= c < count and matrix[r][c]

    for r in range(count):
        for c in range(count):
            if not matrix[r][c]:
                continue
            x, y = c * b, r * b
            square = [x, y, x + b - 1, y + b - 1]
            if style == "square" or _is_eye(r, c, count, border):
                draw.rectangle(square, fill=255)
            elif style == "dots":
                draw.ellipse([x + b // 12, y + b // 12, x + b - b // 12, y + b - b // 12], fill=255)
            elif style == "gapped":
                draw.rectangle([x + b // 10, y + b // 10, x + b - b // 10, y + b - b // 10], fill=255)
            elif style == "rounded":
                draw.rounded_rectangle(square, radius=b // 2, fill=255)
                if dark(r, c - 1):
                    draw.rectangle([x, y, x + b // 2, y + b - 1], fill=255)
                if dark(r, c + 1):
                    draw.rectangle([x + b // 2, y, x + b - 1, y + b - 1], fill=255)
                if dark(r - 1, c):
                    draw.rectangle([x, y, x + b - 1, y + b // 2], fill=255)
                if dark(r + 1, c):
                    draw.rectangle([x, y + b // 2, x + b - 1, y + b - 1], fill=255)
            elif style == "vbars":
                pad = b // 10
                draw.rounded_rectangle([x + pad, y, x + b - pad, y + b - 1], radius=b // 3, fill=255)
                if dark(r + 1, c):
                    draw.rectangle([x + pad, y + b // 2, x + b - pad, y + b - 1], fill=255)
                if dark(r - 1, c):
                    draw.rectangle([x + pad, y, x + b - pad, y + b // 2], fill=255)
            else:  # hbars
                pad = b // 10
                draw.rounded_rectangle([x, y + pad, x + b - 1, y + b - pad], radius=b // 3, fill=255)
                if dark(r, c + 1):
                    draw.rectangle([x + b // 2, y + pad, x + b - 1, y + b - pad], fill=255)
                if dark(r, c - 1):
                    draw.rectangle([x, y + pad, x + b // 2, y + b - pad], fill=255)
    return mask.resize((count * box, count * box), Image.LANCZOS)


def _gradient(size, first, second):
    start = np.array(ImageColor.getrgb(first)[:3], dtype=np.float32)
    end = np.array(ImageColor.getrgb(second)[:3], dtype=np.float32)
    steps = np.linspace(0, 1, size[0], dtype=np.float32)
    mix = (steps[None, :] + steps[:, None]) / 2
    pixels = start + (end - start) * mix[..., None]
    return Image.fromarray(pixels.astype(np.uint8), "RGB").convert("RGBA")


def _make(data, cfg, path, logo=None, background=None):
    mask = _draw_mask(_matrix(data, cfg, "H" if logo or background else None), cfg)
    paint = (_gradient(mask.size, *cfg["gradient"]) if cfg["gradient"]
             else Image.new("RGBA", mask.size, cfg["fg"]))
    if background:
        base = Image.open(background).convert("RGBA")
        side = min(base.size)
        base = base.crop(((base.width - side) // 2, (base.height - side) // 2,
                          (base.width + side) // 2, (base.height + side) // 2)).resize(mask.size)
        # Washed out photo, so the code keeps enough contrast to be scanned.
        base = Image.blend(base, Image.new("RGBA", mask.size, cfg["bg"]), 0.6)
    else:
        base = Image.new("RGBA", mask.size, cfg["bg"])
    base.paste(paint, (0, 0), mask)
    if logo:
        mark = Image.open(logo).convert("RGBA")
        side = base.width // 4
        mark.thumbnail((side, side))
        pad = Image.new("RGBA", (mark.width + 16, mark.height + 16), cfg["bg"])
        base.paste(pad, ((base.width - pad.width) // 2, (base.height - pad.height) // 2))
        base.paste(mark, ((base.width - mark.width) // 2, (base.height - mark.height) // 2), mark)
    base.save(path)


def _svg(data, cfg, path):
    matrix = _matrix(data, cfg)
    count, box = len(matrix), int(cfg["size"])
    fg = "#%02x%02x%02x" % ImageColor.getrgb(cfg["fg"])[:3]
    bg = "#%02x%02x%02x" % ImageColor.getrgb(cfg["bg"])[:3]
    cells = "".join(f"M{c} {r}h1v1h-1z" for r in range(count) for c in range(count) if matrix[r][c])
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{count * box}" height="{count * box}" '
                     f'viewBox="0 0 {count} {count}" shape-rendering="crispEdges">'
                     f'<rect width="{count}" height="{count}" fill="{bg}"/><path d="{cells}" fill="{fg}"/></svg>')


def _source(event):
    """The command argument, or the text of the replied message."""
    value = (event.pattern_match.group(1) or "").strip()
    reply = event.reply_message
    if not value and reply:
        value = str(reply.text or reply.caption or "").strip()
    return value


async def _send(event, data, mode="photo", logo=None, background=None):
    if len(data.encode("utf-8")) > 2900:
        return await event.edit(text("long"))
    await event.edit(client.STRINGS["wait"])
    cfg = settings(event.client.DB)
    stem = event.client.PATH + f"QrCode-{secrets.token_hex(3)}"
    paths = [stem + ".png"]
    try:
        await asyncio.to_thread(_make, data, cfg, paths[0], logo, background)
        with untouched():
            caption = text("caption")
            if mode == "sticker":
                paths.append(stem + ".webp")
                Image.open(paths[0]).resize((512, 512)).save(paths[1])
                await event.client.send_sticker(event.chat_id, paths[1])
            elif mode == "file":
                paths.append(stem + ".svg")
                await asyncio.to_thread(_svg, data, cfg, paths[1])
                for path in paths:
                    await event.client.send_document(event.chat_id, path, caption=caption)
            else:
                await event.client.send_photo(event.chat_id, paths[0], caption=caption)
        await event.delete()
    except Exception as exc:
        await event.edit(text("error").format(str(exc)[:200]))
    finally:
        for path in paths:
            if os.path.exists(path):
                os.remove(path)


@client.Command(command=r"(?:SQrCode|QR)(?:\s+([\s\S]+))?")
async def createqrcode(event):
    value = _source(event)
    if not value:
        return await event.edit(client.STRINGS["replytext"])
    await _send(event, value)


@client.Command(command=r"Qr(File|Sticker)(?:\s+([\s\S]+))?")
async def qrfile(event):
    value = (event.pattern_match.group(2) or "").strip()
    if not value and event.reply_message:
        value = str(event.reply_message.text or event.reply_message.caption or "").strip()
    if not value:
        return await event.edit(client.STRINGS["replytext"])
    await _send(event, value, event.pattern_match.group(1).lower())


@client.Command(command="QrBatch")
async def qrbatch(event):
    reply = event.reply_message
    lines = [line.strip() for line in str((reply and (reply.text or reply.caption)) or "").splitlines() if line.strip()]
    if not lines:
        return await event.edit(client.STRINGS["replytext"])
    await event.edit(client.STRINGS["wait"])
    cfg = settings(event.client.DB)
    for line in lines[:20]:
        path = event.client.PATH + f"QrCode-{secrets.token_hex(3)}.png"
        try:
            await asyncio.to_thread(_make, line[:2000], cfg, path)
            with untouched():
                await event.client.send_photo(event.chat_id, path, caption=line[:1000])
        except Exception as exc:
            return await event.edit(text("error").format(str(exc)[:200]))
        finally:
            if os.path.exists(path):
                os.remove(path)
    await event.delete()


@client.Command(command=r"Qr(Logo|Bg)(?:\s+([\s\S]+))?")
async def qrlogo(event):
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    value = (event.pattern_match.group(2) or event.reply_message.caption or "").strip()
    if not value:
        usage = f".Qr{event.pattern_match.group(1).title()} <Text>"
        return await event.edit(text("usage").format(usage))
    photo = await event.reply_message.download_media(event.client.PATH)
    try:
        if event.pattern_match.group(1).lower() == "logo":
            await _send(event, str(value), logo=photo)
        else:
            await _send(event, str(value), background=photo)
    finally:
        if photo and os.path.exists(photo):
            os.remove(photo)


def _esc(value):
    return "".join("\\" + c if c in '\\;,:"' else c for c in value)


def _fields(event, count):
    parts = [part.strip() for part in (event.pattern_match.group(2) or "").split("|", count - 1)]
    return parts + [""] * (count - len(parts))


def _stamp(value):
    digits = "".join(c for c in value if c.isdigit())
    if len(digits) < 8:
        raise ValueError(value)
    return digits[:8] + "T" + (digits[8:14] + "000000")[:6]


@client.Command(command=r"Qr(Wifi|Contact|Phone|Sms|Mail|Geo|Event|Tg)(?:\s+([\s\S]+))?")
async def qrtypes(event):
    kind = event.pattern_match.group(1).lower()
    a, b, c, d = _fields(event, 4)
    location = event.reply_message.location if event.reply_message else None
    data = None
    if kind == "wifi" and a:
        security = (c or ("WPA" if b else "nopass")).upper()
        security = "nopass" if security in ("NOPASS", "NONE", "OPEN") else security
        data = f"WIFI:T:{security};S:{_esc(a)};P:{_esc(b)};;"
    elif kind == "contact" and a and b:
        lines = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{a}", f"TEL:{b}"]
        lines += [f"EMAIL:{c}"] if c else []
        lines += [f"ORG:{d}"] if d else []
        data = "\n".join(lines + ["END:VCARD"])
    elif kind == "phone" and a:
        data = f"tel:{a}"
    elif kind == "sms" and a:
        data = f"SMSTO:{a}:{b}"
    elif kind == "mail" and a:
        data = f"MATMSG:TO:{a};SUB:{_esc(b)};BODY:{_esc(c)};;"
    elif kind == "geo" and location:
        data = f"geo:{location.latitude},{location.longitude}"
    elif kind == "geo" and a and b:
        data = f"geo:{a},{b}"
    elif kind == "event" and a and b:
        try:
            lines = ["BEGIN:VEVENT", f"SUMMARY:{a}", f"DTSTART:{_stamp(b)}", f"DTEND:{_stamp(c or b)}"]
            data = "\n".join(lines + ([f"LOCATION:{d}"] if d else []) + ["END:VEVENT"])
        except ValueError:
            data = None
    elif kind == "tg" and a:
        data = f"https://t.me/{a.lstrip('@')}"
    if not data:
        return await event.edit(text("usage").format(f".Qr{kind.title()} ( See .Help QrCode )"))
    await _send(event, data)


@client.Command(command=r"QrColor\s+(\S+)(?:\s+(\S+))?")
async def qrcolor(event):
    fg = event.pattern_match.group(1)
    if fg.lower() == "reset":
        save(event.client.DB, fg="black", bg="white", gradient=None)
        return await event.edit(text("set").format("Colors", "black On white"))
    bg = event.pattern_match.group(2) or "white"
    try:
        ImageColor.getrgb(fg)
        ImageColor.getrgb(bg)
    except ValueError:
        return await event.edit(text("badcolor"))
    save(event.client.DB, fg=fg, bg=bg, gradient=None)
    await event.edit(text("set").format("Colors", f"{fg} On {bg}"))


@client.Command(command=r"QrGradient\s+(\S+)(?:\s+(\S+))?")
async def qrgradient(event):
    first, second = event.pattern_match.group(1), event.pattern_match.group(2)
    if first.lower() == "off":
        save(event.client.DB, gradient=None)
        return await event.edit(text("set").format("Gradient", "Off"))
    try:
        ImageColor.getrgb(first)
        ImageColor.getrgb(second or "")
    except ValueError:
        return await event.edit(text("badcolor"))
    save(event.client.DB, gradient=[first, second])
    await event.edit(text("set").format("Gradient", f"{first} - {second}"))


@client.Command(command=r"QrStyle (Square|Dots|Rounded|Gapped|VBars|HBars)")
async def qrstyle(event):
    value = event.pattern_match.group(1).lower()
    save(event.client.DB, style=value)
    await event.edit(text("set").format("Style", value.title()))


@client.Command(command=r"Qr(Size|Border) (\d+)")
async def qrnumber(event):
    name = event.pattern_match.group(1).lower()
    low, high = (4, 30) if name == "size" else (0, 10)
    value = max(low, min(int(event.pattern_match.group(2)), high))
    save(event.client.DB, **{name: value})
    await event.edit(text("set").format(name.title(), value))


@client.Command(command=r"QrLevel (L|M|Q|H)")
async def qrlevel(event):
    value = event.pattern_match.group(1).upper()
    save(event.client.DB, level=value)
    await event.edit(text("set").format("Level", value))


@client.Command(command="QrSettings")
async def qrsettings(event):
    cfg = settings(event.client.DB)
    gradient = " - ".join(cfg["gradient"]) if cfg["gradient"] else "Off"
    await event.edit(text("settings").format(
        cfg["style"].title(), cfg["fg"], cfg["bg"], gradient, cfg["size"], cfg["border"], cfg["level"]))


@client.Command(command="QrReset")
async def qrreset(event):
    event.client.DB.del_key("QR_CFG")
    await event.edit(text("reset"))


def _decode(image):
    detector = cv2.QRCodeDetector()
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    variants = [image, gray, cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
                cv2.bitwise_not(gray), cv2.copyMakeBorder(gray, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)]
    height, width = gray.shape[:2]
    if max(height, width) < 900:
        variants.append(cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC))
    elif max(height, width) > 2000:
        variants.append(cv2.resize(gray, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    for variant in variants:
        found = []
        try:
            ok, values, _, _ = detector.detectAndDecodeMulti(variant)
            if ok:
                found = [value for value in values if value]
            if not found:
                value = detector.detectAndDecode(variant)[0]
                found = [value] if value else []
        except cv2.error:
            continue
        if found:
            return list(dict.fromkeys(found))
    return []


def _read(path):
    image = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if image is not None:
        if image.ndim == 3 and image.shape[2] == 4:
            # Transparent stickers are put on white before reading.
            alpha = image[:, :, 3:4].astype(np.float32) / 255
            image = (image[:, :, :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)
        if image.dtype != np.uint8:
            image = cv2.imread(path)
        elif image.ndim == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        return _decode(image)
    video = cv2.VideoCapture(path)
    found, index = [], 0
    while index < 900:
        ok, frame = video.read()
        if not ok:
            break
        if index % 10 == 0:
            found += _decode(frame)
        index += 1
    video.release()
    return list(dict.fromkeys(found))


def _kind(value):
    upper = value.upper()
    for prefix, name in (("WIFI:", "Wi-Fi"), ("BEGIN:VCARD", "Contact"), ("BEGIN:VEVENT", "Event"),
                         ("TEL:", "Phone"), ("SMSTO:", "SMS"), ("MATMSG:", "Email"), ("MAILTO:", "Email"),
                         ("GEO:", "Location"), ("HTTP", "Link")):
        if upper.startswith(prefix):
            return name
    return "Text"


@client.Command(command="RQrCode")
async def readqrcode(event):
    reply = event.reply_message
    if not reply or not (reply.photo or reply.sticker or reply.document or reply.animation or reply.video):
        return await event.edit(client.STRINGS["replymedia"])
    await event.edit(client.STRINGS["wait"])
    path = await reply.download_media(event.client.PATH)
    try:
        results = await asyncio.to_thread(_read, path)
    except Exception as exc:
        client.LOGS.debug("Could not read QR: %s", exc)
        results = []
    finally:
        if path and os.path.exists(path):
            os.remove(path)
    if not results:
        return await event.edit(text("notqr"))
    with untouched():
        if len(results) == 1:
            return await event.edit(text("readqr").format(_kind(results[0]), results[0][:3800]))
        body = "\n\n".join(f"**{i}.** ( {_kind(value)} ) `{value[:500]}`" for i, value in enumerate(results, 1))
        await event.edit(text("readqrs").format(len(results), body[:3800]))
