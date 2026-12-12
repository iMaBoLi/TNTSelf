import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Link Preview"
__INFO__ = {"Help": "Fetch a web page preview with title, description, canonical URL and social metadata.", "Help_fa": "دریافت پیش‌نمایش وب‌سایت شامل عنوان، توضیحات و اطلاعات Open Graph.",
"Commands": {"{CMD}LinkInfo <URL>": {"Help": "Inspect a web page and show its metadata.", "Help_fa": "بررسی لینک و نمایش مشخصات صفحه."}}}
client.HELP.update({__NAME__: __INFO__})
TIMEOUT = (8, 15)
MAX_BYTES = 2 * 1024 * 1024

def _lang(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB)

def _validate(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Only public HTTP/HTTPS URLs are supported")
    host = parsed.hostname.lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal", ".test")):
        raise ValueError("Local addresses are blocked")
    addresses = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    if not addresses: raise ValueError("Host did not resolve")
    for item in addresses:
        if not ipaddress.ip_address(item[4][0]).is_global: raise ValueError("Private or reserved addresses are blocked")
    return url

def _fetch(url):
    current = url
    for _ in range(5):
        _validate(current)
        response = requests.get(current, headers={"User-Agent": "TNTSelf-LinkPreview/1.0"}, timeout=TIMEOUT, stream=True, allow_redirects=False)
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location"); response.close()
            if not location: raise RuntimeError("Redirect without a destination")
            current = urljoin(current, location); continue
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            response.close(); raise ValueError("The URL does not return an HTML page")
        chunks, total = [], 0
        for chunk in response.iter_content(65536):
            if not chunk: continue
            total += len(chunk)
            if total > MAX_BYTES: response.close(); raise ValueError("Page is larger than 2 MB")
            chunks.append(chunk)
        final_url = response.url; response.close()
        soup = BeautifulSoup(b"".join(chunks), "html.parser")
        def meta(*keys):
            for key in keys:
                tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
                if tag and tag.get("content"): return tag["content"].strip()
            return ""
        title = meta("og:title", "twitter:title") or (soup.title.get_text(" ", strip=True) if soup.title else "")
        description = meta("og:description", "description", "twitter:description")
        image = meta("og:image", "twitter:image")
        canonical = soup.find("link", rel="canonical")
        canonical_url = urljoin(final_url, canonical.get("href")) if canonical and canonical.get("href") else final_url
        return {"url": final_url, "canonical": canonical_url, "title": title, "description": description, "image": urljoin(final_url, image) if image else ""}
    raise RuntimeError("Too many redirects")

@client.Command(command=r"LinkInfo\s+(.+)", limitCmd=15)
async def link_info(event):
    raw = event.pattern_match.group(1).strip()
    await event.edit(client.STRINGS["wait"])
    try:
        data = await asyncio.to_thread(_fetch, raw)
        if _lang(event) == "fa":
            text = f"🌐 **پیش‌نمایش وب‌سایت**\n\n📰 عنوان: {data['title'] or '—'}\n📝 توضیحات: {data['description'] or '—'}\n🔗 آدرس: {data['canonical']}"
        else:
            text = f"🌐 **WEB PAGE PREVIEW**\n\n📰 Title: {data['title'] or '—'}\n📝 Description: {data['description'] or '—'}\n🔗 Canonical: {data['canonical']}"
        image_url = data["image"]
        buttons = [[Button.url("🖼 Open Preview Image", image_url)]] if image_url and urlparse(image_url).scheme in ("http", "https") else []
        buttons.append([Button.url("🌍 Open Website", data["url"])])
        await event.edit(text[:3900], buttons=buttons)
    except Exception as exc:
        message = "❌ دریافت اطلاعات لینک ناموفق بود: " if _lang(event) == "fa" else "❌ Could not inspect this link: "
        await event.edit(message + str(exc)[:220])
