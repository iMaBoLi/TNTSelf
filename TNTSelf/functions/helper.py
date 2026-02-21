from TNTSelf import client
from traceback import format_exc
from telethon import types, Button
import asyncio
import time
import math
import random
import os

def buttoninline(text, data=None, color=""):
        if not data:
            data = text.encode('utf-8')
        elif not isinstance(data, (bytes, bytearray, memoryview)):
            data = str(data).encode('utf-8')
        if len(data) > 64:
            raise ValueError("Too Many Bytes For The Data")
        if color == "blue":
            style = types.KeyboardButtonStyle(bg_primary=True,icon=5323714119189145160)
        elif color == "red":
            style = types.KeyboardButtonStyle(bg_danger=True,icon=5323714119189145160)
        elif color == "green":
            style = types.KeyboardButtonStyle(bg_success=True, icon=5323714119189145160)
        else:
            style = None
        return types.KeyboardButtonCallback(text, data, style=style)

Button.inline = buttoninline

def progress(event, download=False, upload=False, filename=None):
    newtime = time.time()
    if download and not filename:
        if event.file:
            filename = event.file.name
        elif event.to_dict().get("reply_message", None) and event.reply_message and event.reply_message.file:
            filename = event.reply_message.file.name
    callback = lambda current, total: event.client.loop.create_task(create_progress(event, current, total, newtime, download, upload, filename))
    return callback

setattr(types.Message, "progress", progress)
setattr(client, "progress", progress)

async def create_progress(event, current, total, start, download=False, upload=False, filename=None):
    filename = f"**• File Name:** ( `{os.path.basename(filename)}` )\n\n" if filename else " "
    if download:
        strmode = client.STRINGS["progress"]["Down"] + " ..."
    elif upload:
        strmode = client.STRINGS["progress"]["Up"] + " ..."
    if total < 5120:
        if event.to_dict().get("text") and event.text != strmode:
            await event.edit(strmode)
        return
    edittime = 0
    duration = time.time() - start
    if time.time() - edittime >= 5 and ((duration != 0 and (round(duration % 8.00) == 0 or round(duration) in [5, 10])) or current == total):
        perc = current * 100 / total
        speed = current / duration
        speed = speed if speed else 1
        eta = round((total - current) / speed) * 1000
        strings = "".join("▰" for i in range(math.floor(perc / 5)))
        strings += "".join("▱" for i in range(20 - len(strings)))
        text = client.STRINGS["progress"]["Text"].format(strmode, filename, strings, round(perc, 2), client.functions.convert_bytes(current), client.functions.convert_bytes(total), client.functions.convert_bytes(speed), client.functions.convert_time(eta), client.functions.convert_time(duration))
        try:
            await event.edit(text)
            edittime = time.time()
        except:
            pass

setattr(types.Message, "create_progress", create_progress)
setattr(client, "create_progress", create_progress)

async def getuserid(event, number=1):
    userid = 0
    inputs = event.text.split(" ")
    if len(inputs) > number:
        match = inputs[number]
        inputid = int(match) if match.isdigit() else str(match)
        try:
            userinfo = await event.client.get_entity(inputid)
            if isinstance(userinfo, types.User):
                userid = userinfo.id
        except:
            pass
    elif event.reply_message:
        userid = event.reply_message.sender_id
    elif event.is_private:
        userid = event.chat_id
    return int(userid)

async def getchatid(event, number=1):
    chatid = 0
    inputs = event.text.split(" ")
    if len(inputs) > number:
        match = str(inputs[number])
        match = match.replace("-100", "")
        inputid = int(match) if match.isdigit() else match
        try:
            chatinfo = await event.client.get_entity(inputid)
            if isinstance(chatinfo, types.Channel) or isinstance(chatinfo, types.Chat):
                chatid = chatinfo.id
        except:
            pass
    elif not event.is_private:
        chatid = event.chat_id
    return int(chatid)

def mention(info, custom=None, userid=True):
    if not custom:
        if isinstance(info, types.User):
           custom = f"{info.first_name} {info.last_name}" if info.last_name else info.first_name
        else:
           custom = info.title
    custom = str(custom).replace("[", "").replace("]", "")
    if isinstance(info, types.User):
        if info.username:
            men = f"[{custom}](@{info.username})"
        else:
            men = f"[{custom}](tg://user?id={info.id})"
        return men
    else:
        if info.username:
            men = f"[{custom}](https://t.me/{info.username})"
        else:
            return f"[{custom}](https://t.me/c/{info.id}/-1)"

def mediatype(event):
    if not event or not event.file: return None
    if event.photo:
        filetype = "JPG Photo"
    elif event.video:
        if event.video_note:
            filetype = "VideoNote"
        elif event.gif or event.file.mime_type == "image/gif":
            filetype = "Gif"
        elif event.file.mime_type == "video/webm":
            filetype = "VSticker"
        else:
            filetype = "Video"
    elif event.voice:
        filetype = "Voice"
    elif event.audio:
        filetype = "Music"
    elif event.sticker:
        if event.file.mime_type == "image/webp":
            filetype = "Sticker"
        elif event.file.mime_type == "application/x-tgsticker":
            filetype = "ASticker"
    elif event.document:
        mimetype = event.file.mime_type
        TYPES = {
            "image/jpeg": "JPG Photo",
            "image/png": "PNG Photo",
            "video/x-matroska": "MKV Video",
            "font/ttf": "TTF File",
            "text/plain": "TXT File",
            "application/zip": "ZIP File",
            "application/pdf": "PDF File",
            "application/vnd.android.package-archive": "APP File",
        }
        filetype = TYPES[mimetype] if mimetype in TYPES else "File"
    return filetype

setattr(types.Message, "mediatype", mediatype)

async def save(event):
    forward = await event.forward_to(event.client.BACKUP)
    info = {"chat_id": event.client.BACKUP, "msg_id": forward.id}
    return info

setattr(types.Message, "save", save)