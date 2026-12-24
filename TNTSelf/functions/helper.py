from TNTSelf import client
from pyrogram import enums
from pyrogram.types import Chat, Message, User
import asyncio
import time
import math
import random
import os


def _file_name(message):
    if not message:
        return None
    for kind in ("document", "video", "audio", "animation", "voice", "video_note", "sticker"):
        media = getattr(message, kind, None)
        if media is not None:
            return getattr(media, "file_name", None)
    return None


def progress(event, download=False, upload=False, filename=None):
    started = time.time()
    if download and not filename:
        filename = _file_name(event) or _file_name(getattr(event, "reply_message", None))

    async def callback(current, total):
        await create_progress(
            event, current, total, started, download=download,
            upload=upload, filename=filename
        )
    return callback


setattr(Message, "progress", progress)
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
    file_label = f"**֍ File Name:** ( `{safe_name}` )\n\n" if safe_name else ""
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


setattr(Message, "create_progress", create_progress)
setattr(client, "create_progress", create_progress)


async def getuserid(event, number=1):
    inputs = (getattr(event, "text", "") or "").split()
    if len(inputs) > number:
        match = inputs[number]
        inputid = int(match) if match.lstrip("-").isdigit() else match
        try:
            userinfo = await event.client.get_entity(inputid)
            return int(userinfo.id) if isinstance(userinfo, User) else 0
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
        inputid = int(match) if match.lstrip("-").isdigit() else match
        try:
            chatinfo = await event.client.get_entity(inputid)
            if isinstance(chatinfo, Chat) and chatinfo.type != enums.ChatType.PRIVATE:
                return int(chatinfo.id)
        except Exception:
            return 0
    if not getattr(event, "is_private", True):
        return int(event.chat_id or 0)
    return 0


def mention(info, custom=None, userid=True):
    if custom is None:
        if isinstance(info, User):
            custom = " ".join(part for part in (info.first_name, info.last_name) if part) or str(info.id)
        else:
            custom = getattr(info, "title", None) or str(getattr(info, "id", ""))
    custom = str(custom).replace("[", "").replace("]", "")
    if isinstance(info, User):
        target = f"@{info.username}" if info.username else f"tg://user?id={info.id}"
        return f"[{custom}]({target})"
    if getattr(info, "username", None):
        return f"[{custom}](https://t.me/{info.username})"
    if getattr(info, "id", None):
        return f"[{custom}](https://t.me/c/{info.id}/-1)"
    return custom


def mediatype(event):
    if not event or not getattr(event, "media", None):
        return None
    if event.photo:
        return "JPG Photo"
    if event.video_note:
        return "VideoNote"
    if event.animation:
        return "Gif"
    if event.video:
        return "VSticker" if event.video.mime_type == "video/webm" else "Video"
    if event.voice:
        return "Voice"
    if event.audio:
        return "Music"
    if event.sticker:
        if event.sticker.is_video:
            return "VSticker"
        return "ASticker" if event.sticker.is_animated else "Sticker"
    if event.document:
        types_map = {
            "image/jpeg": "JPG Photo", "image/png": "PNG Photo",
            "video/x-matroska": "MKV Video", "font/ttf": "TTF File",
            "text/plain": "TXT File", "application/zip": "ZIP File",
            "application/pdf": "PDF File",
            "application/vnd.android.package-archive": "APP File",
        }
        return types_map.get(event.document.mime_type, "File")
    return "File"


setattr(Message, "mediatype", mediatype)


async def save(event):
    forwarded = await event.forward(event.client.BACKUP)
    return {"chat_id": event.client.BACKUP, "msg_id": forwarded.id}


setattr(Message, "save", save)
