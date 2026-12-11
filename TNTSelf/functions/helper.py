from TNTSelf import client
from telethon import types, Button
import asyncio
import time
import math
import random
import os


def buttoninline(text, data=None, color=""):
    from TNTSelf.functions.i18n import localize_bot_text
    text = localize_bot_text(text)
    if data is None:
        data = text.encode("utf-8")
    elif not isinstance(data, (bytes, bytearray, memoryview)):
        data = str(data).encode("utf-8")
    else:
        data = bytes(data)
    if len(data) > 64:
        raise ValueError("Callback data cannot exceed Telegram's 64-byte limit")
    styles = {
        "blue": types.KeyboardButtonStyle(bg_primary=True),
        "red": types.KeyboardButtonStyle(bg_danger=True),
        "green": types.KeyboardButtonStyle(bg_success=True),
    }
    return types.KeyboardButtonCallback(text, data, style=styles.get(color))


Button.inline = buttoninline

_original_button_url = Button.url
_original_request_phone = Button.request_phone


def buttonurl(text, *args, **kwargs):
    from TNTSelf.functions.i18n import localize_bot_text
    return _original_button_url(localize_bot_text(text), *args, **kwargs)


def buttonrequestphone(text, *args, **kwargs):
    from TNTSelf.functions.i18n import localize_bot_text
    return _original_request_phone(localize_bot_text(text), *args, **kwargs)


Button.url = buttonurl
Button.request_phone = buttonrequestphone


def progress(event, download=False, upload=False, filename=None):
    started = time.time()
    if download and not filename:
        media = getattr(event, "file", None)
        filename = getattr(media, "name", None)
        if not filename and getattr(event, "reply_message", None):
            filename = getattr(getattr(event.reply_message, "file", None), "name", None)

    async def callback(current, total):
        await create_progress(
            event, current, total, started, download=download,
            upload=upload, filename=filename
        )
    return callback


setattr(types.Message, "progress", progress)
setattr(client, "progress", progress)


async def create_progress(event, current, total, start, download=False, upload=False, filename=None):
    if not total or total <= 0:
        return
    mode = (
        client.STRINGS["progress"]["Down"] if download else
        client.STRINGS["progress"]["Up"] if upload else
        "Transferring"
    )
    now = time.time()
    last_edit = getattr(event, "_tnt_progress_last_edit", 0.0)
    if current < total and now - last_edit < 2.5:
        return
    try:
        event._tnt_progress_last_edit = now
    except Exception:
        pass

    duration = max(now - start, 0.001)
    percent = min(100.0, max(0.0, current * 100 / total))
    speed = max(0.0, current / duration)
    eta_ms = max(0, int((total - current) / speed * 1000)) if speed else 0
    bar = "▰" * int(percent // 5) + "▱" * (20 - int(percent // 5))
    safe_name = os.path.basename(filename) if filename else ""
    file_label = f"**• File Name:** ( `{safe_name}` )\n\n" if safe_name else ""
    text = client.STRINGS["progress"]["Text"].format(
        mode, file_label, bar, round(percent, 2),
        client.functions.convert_bytes(current),
        client.functions.convert_bytes(total),
        client.functions.convert_bytes(speed),
        client.functions.convert_time(eta_ms, ms=True),
        client.functions.convert_time(duration),
    )
    try:
        await event.edit(text)
    except Exception:
        # Edits may fail for messages that were deleted or are not editable.
        client.LOGS.debug("Progress message edit failed", exc_info=True)


setattr(types.Message, "create_progress", create_progress)
setattr(client, "create_progress", create_progress)


async def getuserid(event, number=1):
    inputs = (getattr(event, "text", "") or "").split()
    if len(inputs) > number:
        match = inputs[number]
        inputid = int(match) if match.lstrip("-").isdigit() else match
        try:
            userinfo = await event.client.get_entity(inputid)
            return int(userinfo.id) if isinstance(userinfo, types.User) else 0
        except Exception:
            return 0
    reply = getattr(event, "reply_message", None)
    if reply:
        return int(reply.sender_id or 0)
    if getattr(event, "is_private", False):
        return int(event.chat_id or 0)
    return 0


async def getchatid(event, number=1):
    inputs = (getattr(event, "text", "") or "").split()
    if len(inputs) > number:
        match = inputs[number]
        inputid = int(match.replace("-100", "", 1)) if match.lstrip("-").isdigit() else match
        try:
            chatinfo = await event.client.get_entity(inputid)
            if isinstance(chatinfo, (types.Channel, types.Chat)):
                return int(chatinfo.id)
        except Exception:
            return 0
    if not getattr(event, "is_private", True):
        return int(event.chat_id or 0)
    return 0


def mention(info, custom=None, userid=True):
    if custom is None:
        if isinstance(info, types.User):
            custom = " ".join(part for part in (info.first_name, info.last_name) if part)
        else:
            custom = getattr(info, "title", None) or str(getattr(info, "id", ""))
    custom = str(custom).replace("[", "").replace("]", "")
    if isinstance(info, types.User):
        target = f"@{info.username}" if info.username else f"tg://user?id={info.id}"
        return f"[{custom}]({target})"
    if getattr(info, "username", None):
        return f"[{custom}](https://t.me/{info.username})"
    if getattr(info, "id", None):
        return f"[{custom}](https://t.me/c/{info.id}/-1)"
    return custom


def mediatype(event):
    if not event or not getattr(event, "file", None):
        return None
    if event.photo:
        return "JPG Photo"
    if event.video:
        if event.video_note:
            return "VideoNote"
        if event.gif or event.file.mime_type == "image/gif":
            return "Gif"
        if event.file.mime_type == "video/webm":
            return "VSticker"
        return "Video"
    if event.voice:
        return "Voice"
    if event.audio:
        return "Music"
    if event.sticker:
        if event.file.mime_type == "image/webp":
            return "Sticker"
        if event.file.mime_type == "application/x-tgsticker":
            return "ASticker"
    if event.document:
        mimetype = event.file.mime_type
        types_map = {
            "image/jpeg": "JPG Photo", "image/png": "PNG Photo",
            "video/x-matroska": "MKV Video", "font/ttf": "TTF File",
            "text/plain": "TXT File", "application/zip": "ZIP File",
            "application/pdf": "PDF File",
            "application/vnd.android.package-archive": "APP File",
        }
        return types_map.get(mimetype, "File")
    return "File"


setattr(types.Message, "mediatype", mediatype)


async def save(event):
    forwarded = await event.forward_to(event.client.BACKUP)
    return {"chat_id": event.client.BACKUP, "msg_id": forwarded.id}


setattr(types.Message, "save", save)
