import asyncio
import os
import secrets

import cv2
import numpy as np
import qrcode
from PIL import Image

from TNTSelf import client

__NAME__ = "QrCode"
__INFO__ = {
    "Help": "Create (text, Wi-Fi, contact, link, colors, logo) and read QR codes.",
    "Commands": {
        "{CMD}SQrCode [Text]": {"Help": "Create a QR code from the given text or the replied text.", "Reply": ["Text"]},
        "{CMD}RQrCode": {"Help": "Read QR code(s) from a photo / image file.", "Reply": ["Photo"]},
        "{CMD}QrColor <FG> <BG>": {"Help": "Set QR colors (names or #hex), e.g. QrColor #000000 white. `QrColor reset` to restore."},
        "{CMD}QrWifi <SSID>|<Password>|<WPA-WEP-nopass>": {"Help": "QR code that connects to a Wi-Fi network."},
        "{CMD}QrContact <Name>|<Phone>|[Email]": {"Help": "QR code with a contact card (vCard)."},
        "{CMD}QrLogo": {"Help": "Make a QR code from the replied text with the replied photo as the center logo.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "caption": "**{STR} The QrCode Image Is Created!**",
    "notqr": "**{STR} The QrCode Is Not Founded!**",
    "readqr": "**{STR} QrCode Data:**\n( `{}` )",
    "readqrs": "**{STR} QrCode Data ({} codes):**\n\n{}",
    "color": "**{STR} QrCode Colors:** `{}` on `{}`",
    "badcolor": "**{STR} Invalid color.** Use a name (`red`) or hex (`#ff0000`).",
}


def _colors(db):
    c = db.get_key("QR_COLORS")
    return (c[0], c[1]) if isinstance(c, (list, tuple)) and len(c) == 2 else ("black", "white")


def _make(data, fg, bg, logo=None, path=None):
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=12, border=3)
    code.add_data(data)
    code.make(fit=True)
    img = code.make_image(fill_color=fg, back_color=bg).convert("RGBA")
    if logo:
        lg = Image.open(logo).convert("RGBA")
        side = img.width // 4
        lg.thumbnail((side, side))
        pad = Image.new("RGBA", (lg.width + 16, lg.height + 16), bg)
        img.paste(pad, ((img.width - pad.width) // 2, (img.height - pad.height) // 2))
        img.paste(lg, ((img.width - lg.width) // 2, (img.height - lg.height) // 2), lg)
    img.save(path)
    return path


async def _send(event, data, logo=None):
    fg, bg = _colors(event.client.DB)
    path = event.client.PATH + f"QrCode-{secrets.token_hex(3)}.png"
    try:
        await asyncio.to_thread(_make, data, fg, bg, logo, path)
        caption = client.getstrings(STRINGS)["caption"]
        await event.client.send_file(event.chat_id, path, caption=caption)
        await event.client.send_file(event.chat_id, path, force_document=True)
    finally:
        if os.path.exists(path):
            os.remove(path)
    await event.delete()


@client.Command(command=r"SQrCode(?: (.+))?")
async def createqrcode(event):
    await event.edit(client.STRINGS["wait"])
    text = (event.pattern_match.group(1) or "").strip()
    if not text:
        if not event.reply_message or not (event.reply_message.text or event.reply_message.caption):
            return await event.edit(client.STRINGS["replytext"])
        text = str(event.reply_message.text or event.reply_message.caption)
    if len(text) > 2000:
        return await event.edit("**⚠️ Text is too long for a QR code (max 2000).**")
    try:
        await _send(event, text)
    except Exception as exc:
        await event.edit(f"**❌ Failed:** `{str(exc)[:150]}`")


@client.Command(command=r"QrColor (.+)")
async def qrcolor(event):
    arg = event.pattern_match.group(1).strip()
    if arg.lower() == "reset":
        event.client.DB.del_key("QR_COLORS")
        return await event.edit(client.getstrings(STRINGS)["color"].format("black", "white"))
    parts = arg.split()
    fg, bg = parts[0], (parts[1] if len(parts) > 1 else "white")
    from PIL import ImageColor
    try:
        ImageColor.getrgb(fg)
        ImageColor.getrgb(bg)
    except ValueError:
        return await event.edit(client.getstrings(STRINGS)["badcolor"])
    event.client.DB.set_key("QR_COLORS", [fg, bg])
    await event.edit(client.getstrings(STRINGS)["color"].format(fg, bg))


def _esc(value):
    return "".join("\\" + c if c in '\\;,:"' else c for c in value)


@client.Command(command=r"QrWifi (.+)")
async def qrwifi(event):
    await event.edit(client.STRINGS["wait"])
    parts = [p.strip() for p in event.pattern_match.group(1).split("|")]
    ssid = parts[0]
    password = parts[1] if len(parts) > 1 else ""
    kind = (parts[2] if len(parts) > 2 else ("WPA" if password else "nopass")).upper()
    kind = "nopass" if kind in ("NOPASS", "NONE", "OPEN") else kind
    data = f"WIFI:T:{kind};S:{_esc(ssid)};P:{_esc(password)};;"
    await _send(event, data)


@client.Command(command=r"QrContact (.+)")
async def qrcontact(event):
    await event.edit(client.STRINGS["wait"])
    parts = [p.strip() for p in event.pattern_match.group(1).split("|")]
    if len(parts) < 2:
        return await event.edit("**⚠️ Usage:** `QrContact Name|Phone|Email`")
    lines = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{parts[0]}", f"TEL:{parts[1]}"]
    if len(parts) > 2 and parts[2]:
        lines.append(f"EMAIL:{parts[2]}")
    lines.append("END:VCARD")
    await _send(event, "\n".join(lines))


@client.Command(command="QrLogo")
async def qrlogo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    text = (event.reply_message.caption or "").strip()
    if not text:
        return await event.edit("**⚠️ The replied photo needs a caption (the QR text).**")
    logo = await event.reply_message.download_media(event.client.PATH)
    try:
        await _send(event, text, logo)
    except Exception as exc:
        await event.edit(f"**❌ Failed:** `{str(exc)[:150]}`")
    finally:
        if logo and os.path.exists(logo):
            os.remove(logo)


def _decode(path):
    image = cv2.imread(path)
    if image is None:
        return []
    detector = cv2.QRCodeDetector()
    variants = [image]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    variants.append(gray)
    variants.append(cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1])
    variants.append(cv2.bitwise_not(gray))
    h, w = gray.shape[:2]
    if max(h, w) < 900:
        variants.append(cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC))
    elif max(h, w) > 2000:
        variants.append(cv2.resize(gray, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    found = []
    for v in variants:
        try:
            ok, infos, _, _ = detector.detectAndDecodeMulti(v)
            if ok:
                found += [i for i in infos if i]
        except Exception:
            pass
        if not found:
            try:
                text, _, _ = detector.detectAndDecode(v)
                if text:
                    found.append(text)
            except Exception:
                pass
        if found:
            break
    return list(dict.fromkeys(found))


@client.Command(command="RQrCode")
async def readqrcode(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    qrimg = await event.reply_message.download_media(event.client.PATH)
    try:
        results = await asyncio.to_thread(_decode, qrimg)
    finally:
        if qrimg and os.path.exists(qrimg):
            os.remove(qrimg)
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notqr"])
    if len(results) == 1:
        text = results[0][:3800] + (" ..." if len(results[0]) > 3800 else "")
        return await event.edit(client.getstrings(STRINGS)["readqr"].format(text))
    body = "\n".join(f"**{i}.** `{r[:500]}`" for i, r in enumerate(results, 1))
    await event.edit(client.getstrings(STRINGS)["readqrs"].format(len(results), body[:3800]))
