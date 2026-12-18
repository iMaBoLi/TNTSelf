import asyncio
import hashlib
import mimetypes
import os
from pathlib import Path
from TNTSelf import client

__NAME__ = "File Digest"
__INFO__ = {"Help": "Inspect a replied file and calculate cryptographic hashes.", 
"Commands": {"{CMD}FileInfo": {"Help": "Show file name, size, MIME type, SHA-256 and MD5."}}}
client.HELP.update({__NAME__: __INFO__})


def _size(value):
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(value)
    for unit in units:
        if size < 1024 or unit == units[-1]: return f"{size:.2f} {unit}"
        size /= 1024

def _hash_file(path):
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk); md5.update(chunk)
    return sha.hexdigest(), md5.hexdigest()

@client.Command(command="FileInfo", limitCmd=10)
async def file_info(event):
    reply = event.reply_message
    if not reply or not getattr(reply, "media", None):
        return await event.edit("Reply to a document or media file.")
    declared_size = getattr(getattr(reply, "file", None), "size", None)
    if declared_size and declared_size > 100 * 1024 * 1024:
        return await event.edit("Maximum supported file size is 100 MB.")
    await event.edit(client.STRINGS["wait"])
    path = None
    try:
        path = await reply.download_media(file=event.client.PATH)
        if not path or not os.path.isfile(path): raise RuntimeError("Download failed")
        size = os.path.getsize(path)
        if size > 100 * 1024 * 1024:
            return await event.edit("Maximum supported file size is 100 MB.")
        sha256, md5 = await asyncio.to_thread(_hash_file, path)
        name = Path(path).name
        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
        text = f"🧾 **FILE REPORT**\n\n📄 Name: {name}\n📦 Size: {_size(size)}\n🧩 MIME: {mime}\n\n🔐 **SHA-256**\n{sha256}\n\n🔏 **MD5**\n{md5}"
        await event.edit(text)
    except Exception as exc:
        await event.edit(("File inspection failed: ") + str(exc)[:200])
    finally:
        if path and os.path.isfile(path):
            try: os.remove(path)
            except OSError: pass
