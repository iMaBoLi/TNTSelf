from TNTSelf import client
from telethon import types
import os
import re
import time
import mimetypes
import secrets
from urllib.parse import urlparse, unquote

import aiohttp

__NAME__ = "UrlUpload"
__INFO__ = {
    "Help": "To Download A File From Direct Link And Send It With Custom Name!",
    "Commands": {
        "{CMD}Upload <Link> <Name>": {
            "Help": "To Download File From Link And Send It With The Name",
            "Input": {
                "<Link>": "Direct Download Link",
                "<Name>": "File Name (Optional, Extension Is Added Automatically If Missing)",
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "invlink": "**{STR} The Entered Link** ( `{}` ) **Is Invalid!**",
    "badstatus": "**{STR} The Server Answered With Error:** ( `{}` )",
    "toobig": "**{STR} The File Size** ( `{}` ) **Is Bigger Than Telegram Limit!**",
    "downloading": "**{STR} Downloading File ...**\n\n**{STR} Name:** ( `{}` )",
    "progress": "\n\n`{}%` - `{}` / `{}` - `{}/s`",
    "uploading": "**{STR} Download Completed In** ( `{}` )\n\n`{STR} Uploading ...`",
    "error": "**{STR} Error In Download Or Upload File:**\n\n`{}`",
    "caption": "**{STR} Name:** ( `{}` )\n**{STR} Size:** ( `{}` )\n\n**{STR} Downloaded In:** ( `{}` )\n**{STR} Uploaded In:** ( `{}` )",
    "done": "**{STR} The File Successfully Downloaded And Sent!**",
}

MAX_SIZE = 2000 * 1024 * 1024
CHUNK = 1024 * 512
URLREGEX = re.compile(r"^(https?://\S+)(?:\s+(.+))?$", re.S)
BADCHARS = re.compile(r'[\\/:*?"<>|\r\n\t]+')


def _size(n):
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def _tstr(sec):
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _folder(event):
    c = event.client
    base = getattr(c, "PATH", None) or getattr(getattr(c, "user", None), "PATH", None) or "/tmp/"
    folder = base.rstrip("/") + "/urlupload/"
    os.makedirs(folder, exist_ok=True)
    return folder


def _name_from_response(resp, url):
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=(?:UTF-8'')?([^;]+)", cd, re.I) or re.search(r'filename="?([^";]+)"?', cd, re.I)
    if m:
        return unquote(m.group(1).strip())
    return unquote(os.path.basename(urlparse(url).path)) or "file"


def _final_name(custom, resp, url):
    ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip()
    auto = _name_from_response(resp, url)
    name = BADCHARS.sub(" ", custom or auto).strip()[:200] or "file"
    if not os.path.splitext(name)[1]:
        ext = os.path.splitext(auto)[1] or (mimetypes.guess_extension(ctype) if ctype else "") or ""
        name += ext
    return name, ctype


def _attributes(name, mime):
    attrs = [types.DocumentAttributeFilename(file_name=name)]
    return attrs


async def _safe_edit(event, text):
    try:
        await event.edit(text)
    except Exception:
        pass


@client.Command(command="Upload (.*)", limitCmd=300)
async def urlupload(event):
    await event.edit(client.STRINGS["wait"])
    S = client.getstrings(STRINGS)
    text = event.pattern_match.group(1).strip()
    m = URLREGEX.match(text)
    if not m:
        return await event.edit(S["invlink"].format(text[:200]))
    url, custom = m.group(1), (m.group(2) or "").strip()

    path = None
    try:
        timeout = aiohttp.ClientTimeout(total=None, connect=30, sock_read=60)
        headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status >= 400:
                    return await event.edit(S["badstatus"].format(f"HTTP {resp.status}"))
                total = resp.content_length or 0
                if total > MAX_SIZE:
                    return await event.edit(S["toobig"].format(_size(total)))
                name, mime = _final_name(custom, resp, str(resp.url))
                path = _folder(event) + f"{secrets.token_hex(5)}-{name}"
                head = S["downloading"].format(name)
                await event.edit(head)

                start = last = time.time()
                done = 0
                with open(path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(CHUNK):
                        f.write(chunk)
                        done += len(chunk)
                        if done > MAX_SIZE:
                            raise ValueError("File is bigger than Telegram limit")
                        now = time.time()
                        if now - last > 4:
                            last = now
                            pct = round(done * 100 / total, 1) if total else 0
                            speed = _size(done / max(now - start, 1))
                            await _safe_edit(event, head + S["progress"].format(pct, _size(done), _size(total), speed))

        if not done:
            return await event.edit(S["error"].format("Empty file"))
        t1 = time.time()
        downtime = _tstr(t1 - start)
        await _safe_edit(event, S["uploading"].format(downtime))

        callback = client.progress(event, upload=True, filename=name)
        up = await event.client.upload_file(path, file_name=name, progress_callback=callback)
        uptime = _tstr(time.time() - t1)
        caption = S["caption"].format(name, _size(done), downtime, uptime)
        await event.client.send_file(
            event.chat_id, up, caption=caption, attributes=_attributes(name, mime),
            mime_type=mime or None, force_document=True,
        )
        await event.delete()
    except Exception as e:
        await _safe_edit(event, S["error"].format(str(e)[-800:] or type(e).__name__))
    finally:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
