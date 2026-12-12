from TNTSelf import client
from telethon import Button, types
from urllib.parse import quote
import asyncio
import os
import re
import secrets
import requests


__NAME__ = "Aparat"
__INFO__ = {
    "Help": "Search Aparat, inspect video details and download available qualities.",
    "Help_fa": "جستجو در آپارات، مشاهده جزئیات و دریافت ویدئو با کیفیت‌های موجود.",
    "Commands": {
        "{CMD}SAparat <Text>": {"Help": "Search Aparat videos.", "Help_fa": "جستجوی ویدئو در آپارات.", "Input": {"<Text>": "Search query"}},
        "{CMD}GAparat <Link>": {"Help": "Show video information.", "Help_fa": "نمایش اطلاعات ویدئو.", "Input": {"<Link>": "Aparat video URL"}},
        "{CMD}DAparat <Link>": {"Help": "Open available download qualities.", "Help_fa": "نمایش کیفیت‌های قابل دانلود.", "Input": {"<Link>": "Aparat video URL"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "invalid": "❌ **Aparat video not found or unavailable.**",
    "empty": "🔎 **No Aparat results found for:** `{}`",
    "searching": "🔎 **Searching Aparat...**",
    "loading": "⏳ **Loading video information...**",
    "downloading": "⬇️ **Downloading** `{}` · **Quality:** `{}`",
    "done": "✅ **Aparat download completed.**",
    "failed": "⚠️ **Could not download this video. Try another quality.**",
    "info": (
        "🎬 **{}**\n"
        "🆔 **Video ID:** `{}`\n"
        "👤 **Uploader:** {}\n"
        "👁 **Views:** {}  ·  ❤️ **Likes:** {}\n"
        "⏱ **Duration:** {}\n"
        "🔗 [Watch on Aparat]({})"
    ),
    "description": "\n\n📝 **Description:** {}",
    "result": (
        "🎬 **{}**\n🆔 `{}` · 👤 {}\n"
        "👁 {} views · ⏱ {}\n"
        "[Watch]({})"
    ),
}


def _request(url):
    response = requests.get(
        url,
        headers={"User-Agent": client.UAGS(), "Accept": "application/json"},
        timeout=(8, 20),
    )
    response.raise_for_status()
    return response.json()


def _info(video_id):
    try:
        data = _request(f"https://www.aparat.com/etc/api/video/videohash/{quote(video_id, safe='')}")
        value = data.get("video")
        return value if isinstance(value, dict) and value.get("uid") else None
    except Exception as exc:
        client.LOGS.debug("Aparat info failed: %s", type(exc).__name__)
        return None


def _search(query):
    try:
        data = _request(f"https://www.aparat.com/etc/api/videoBySearch/text/{quote(query, safe='')}/perpage/20")
        values = data.get("videobysearch") or []
        return [x for x in values if isinstance(x, dict) and x.get("uid")]
    except Exception as exc:
        client.LOGS.debug("Aparat search failed: %s", type(exc).__name__)
        return []


def _video_id(value):
    match = re.search(r"(?:aparat\.com)/(?:v|video)/([A-Za-z0-9_-]+)", value or "", re.I)
    return match.group(1) if match else ""


def _fmt_count(value):
    try:
        return f"{int(value or 0):,}"
    except (ValueError, TypeError):
        return str(value or "0")


def _caption(info):
    uid = info.get("uid", "")
    link = f"https://www.aparat.com/v/{uid}"
    duration = client.functions.convert_time(int(info.get("duration") or 0))
    return client.getstrings(STRINGS)["info"].format(
        info.get("title") or "Untitled", uid,
        info.get("sender_name") or info.get("username") or "Unknown",
        _fmt_count(info.get("visit_cnt")), _fmt_count(info.get("like_cnt")),
        duration, link,
    )


def _qualities(info):
    found = {}
    for item in info.get("file_link_all") or []:
        if not isinstance(item, dict):
            continue
        quality = str(item.get("profile") or "").lower()
        urls = item.get("urls") or []
        if quality and urls and isinstance(urls[0], str) and urls[0].startswith("http"):
            found[quality] = urls[0]
    fallback = info.get("file_link")
    if not found and isinstance(fallback, str) and fallback.startswith("http"):
        found["240p"] = fallback
    return found


async def _download(url, path, event):
    await asyncio.to_thread(client.functions.download_file, url, path, event=event)


async def _open_picker(event, video_id):
    info = await asyncio.to_thread(_info, video_id)
    if not info:
        return await event.edit(client.getstrings(STRINGS)["invalid"])
    video_id = str(info["uid"])
    res = await event.client.inline_query(client.bot.me.username, f"GetAparat:{event.chat_id}:{video_id}")
    if not res:
        return await event.edit(client.getstrings(STRINGS)["invalid"])
    await res[0].click(event.chat_id)
    await event.delete()


@client.Command(command=r"DAparat (.+)")
async def aparatdownloader(event):
    video_id = _video_id(event.pattern_match.group(1).strip())
    if not video_id:
        return await event.edit(client.getstrings(STRINGS)["invalid"])
    await event.edit(client.getstrings(STRINGS)["loading"])
    await _open_picker(event, video_id)


@client.Inline(pattern=r"GetAparat:(-?\d+):([A-Za-z0-9_-]+)")
async def aparat_picker(event):
    chat_id, video_id = event.pattern_match.group(1), event.pattern_match.group(2)
    info = await asyncio.to_thread(_info, video_id)
    if not info:
        return await event.answer([], switch_pm="Video unavailable", switch_pm_param="start")
    token = secrets.token_hex(5)
    thumb = os.path.join(event.client.user.PATH, f"aparat-{token}.jpg")
    try:
        poster = info.get("big_poster") or info.get("small_poster")
        if poster:
            await _download(poster, thumb, event)
        buttons = []
        for quality, url in sorted(_qualities(info).items(), key=lambda x: int(re.sub(r"\D", "", x[0]) or 0), reverse=True):
            label = quality.upper()
            buttons.append(Button.inline(f"⬇️ {label}", data=f"DownAparat:{chat_id}:{video_id}:{quality}"))
        rows = list(client.functions.chunks(buttons, 2)) if buttons else []
        rows.append([Button.inline("↗️ Open Aparat", url=f"https://www.aparat.com/v/{video_id}")])
        if thumb and os.path.exists(thumb):
            result = event.builder.photo(thumb, text=_caption(info), buttons=rows)
        else:
            result = event.builder.article("Aparat video", text=_caption(info), buttons=rows)
        await event.answer([result], cache_time=30)
    finally:
        if os.path.exists(thumb):
            os.remove(thumb)


@client.Callback(data=r"DownAparat:(-?\d+):([A-Za-z0-9_-]+):([A-Za-z0-9]+)")
async def aparat_download(event):
    chat_id = int(event.data_match.group(1).decode())
    video_id = event.data_match.group(2).decode()
    quality = event.data_match.group(3).decode().lower()
    info = await asyncio.to_thread(_info, video_id)
    if not info:
        return await event.answer(client.getstrings(STRINGS)["invalid"], alert=True)
    url = _qualities(info).get(quality)
    if not url:
        return await event.answer(client.getstrings(STRINGS)["failed"], alert=True)
    token = secrets.token_hex(5)
    base = os.path.join(event.client.user.PATH, f"aparat-{token}")
    filename = base + ".mp4"
    thumb = base + ".jpg"
    title = re.sub(r'[\\/:*?"<>|]+', "_", str(info.get("title") or video_id)).strip()[:90]
    caption = _caption(info)
    try:
        await event.edit(client.getstrings(STRINGS)["downloading"].format(video_id, quality))
        await _download(url, filename, event)
        if not os.path.isfile(filename) or os.path.getsize(filename) < 1024:
            raise RuntimeError("empty video")
        poster = info.get("big_poster") or info.get("small_poster")
        if poster:
            try:
                await _download(poster, thumb, event)
            except Exception:
                thumb = None
        attrs = [types.DocumentAttributeVideo(
            duration=int(info.get("duration") or 0), w=1280, h=720, supports_streaming=True
        ), types.DocumentAttributeFilename(file_name=f"{title}-{quality}.mp4")]
        upload = await event.client.user.fast.upload(filename, progress_callback=client.progress(event, upload=True))
        await event.client.user.send_file(
            chat_id, upload, thumb=thumb if thumb and os.path.exists(thumb) else None,
            attributes=attrs, caption=caption,
        )
        await event.edit(client.getstrings(STRINGS)["done"])
    except Exception as exc:
        client.LOGS.warning("Aparat download failed: %s", type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["failed"])
    finally:
        for path in (filename, thumb):
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


@client.Command(command=r"GAparat (.+)")
async def aparatinfo(event):
    video_id = _video_id(event.pattern_match.group(1).strip())
    if not video_id:
        return await event.edit(client.getstrings(STRINGS)["invalid"])
    await event.edit(client.getstrings(STRINGS)["loading"])
    info = await asyncio.to_thread(_info, video_id)
    if not info:
        return await event.edit(client.getstrings(STRINGS)["invalid"])
    caption = _caption(info)
    description = re.sub(r"\s+", " ", str(info.get("description") or "")).strip()
    if description:
        caption += client.getstrings(STRINGS)["description"].format(description[:700])
    poster = info.get("big_poster") or info.get("small_poster")
    if poster:
        try:
            await event.client.send_file(event.chat_id, poster, caption=caption[:1024])
            return await event.delete()
        except Exception:
            pass
    await event.edit(caption, link_preview=False)


@client.Command(command=r"SAparat (.+)")
async def aparatsearch(event):
    query = event.pattern_match.group(1).strip()[:100]
    await event.edit(client.getstrings(STRINGS)["searching"])
    results = await asyncio.to_thread(_search, query)
    if not results:
        return await event.edit(client.getstrings(STRINGS)["empty"].format(query))
    output = []
    for item in results[:10]:
        uid = str(item.get("uid") or "")
        link = f"https://www.aparat.com/v/{uid}"
        output.append(client.getstrings(STRINGS)["result"].format(
            item.get("title") or "Untitled", uid,
            item.get("username") or item.get("sender_name") or "Unknown",
            _fmt_count(item.get("visit_cnt")),
            client.functions.convert_time(int(item.get("duration") or 0)), link,
        ))
    message = f"🔎 **Aparat search:** `{query}`\n\n" + "\n\n━━━━━━━━━━━━━━\n\n".join(output)
    await event.edit(message[:4000], link_preview=False)
