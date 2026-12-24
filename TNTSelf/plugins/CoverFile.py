import asyncio
import os
import secrets

from PIL import Image

from TNTSelf import client

__NAME__ = "Cover File"
__INFO__ = {
    "Help": "Set A Cover (Thumbnail) For Files, Music And Videos — And Embed Real Cover Art Into MP3/FLAC/M4A Tags.",
    "Commands": {
        "{CMD}SetCover": {"Help": "Save The Replied Photo (Or The Thumbnail Of The Replied File/Video/Music) As Your Cover.", "Reply": ["Photo"]},
        "{CMD}AddCover": {"Help": "Add Your Saved Cover To The Replied File / Video / Music (Audio Also Gets Embedded Art).", "Reply": ["File", "Music", "Video"]},
        "{CMD}GetCover": {"Help": "Get The Cover Of A File; For Music The Embedded Art Is Extracted Too.", "Reply": ["File", "Video", "Music"]},
        "{CMD}DelCover": {"Help": "Delete Your Saved Cover."},
        "{CMD}CoverInfo": {"Help": "Show Whether A Cover Is Saved."},
        "{CMD}CoverTag <Title>|<Artist>": {"Help": "Edit The Title/Artist Tags Of The Replied Music (Keeps Its Cover). Artist Optional.", "Reply": ["Music"]},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "save": "**{STR} The Cover Photo For Files Has Been Saved!**",
    "notsave": "**{STR} The Cover Photo Is Not Saved!**",
    "adding": "**{STR} Adding Cover To Your File ...**",
    "added": "**{STR} The Cover Photo Is Added To Your File!**",
    "notcover": "**{STR} The File Has No Cover Photo!**",
    "getcover": "**{STR} The Cover Photo For File!**",
    "delcover": "**{STR} The Saved Cover Has Been Deleted!**",
    "failed": "**{STR} Failed:** `{}`",
    "tagged": "**{STR} Music Tags Updated!**",
}
AUDIO_EXT = (".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".aac", ".wma")


def _thumb(message):
    media = message.document or message.video or message.audio
    thumbs = getattr(media, "thumbs", None)
    return thumbs[-1].file_id if thumbs else None


def _prepare_cover(src, dst):
    """Telegram thumbnails must be JPEG ≤ 320px, < 200KB."""
    im = Image.open(src).convert("RGB")
    im.thumbnail((320, 320))
    im.save(dst, "JPEG", quality=85)
    return dst


def _embed(file, cover_path):
    import music_tag
    tags = music_tag.load_file(file)
    with open(cover_path, "rb") as fh:
        tags["artwork"] = fh.read()
    tags.save()


def _extract(file, out):
    import music_tag
    art = music_tag.load_file(file)["artwork"]
    data = art.first.data if art and art.first else None
    if not data:
        return None
    with open(out, "wb") as fh:
        fh.write(data)
    return out


async def _saved_cover(event):
    info = event.client.DB.get_key("FILE_COVER") or {}
    if not info:
        return None
    try:
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        if not get or not get.media:
            return None
        path = event.client.PATH + f"Cover-{secrets.token_hex(3)}.png"
        await get.download_media(path)
        return path if os.path.exists(path) else None
    except Exception:
        return None


@client.Command(command="SetCover")
async def setcover(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_reply:
        return await event.edit(client.STRINGS["reply"].format("Photo / File / Music"))
    reply = event.reply_message
    if reply.photo or client.functions.mediatype(reply) == "Photo":
        info = await reply.save()
    else:
        fid = _thumb(reply)
        if not fid:
            return await event.edit(client.getstrings(STRINGS)["notcover"])
        path = await event.client.download_media(fid, file_name=event.client.PATH + f"CT-{secrets.token_hex(3)}.jpg")
        try:
            sent = await event.client.send_file(event.client.REALM, path)
            info = await sent.save()
        finally:
            if path and os.path.exists(path):
                os.remove(path)
    event.client.DB.set_key("FILE_COVER", info)
    await event.edit(client.getstrings(STRINGS)["save"])


@client.Command(command="DelCover")
async def delcover(event):
    event.client.DB.del_key("FILE_COVER")
    await event.edit(client.getstrings(STRINGS)["delcover"])


@client.Command(command="CoverInfo")
async def coverinfo(event):
    await event.edit(client.STRINGS["wait"])
    path = await _saved_cover(event)
    if not path:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    try:
        w, h = await asyncio.to_thread(lambda: Image.open(path).size)
        await event.client.send_file(event.chat_id, path, caption=f"**֍ Saved Cover:** `{w}x{h}`")
        await event.delete()
    finally:
        os.remove(path)


@client.Command(command="AddCover")
async def addcover(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["File", "Music", "Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    raw = await _saved_cover(event)
    if not raw:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    cover = event.client.PATH + f"CoverT-{secrets.token_hex(3)}.jpg"
    file = None
    try:
        await asyncio.to_thread(_prepare_cover, raw, cover)
        callback = event.progress(download=True)
        file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
        await event.edit(client.getstrings(STRINGS)["adding"])
        if file.lower().endswith(AUDIO_EXT):
            try:
                await asyncio.to_thread(_embed, file, raw)
            except Exception:
                pass  # tags unsupported: the Telegram thumbnail still applies
        caption = event.reply_message.caption or client.getstrings(STRINGS)["added"]
        callback = event.progress(upload=True)
        await event.client.send_file(event.chat_id, file, thumb=cover, caption=caption, progress_callback=callback)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in (file, cover, raw):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command="GetCover")
async def getcover(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["File", "Video", "Music"]):
        return await event.edit(reply)
    reply = event.reply_message
    cover = file = None
    try:
        fid = _thumb(reply)
        if fid:
            cover = await event.client.download_media(fid, file_name=event.client.PATH)
        elif client.functions.mediatype(reply) in ("Music", "File") and reply.file.size <= client.MAX_SIZE:
            file = await reply.download_media(event.client.PATH)
            if file.lower().endswith(AUDIO_EXT):
                cover = await asyncio.to_thread(_extract, file, event.client.PATH + f"CoverArt-{secrets.token_hex(3)}.jpg")
        if not cover:
            return await event.edit(client.getstrings(STRINGS)["notcover"])
        await event.client.send_file(event.chat_id, cover, caption=client.getstrings(STRINGS)["getcover"])
        await event.client.send_file(event.chat_id, cover, force_document=True)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in (cover, file):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command=r"CoverTag ([^|]+)(?:\|(.+))?")
async def covertag(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Music"]):
        return await event.edit(reply)
    title = event.pattern_match.group(1).strip()
    artist = (event.pattern_match.group(2) or "").strip()
    file = None
    try:
        file = await event.reply_message.download_media(event.client.PATH, progress_callback=event.progress(download=True))
        import music_tag

        def edit():
            tags = music_tag.load_file(file)
            tags["title"] = title
            if artist:
                tags["artist"] = artist
            tags.save()
        await asyncio.to_thread(edit)
        thumb = None
        fid = _thumb(event.reply_message)
        if fid:
            thumb = await event.client.download_media(fid, file_name=event.client.PATH)
        try:
            await event.client.send_file(event.chat_id, file, thumb=thumb, caption=client.getstrings(STRINGS)["tagged"],
                                         progress_callback=event.progress(upload=True))
        finally:
            if thumb and os.path.exists(thumb):
                os.remove(thumb)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
    finally:
        if file and os.path.exists(file):
            os.remove(file)
