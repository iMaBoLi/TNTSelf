from TNTSelf import client
from telethon import types
import asyncio
import ipaddress
import mimetypes
import os
import re
import secrets
import socket
import time
from urllib.parse import urljoin, urlsplit, unquote

import aiohttp
from bs4 import BeautifulSoup


__NAME__ = "UrlUpload"
__INFO__ = {
    "Help": "Inspect a URL, follow safe redirects, detect the real file and upload it with a custom name.",
    "Help_fa": "بررسی لینک، دنبال‌کردن تغییرمسیرهای امن، تشخیص فایل واقعی و ارسال آن با نام دلخواه.",
    "Commands": {
        "{CMD}Upload <Link> <Name>": {
            "Help": "Download a direct file link or resolve a common webpage download target.",
            "Help_fa": "دانلود لینک مستقیم فایل یا استخراج لینک دانلود از صفحه‌های رایج.",
            "Input": {
                "<Link>": "HTTP or HTTPS URL",
                "<Name>": "Optional custom filename; extension is detected automatically",
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "invlink": "**{STR} The entered URL is invalid or unsafe:** ( `{}` )",
    "badstatus": "**{STR} The server returned:** ( `{}` )",
    "toobig": "**{STR} File size exceeds the 2 GB limit:** ( `{}` )",
    "downloading": "**{STR} Inspecting and downloading file...**\n\n**{STR} Name:** ( `{}` )",
    "progress": "\n\n`{}%` - `{}` / `{}` - `{}/s`",
    "uploading": "**{STR} Download completed in** ( `{}` )\n\n**{STR} Uploading...**",
    "error": "**{STR} Could not download or upload this URL:**\n\n`{}`",
    "caption": "**{STR} Name:** ( `{}` )\n**{STR} Size:** ( `{}` )\n\n**{STR} Downloaded in:** ( `{}` )\n**{STR} Uploaded in:** ( `{}` )",
    "done": "**{STR} File downloaded and sent successfully!**",
    "webpage": "**{STR} This page does not expose a downloadable file. Send a direct file URL instead.**",
}
MAX_SIZE = 2 * 1024 * 1024 * 1024
CHUNK = 512 * 1024
MAX_REDIRECTS = 10
MAX_PAGE_BYTES = 2 * 1024 * 1024
BADCHARS = re.compile(r'[\\/:*?"<>|\r\n\t]+')


def _size(value):
    value = float(value or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


def _duration(seconds):
    seconds = int(max(0, seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"


def _folder(event):
    base = getattr(event.client, "PATH", None) or "/tmp/"
    folder = os.path.join(base, "urlupload")
    os.makedirs(folder, exist_ok=True)
    return folder


async def _validate_url(url):
    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not accepted.")
    host = parsed.hostname.rstrip(".")
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        records = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except Exception as exc:
        raise ValueError("The host could not be resolved.") from exc
    addresses = {record[4][0].split("%", 1)[0] for record in records}
    if not addresses:
        raise ValueError("The host has no public address.")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise ValueError("Private, local and reserved network addresses are blocked.")
    return url


def _filename_from_response(response, url):
    disposition = response.headers.get("Content-Disposition", "")
    match = re.search(r"filename\*\s*=\s*UTF-8''([^;]+)", disposition, re.I)
    if match:
        candidate = unquote(match.group(1).strip().strip('"'))
    else:
        match = re.search(r'filename\s*=\s*"?([^";]+)', disposition, re.I)
        candidate = unquote(match.group(1).strip()) if match else ""
    if not candidate:
        candidate = unquote(os.path.basename(urlsplit(url).path))
    return candidate or "download"


def _safe_name(custom, response, url):
    original = _filename_from_response(response, url)
    name = BADCHARS.sub("_", (custom or original)).strip(" ._")[:180] or "download"
    content_type = (response.headers.get("Content-Type") or "").split(";", 1)[0].lower().strip()
    extension = os.path.splitext(original)[1]
    if not os.path.splitext(name)[1]:
        name += extension or mimetypes.guess_extension(content_type) or ""
    return name, content_type


def _extract_download_target(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    for selector in (
        ('meta[property="og:video"]', "content"),
        ('meta[property="og:audio"]', "content"),
        ('meta[property="og:image"]', "content"),
        ('meta[name="twitter:player:stream"]', "content"),
    ):
        node = soup.select_one(selector[0])
        if node and node.get(selector[1]):
            return urljoin(page_url, node.get(selector[1]))
    candidates = []
    for node in soup.select("a[download][href], a[href]"):
        href = node.get("href", "")
        if not href or href.startswith(("javascript:", "mailto:")):
            continue
        absolute = urljoin(page_url, href)
        path = urlsplit(absolute).path.lower()
        if node.has_attr("download") or re.search(r"\.(zip|rar|7z|pdf|apk|exe|mp4|mkv|mp3|wav|jpg|jpeg|png|webp|gif|docx?|xlsx?|pptx?)$", path):
            candidates.append(absolute)
    return candidates[0] if candidates else None


async def _open_file(session, initial_url):
    current = initial_url
    for _ in range(MAX_REDIRECTS + 1):
        await _validate_url(current)
        response = await session.get(current, allow_redirects=False)
        if response.status in (301, 302, 303, 307, 308):
            location = response.headers.get("Location")
            response.release()
            if not location:
                raise ValueError("The server returned an invalid redirect.")
            current = urljoin(current, location)
            continue
        if response.status >= 400:
            status = response.status
            response.release()
            raise RuntimeError(f"HTTP {status}")
        content_type = (response.headers.get("Content-Type") or "").lower()
        if "text/html" in content_type:
            body = await response.content.read(MAX_PAGE_BYTES + 1)
            response.release()
            if len(body) > MAX_PAGE_BYTES:
                raise ValueError("The landing page is too large to inspect.")
            target = _extract_download_target(body, current)
            if not target or target == current:
                raise LookupError("No downloadable file was found on this page.")
            current = target
            continue
        return response, str(response.url)
    raise ValueError("Too many redirects or nested download pages.")


async def _safe_edit(event, value):
    try:
        await event.edit(value)
    except Exception:
        pass


@client.Command(command="Upload (.*)", limitCmd=300)
async def urlupload(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    raw = event.pattern_match.group(1).strip()
    parts = raw.split(None, 1)
    if not parts:
        return await event.edit(strings["invlink"].format("No URL was provided"))
    url = parts[0].strip("<>")
    custom_name = parts[1].strip() if len(parts) > 1 else ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    if len(url) > 4096:
        return await event.edit(strings["invlink"].format("URL too long"))

    path = None
    response = None
    try:
        timeout = aiohttp.ClientTimeout(total=None, connect=25, sock_read=90)
        connector = aiohttp.TCPConnector(limit=4, ttl_dns_cache=0)
        headers = {"User-Agent": "Mozilla/5.0 (compatible; TNTSelf/1.0)", "Accept": "*/*"}
        async with aiohttp.ClientSession(timeout=timeout, connector=connector, headers=headers) as session:
            response, final_url = await _open_file(session, url)
            total = int(response.headers.get("Content-Length", 0) or 0)
            if total > MAX_SIZE:
                raise OverflowError(_size(total))
            name, mime = _safe_name(custom_name, response, final_url)
            head = strings["downloading"].format(name)
            await event.edit(head)
            path = os.path.join(_folder(event), secrets.token_hex(8) + "-" + name)
            started = last_update = time.time()
            done = 0
            with open(path, "wb") as output:
                async for chunk in response.content.iter_chunked(CHUNK):
                    if not chunk:
                        continue
                    done += len(chunk)
                    if done > MAX_SIZE:
                        raise OverflowError(_size(done))
                    if done == len(chunk):
                        prefix = chunk[:512].lstrip().lower()
                        if prefix.startswith((b"<!doctype html", b"<html", b"<head", b"<body")):
                            raise LookupError("The server returned a webpage instead of a file.")
                    output.write(chunk)
                    now = time.time()
                    if now - last_update >= 3:
                        last_update = now
                        pct = min(100, round(done * 100 / total, 1)) if total else 0
                        speed = _size(done / max(now - started, 0.1))
                        await _safe_edit(event, head + strings["progress"].format(pct, _size(done), _size(total), speed))
            response.release()
            response = None

        if not done:
            raise ValueError("The downloaded file is empty.")
        download_time = _duration(time.time() - started)
        await _safe_edit(event, strings["uploading"].format(download_time))
        upload_started = time.time()
        uploaded = await event.client.upload_file(
            path, file_name=name, progress_callback=client.progress(event, upload=True, filename=name)
        )
        upload_time = _duration(time.time() - upload_started)
        caption = strings["caption"].format(name, _size(done), download_time, upload_time)
        await event.client.send_file(
            event.chat_id, uploaded, caption=caption,
            attributes=[types.DocumentAttributeFilename(file_name=name)],
            mime_type=mime if mime and mime != "application/octet-stream" else None,
            force_document=True,
        )
        await event.delete()
    except OverflowError as exc:
        await _safe_edit(event, strings["toobig"].format(str(exc)))
    except LookupError:
        await _safe_edit(event, strings["webpage"])
    except (ValueError, aiohttp.InvalidURL) as exc:
        await _safe_edit(event, strings["invlink"].format(str(exc)[:180]))
    except Exception as exc:
        client.LOGS.warning("URL upload failed: %s", type(exc).__name__)
        await _safe_edit(event, strings["error"].format(str(exc)[-700:] or type(exc).__name__))
    finally:
        if response is not None:
            response.release()
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                client.LOGS.warning("Could not remove temporary upload file: %s", path)
