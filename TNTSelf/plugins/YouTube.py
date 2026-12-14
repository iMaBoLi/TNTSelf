from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf import tl as types
import os
import re
import time
import asyncio
import secrets
import shutil

import yt_dlp

__NAME__ = "Youtube"
__INFO__ = {
    "Help": "To Download And Search On Youtube (No Cookie Needed)!",
    "Commands": {
        "{CMD}YtSearch <Text>": {"Help": "To Search On Youtube", "Input": {"<Text>": "Query For Search"}},
        "{CMD}YtDown <Link>": {"Help": "To Download Video Or Audio With Quality Buttons", "Input": {"<Link>": "Link Of Youtube"}},
        "{CMD}YtAudio <Link Or Text>": {"Help": "To Download Best Audio As MP3 Directly", "Input": {"<Link Or Text>": "Link Or Search Query"}},
        "{CMD}YtVideo <Link Or Text>": {"Help": "To Download Best Video (Up To 720p) Directly", "Input": {"<Link Or Text>": "Link Or Search Query"}},
        "{CMD}YtThumb <Link>": {"Help": "To Get Video Thumbnail", "Input": {"<Link>": "Link Of Youtube"}},
        "{CMD}YtInfo <Link>": {"Help": "To Get Video, Playlist Or Live Info", "Input": {"<Link>": "Link Of Youtube"}},
        "{CMD}YtPlaylist <Link> [Count] [A|V]": {"Help": "Download videos (V) or audios (A, default) of a playlist (max 15)"},
        "{CMD}YtChannel <Link|@Name>": {"Help": "Channel info and latest videos with quick download links"},
        "{CMD}YtClip <Link> <Start> <End> [A]": {"Help": "Cut and download only a part of a video, e.g. 1:20 2:05"},
        "{CMD}YtSub <Link> [Lang]": {"Help": "Download subtitles / auto captions as SRT (default en)"},
        "{CMD}YtChapters <Link>": {"Help": "Show video chapters with timestamps"},
        "{CMD}YtComments <Link>": {"Help": "Show the top comments of a video"},
        "{CMD}YtShorts <Link>": {"Help": "Download Shorts / any video in the best quality up to 1080p"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notytlink": "**{STR} The Entered Link** ( `{}` ) **Is Not Youtube Link!**",
    "infoerror": "**{STR} Error In Getting Youtube Info:**\n\n`{}`",
    "notinfo": "**{STR} The Youtube Information For** ( `{}` ) **Is Not Founded!**",
    "notsupport": "**{STR} The Entered Youtube {} Link** ( `{}` ) **Is Not Supported For Download!**",
    "notformat": "**{STR} The Formats For VideoID** ( `{}` ) **Is Not Founded!**",
    "toobig": "**{STR} The File Size** ( `{}` ) **Is Bigger Than Telegram Limit!**",
    "downvideo": "**{STR} Downloading Video From Youtube ...**\n\n**{STR} VideoID:** ( `{}` )",
    "downaudio": "**{STR} Downloading Audio From Youtube ...**\n\n**{STR} VideoID:** ( `{}` )",
    "progress": "\n\n`{}%` - `{}` / `{}`",
    "mergtext": "**{STR} Download Youtube {}** ( `{}` ) **Completed!**\n\n`{STR} Processing ...`",
    "downcompleted": "**{STR} The Download And Send Youtube Content Successfully Completed!**",
    "notdownload": "**{STR} The Download Youtube Content Is Not Completed!**\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Quality:** ( `{}` )\n`{}`",
    "downinfo": "\n\n**{STR} Quality:** ( `{}` )\n\n**{STR} Downloaded In:** ( `{}` )\n**{STR} Uploaded In:** ( `{}` )",
    "description": "**{STR} Video Description:** ( `{}` )",
    "videoinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Views:** ( `{:,} views` )\n**{STR} Likes:** ( `{:,}` )\n**{STR} Comments:** ( `{:,}` )\n**{STR} Publish Date:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "plistinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Type:** ( `PlayList` )\n**{STR} Videos:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "liveinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Watching:** ( `{:,}` )\n**{STR} Is Live:** ( `YES` )\n\n**{STR} Uploader:** ( {} )",
    "plistlinks": "**{STR} The PlayList Video Links:**\n\n",
    "notsearch": "**{STR} The Youtube Results For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Link:** ( {} )\n\n**{STR} Title:** ( `{}` )\n**{STR} Views:** ( `{:,} views` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` )\n\n**[{STR} Get Full Info]({})  -  [{STR} Download]({})**",
    "searchs": "**__{STR} The Youtube Contents Search For Query**__ ( `{}` ) **__Is Sended!**__",
}

YTREGEX = re.compile(
    r"(?:https?://)?(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be)/\S+", re.I
)
MAX_SIZE = 2000 * 1024 * 1024  # Telegram upload limit (non premium ~2GB)
CACHE_TTL = 3600
YTINFOS = {}  # videoid -> (timestamp, info)

# No cookies: rotate through player clients that work anonymously.
BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "geo_bypass": True,
    "retries": 5,
    "fragment_retries": 5,
    "socket_timeout": 30,
}
# Player client sets tried in order (None = yt-dlp defaults). Different clients expose different formats.
CLIENT_SETS = [None, ["tv"], ["web_safari"], ["mweb"], ["ios"], ["android"]]


COOKIE_FILE = None  # optional; set automatically when youtube-cookies.txt exists


def _opts(clients=None):
    o = dict(BASE_OPTS)
    if COOKIE_FILE and os.path.exists(COOKIE_FILE):
        o["cookiefile"] = COOKIE_FILE
    if clients:
        o["extractor_args"] = {"youtube": {"player_client": clients}}
    return o


def _path(event):
    """Per-user working dir. Callback events use event.user, commands use event.client."""
    c = event.client
    base = getattr(c, "PATH", None) or getattr(getattr(c, "user", None), "PATH", None) or "/tmp/"
    global COOKIE_FILE
    ck = base.rstrip("/") + "/youtube-cookies.txt"
    if os.path.exists(ck):
        COOKIE_FILE = ck
    folder = base.rstrip("/") + "/youtube/"
    os.makedirs(folder, exist_ok=True)
    return folder


def _tstr(sec):
    sec = int(sec or 0)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _size(n):
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def _date(d):
    d = str(d or "")
    return f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 else "Unknown"


def _cache_get(vid):
    item = YTINFOS.get(vid)
    if item and time.time() - item[0] < CACHE_TTL:
        return item[1]
    YTINFOS.pop(vid, None)
    return None


def _cache_put(info):
    now = time.time()
    for k in [k for k, v in YTINFOS.items() if now - v[0] > CACHE_TTL]:
        YTINFOS.pop(k, None)
    YTINFOS[info["id"]] = (now, info)


def _extract(url, flat=False, merge=False):
    if not merge:
        opts = _opts()
        if flat:
            opts["extract_flat"] = True
            opts["noplaylist"] = False
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)
    # Single video: merge formats from several player clients so all qualities show up.
    main, seen, last = None, set(), None
    for cs in CLIENT_SETS:
        try:
            with yt_dlp.YoutubeDL(_opts(cs)) as ydl:
                d = ydl.extract_info(url, download=False)
        except Exception as e:
            last = e
            continue
        if main is None:
            main = d
            seen = {f.get("format_id") for f in d.get("formats", [])}
            continue
        for f in d.get("formats", []):
            if f.get("format_id") not in seen:
                seen.add(f.get("format_id"))
                main["formats"].append(f)
        if len({f.get("height") for f in main["formats"] if f.get("height")}) >= 5:
            break
    if main is None:
        raise last or RuntimeError("No info")
    return main


async def get_info(url):
    """Return (info, error). Info is normalized with type Solo / PlayList / Live."""
    try:
        is_list = "list=" in url and "watch?v=" not in url
        data = await asyncio.to_thread(_extract, url, is_list, not is_list)
    except Exception as e:
        return None, re.sub(r"\x1b\[[0-9;]*m", "", str(e))
    if not data:
        return None, None
    if data.get("_type") == "playlist":
        data["type"] = "PlayList"
    elif data.get("is_live"):
        data["type"] = "Live"
    else:
        data["type"] = "Solo"
    if data["type"] == "Solo":
        _cache_put(data)
    return data, None


def video_formats(info):
    """height label -> best format dict (mp4 friendly, with size estimate)."""
    res = {}
    audio = [f for f in info.get("formats", []) if f.get("vcodec") == "none" and f.get("acodec") != "none"]
    abest = max((f.get("filesize") or f.get("filesize_approx") or 0 for f in audio), default=0)
    for f in info.get("formats", []):
        h = f.get("height")
        if not h or f.get("vcodec") in (None, "none"):
            continue
        size = (f.get("filesize") or f.get("filesize_approx") or 0)
        if f.get("acodec") in (None, "none"):
            size += abest
        key = f"{h}p"
        cur = res.get(key)
        if not cur or (f.get("tbr") or 0) > (cur.get("tbr") or 0):
            res[key] = {"height": h, "width": f.get("width") or 0, "filesize": size, "tbr": f.get("tbr")}
    return dict(sorted(res.items(), key=lambda x: x[1]["height"]))


def audio_qualities(info):
    out = {}
    for f in info.get("formats", []):
        if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none"):
            abr = int(f.get("abr") or 0)
            if abr:
                key = f"{abr}kbps"
                size = f.get("filesize") or f.get("filesize_approx") or 0
                if key not in out or size > out[key]["filesize"]:
                    out[key] = {"abr": abr, "filesize": size}
    return dict(sorted(out.items(), key=lambda x: x[1]["abr"]))


def build_caption(info):
    title = f'[{info.get("title")}]({info.get("webpage_url") or info.get("original_url")})'
    uploader = f'[{info.get("uploader") or "Unknown"}]({info.get("channel_url") or info.get("uploader_url") or "https://youtube.com"})'
    s = client.getstrings(STRINGS)
    return s["videoinfo"].format(
        title, info["id"], info.get("view_count") or 0, info.get("like_count") or 0,
        info.get("comment_count") or 0, _date(info.get("upload_date")), _tstr(info.get("duration")), uploader,
    )


async def fetch_thumb(videoid, folder, info=None):
    token = secrets.token_hex(5)
    path = f"{folder}YTTHUMB-{token}-{videoid}.jpg"
    urls = []
    if info and info.get("thumbnail"):
        urls.append(info["thumbnail"])
    urls += [f"https://img.youtube.com/vi/{videoid}/maxresdefault.jpg", f"https://img.youtube.com/vi/{videoid}/hqdefault.jpg"]
    for u in urls:
        try:
            await client.functions.download_file(u, path)
            if os.path.exists(path) and os.path.getsize(path) > 1500:
                return path
        except Exception:
            continue
    return None


def _download(url, fmt, outtmpl, audio, hook):
    last = None
    for cs in CLIENT_SETS:
        opts = _opts(cs)
        opts.update({"format": fmt, "outtmpl": outtmpl, "progress_hooks": [hook], "concurrent_fragment_downloads": 4})
        if audio:
            opts["postprocessors"] = [{"type": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
        else:
            opts["merge_output_format"] = "mp4"
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            return
        except Exception as e:
            last = e
    raise last


async def download(videoid, fmt, base, audio, event):
    """Download to <base>.<ext>; edits event with progress. Returns (path, error)."""
    loop = asyncio.get_running_loop()
    state = {"t": 0}
    head = client.getstrings(STRINGS)["downaudio" if audio else "downvideo"].format(videoid)

    def hook(d):
        if d["status"] == "downloading" and time.time() - state["t"] > 4:
            state["t"] = time.time()
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            pct = round(done * 100 / total, 1) if total else 0
            text = head + client.getstrings(STRINGS)["progress"].format(pct, _size(done), _size(total))
            asyncio.run_coroutine_threadsafe(_safe_edit(event, text), loop)

    try:
        await asyncio.to_thread(_download, f"https://www.youtube.com/watch?v={videoid}", fmt, base + ".%(ext)s", audio, hook)
    except Exception as e:
        return None, re.sub(r"\x1b\[[0-9;]*m", "", str(e))[-500:]
    path = base + (".mp3" if audio else ".mp4")
    if os.path.exists(path):
        return path, None
    folder, prefix = os.path.split(base)
    for n in os.listdir(folder):
        if n.startswith(prefix):
            return os.path.join(folder, n), None
    return None, "Output file not found"


async def _safe_edit(event, text):
    try:
        await event.edit(text)
    except Exception:
        pass


def _cleanup(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


async def deliver(event, sender, chatid, info, downtype, quality, fmt, formatinfo):
    """Download + upload. `event` is edited with status, `sender` is the user client."""
    videoid = info["id"]
    audio = downtype == "A"
    folder = _path(event)
    token = secrets.token_hex(5)
    base = folder + f"{token}-{videoid}-{quality}"
    t0 = time.time()
    thumb_task = asyncio.create_task(fetch_thumb(videoid, folder, info))
    await _safe_edit(event, client.getstrings(STRINGS)["downaudio" if audio else "downvideo"].format(videoid))
    path, err = await download(videoid, fmt, base, audio, event)
    thumb = await thumb_task
    if not path:
        _cleanup(thumb)
        return await event.edit(client.getstrings(STRINGS)["notdownload"].format(videoid, quality, err))
    if os.path.getsize(path) > MAX_SIZE:
        _cleanup(path, thumb)
        return await event.edit(client.getstrings(STRINGS)["toobig"].format(_size(os.path.getsize(path))))
    t1 = time.time()
    await _safe_edit(event, client.getstrings(STRINGS)["mergtext"].format("Audio" if audio else "Video", info["title"]))
    filename = f'{info["title"]}.{"mp3" if audio else "mp4"}'
    if audio:
        attrs = [types.DocumentAttributeAudio(duration=int(info.get("duration") or 0), voice=False, title=info["title"], performer=info.get("uploader") or ""),
                 types.DocumentAttributeFilename(file_name=filename)]
    else:
        attrs = [types.DocumentAttributeVideo(duration=int(info.get("duration") or 0), w=formatinfo.get("width", 0), h=formatinfo.get("height", 0), supports_streaming=True),
                 types.DocumentAttributeFilename(file_name=filename)]
    try:
        callback = client.progress(event, upload=True, filename=filename)
        t2 = time.time()
        caption = build_caption(info) + client.getstrings(STRINGS)["downinfo"].format(
            quality, client.functions.convert_time(t1 - t0), client.functions.convert_time(t2 - t1))
        await sender.send_file(chatid, path, thumb=thumb, attributes=attrs, caption=caption, force_document=False,
                               progress_callback=callback)
        await event.edit(client.getstrings(STRINGS)["downcompleted"])
    except Exception as e:
        await _safe_edit(event, client.getstrings(STRINGS)["infoerror"].format(str(e)[-500:]))
    finally:
        _cleanup(path, thumb)


async def resolve(link):
    """Link or free text -> info. Text is searched on Youtube."""
    if YTREGEX.search(link):
        return await get_info(link)
    return await _from_search(link)


async def _from_search(query):
    try:
        data = await asyncio.to_thread(_extract, f"ytsearch1:{query}")
    except Exception as e:
        return None, str(e)
    entries = (data or {}).get("entries") or []
    if not entries:
        return None, None
    e = entries[0]
    e["type"] = "Solo"
    _cache_put(e)
    return e, None


# ------------------------------------------------------------------ commands

@client.Command(command="YtDown (.*)", limitCmd=300)
async def ytdown(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    info, err = await get_info(link)
    if err:
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err[-3500:]))
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notinfo"].format(link))
    if info["type"] != "Solo":
        return await event.edit(client.getstrings(STRINGS)["notsupport"].format(info["type"], link))
    res = await event.client.inline_query(client.bot.me.username, f"YouTubeDownload:{info['id']}:{event.chat_id}")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern=r"YouTubeDownload\:([^:]+)\:(.*)")
async def youtubedowninline(event):
    videoid = event.pattern_match.group(1)
    chatid = event.pattern_match.group(2)
    info = _cache_get(videoid)
    if not info:
        info, _ = await get_info(f"https://www.youtube.com/watch?v={videoid}")
    if not info:
        text = client.getstrings(STRINGS)["notinfo"].format(videoid)
        return await event.answer([event.builder.article(title="• Not Youtube Info! •", text=text)])

    buttons = []
    vf = video_formats(info)
    vbtn = [Button.inline(f"• {q} ( {_size(v['filesize']) if v['filesize'] else '?'} ) •", f"YTD:V:{videoid}:{chatid}:{q}") for q, v in vf.items() if v["height"] >= 144]
    for i in range(0, len(vbtn), 2):
        buttons.append(vbtn[i:i + 2])
    abtn = [Button.inline(f"• {q} ( {_size(a['filesize']) if a['filesize'] else '?'} ) •", f"YTD:A:{videoid}:{chatid}:{q}") for q, a in audio_qualities(info).items()]
    if abtn:
        buttons.append([Button.inline("┈━━══━━┈", "Empty")])
        for i in range(0, len(abtn), 2):
            buttons.append(abtn[i:i + 2])
    if not buttons:
        text = client.getstrings(STRINGS)["notformat"].format(videoid)
        return await event.answer([event.builder.article(title="• Not Format For Download! •", text=text)])
    answer = event.builder.article(title="• Download Youtube Formats! •", text=build_caption(info), buttons=buttons)
    await event.answer([answer])


@client.Callback(data=r"YTD\:([^:]+)\:([^:]+)\:([^:]+)\:(.*)")
async def ytdownbuttons(event):
    downtype = event.data_match.group(1).decode()
    videoid = event.data_match.group(2).decode()
    chatid = int(event.data_match.group(3).decode())
    quality = event.data_match.group(4).decode()
    await event.edit(client.STRINGS["wait"])
    _path(event)

    info = _cache_get(videoid)
    if not info:
        info, err = await get_info(f"https://www.youtube.com/watch?v={videoid}")
        if not info:
            return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err or "Not found"))

    if downtype == "V":
        formatinfo = video_formats(info).get(quality)
        if not formatinfo:
            return await event.edit(client.getstrings(STRINGS)["notformat"].format(videoid))
        h = formatinfo["height"]
        fmt = f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"
    else:
        formatinfo = audio_qualities(info).get(quality)
        if not formatinfo:
            return await event.edit(client.getstrings(STRINGS)["notformat"].format(videoid))
        fmt = "bestaudio/best"
    await deliver(event, event.user, chatid, info, downtype, quality, fmt, formatinfo)


async def _quick(event, downtype):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    text = event.pattern_match.group(1).strip()
    info, err = await resolve(text)
    if err:
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err[-3500:]))
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notinfo"].format(text))
    if info["type"] != "Solo":
        return await event.edit(client.getstrings(STRINGS)["notsupport"].format(info["type"], text))
    if downtype == "A":
        await deliver(event, event.client, event.chat_id, info, "A", "Best", "bestaudio/best", {})
    else:
        fmt = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
        await deliver(event, event.client, event.chat_id, info, "V", "720p", fmt, {"width": 1280, "height": 720})
    try:
        await event.delete()
    except Exception:
        pass


@client.Command(command="YtAudio (.*)", limitCmd=300)
async def ytaudio(event):
    await _quick(event, "A")


@client.Command(command="YtVideo (.*)", limitCmd=300)
async def ytvideo(event):
    await _quick(event, "V")


@client.Command(command="YtThumb (.*)", limitCmd=60)
async def ytthumb(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    info, err = await get_info(link)
    if err or not info or info["type"] == "PlayList":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err or "Not found"))
    thumb = await fetch_thumb(info["id"], _path(event), info)
    if not thumb:
        return await event.edit(client.getstrings(STRINGS)["notinfo"].format(link))
    await event.client.send_file(event.chat_id, thumb, caption=f'**{info["title"]}**')
    _cleanup(thumb)
    await event.delete()


@client.Command(command="YtInfo (.*)", limitCmd=180)
async def ytinfo(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    info, err = await get_info(link)
    if err:
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err[-3500:]))
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notinfo"].format(link))
    s = client.getstrings(STRINGS)
    title = f'[{info.get("title")}]({info.get("webpage_url") or link})'
    uploader = f'[{info.get("uploader") or "Unknown"}]({info.get("channel_url") or info.get("uploader_url") or "https://youtube.com"})'
    if info["type"] == "Solo":
        caption = build_caption(info)
    elif info["type"] == "PlayList":
        caption = s["plistinfo"].format(title, info["id"], len(info.get("entries") or []), uploader)
    else:
        caption = s["liveinfo"].format(title, info["id"], info.get("concurrent_view_count") or 0, uploader)
    thumb = await fetch_thumb(info["id"], _path(event), info) if info["type"] != "PlayList" else None
    send = await (event.client.send_file(event.chat_id, thumb, caption=caption) if thumb else event.client.send_message(event.chat_id, caption))
    if info.get("description"):
        await send.reply(s["description"].format(str(info["description"])[:3000]))
    if info["type"] == "PlayList":
        links = s["plistlinks"]
        for row, v in enumerate((info.get("entries") or [])[:50]):
            links += f"**{row + 1} -** ( `{v.get('url')}` - `{v.get('title')}` )\n\n"
        await send.reply(links[:4000])
    _cleanup(thumb)
    await event.delete()


@client.Command(command="YtSearch (.*)", limitCmd=120)
async def youtubesearch(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    query = event.pattern_match.group(1).strip()
    try:
        data = await asyncio.to_thread(_extract, f"ytsearch10:{query}", True)
    except Exception as e:
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(str(e)[-3500:]))
    results = [r for r in ((data or {}).get("entries") or []) if r and r.get("id")]
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))

    thumbs = await asyncio.gather(*[fetch_thumb(r["id"], _path(event), None) for r in results])
    pairs = [(r, t) for r, t in zip(results, thumbs) if t]
    try:
        if not pairs:
            return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
        messages = await event.client.send_file(event.chat_id, [t for _, t in pairs])
        if not isinstance(messages, list):
            messages = [messages]
        for msg, (r, _) in zip(messages, pairs):
            link = f"https://www.youtube.com/watch?v={r['id']}"
            infoshare = f"http://t.me/share/text?text={client.CMD}YtInfo+{link}"
            downshare = f"http://t.me/share/text?text={client.CMD}YtDown+{link}"
            caption = client.getstrings(STRINGS)["searchinfo"].format(
                link, r.get("title"), r.get("view_count") or 0, _tstr(r.get("duration")),
                r.get("uploader") or r.get("channel") or "Unknown", infoshare, downshare)
            await msg.edit(caption)
        await messages[0].reply(client.getstrings(STRINGS)["searchs"].format(query))
        await event.delete()
    finally:
        _cleanup(*[t for t in thumbs if t])



# ------------------------------------------------------------------ extra features (no login, no cookies)
def _ts_to_sec(text):
    parts = [int(x) for x in text.strip().split(":")]
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return sec


def _watch(vid):
    return f"https://www.youtube.com/watch?v={vid}"


async def _guard(event, coro):
    try:
        await coro
    except Exception as e:
        msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e))[-500:]
        await _safe_edit(event, "**❌ Youtube Error:**\n`" + msg + "`")


def _spawn(event, coro):
    event.client.loop.create_task(_guard(event, coro))


async def _entries(url, end):
    def run():
        opts = _opts()
        opts.update({"extract_flat": True, "noplaylist": False, "playlistend": end})
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)
    return await asyncio.to_thread(run)


async def _do_playlist(event, link, count, audio):
    data = await _entries(link, count)
    entries = [e for e in ((data or {}).get("entries") or []) if e and e.get("id")][:count]
    if not entries:
        return await event.edit("**• The Playlist Is Empty Or Private!**")
    for n, e in enumerate(entries, 1):
        await _safe_edit(event, f"**• PlayList** ( `{data.get('title')}` ) - `{n}/{len(entries)}`")
        info, err = await get_info(_watch(e["id"]))
        if not info or info["type"] != "Solo":
            await event.client.send_message(event.chat_id, f"**• Skipped:** `{e.get('title')}`")
            continue
        sub = await event.client.send_message(event.chat_id, client.STRINGS["wait"])
        if audio:
            await deliver(sub, event.client, event.chat_id, info, "A", "Best", "bestaudio/best", {})
        else:
            await deliver(sub, event.client, event.chat_id, info, "V", "720p", "bestvideo[height<=720]+bestaudio/best[height<=720]/best", {"width": 1280, "height": 720})
        try:
            await sub.delete()
        except Exception:
            pass
    await event.delete()


@client.Command(command=r"YtPlaylist (\S+)(?: (\d+))?(?: ([AaVv]))?", limitCmd=300)
async def ytplaylist(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1)
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    count = max(1, min(int(event.pattern_match.group(2) or 5), 15))
    audio = (event.pattern_match.group(3) or "A").upper() == "A"
    _spawn(event, _do_playlist(event, link, count, audio))


async def _do_channel(event, target):
    url = target if YTREGEX.search(target) else f"https://www.youtube.com/{target if target.startswith('@') else '@' + target}"
    if "/videos" not in url and "list=" not in url:
        url = url.rstrip("/") + "/videos"
    data = await _entries(url, 10)
    entries = [e for e in ((data or {}).get("entries") or []) if e and e.get("id")]
    if not entries:
        return await event.edit("**• The Channel Is Not Founded!**")
    out = f"**📺 {data.get('uploader') or data.get('title')}**\n"
    if data.get("channel_follower_count"):
        out += f"**👥 Subscribers:** `{data['channel_follower_count']:,}`\n"
    out += f"**🔗** {data.get('channel_url') or data.get('webpage_url')}\n\n**🎬 Latest Videos:**\n\n"
    for n, e in enumerate(entries[:10], 1):
        link = _watch(e["id"])
        out += (f"**{n}.** [{e.get('title')}]({link}) · `{_tstr(e.get('duration'))}` · `{(e.get('view_count') or 0):,}` views\n"
                f"   [⬇️ Video](http://t.me/share/text?text={client.CMD}YtVideo+{link}) · [🎵 Audio](http://t.me/share/text?text={client.CMD}YtAudio+{link})\n")
    await event.edit(out[:4000], link_preview=False)


@client.Command(command=r"YtChannel (.*)", limitCmd=120)
async def ytchannel(event):
    await event.edit(client.STRINGS["wait"])
    _spawn(event, _do_channel(event, event.pattern_match.group(1).strip()))


async def _do_clip(event, link, start, end, audio):
    info, err = await get_info(link)
    if not info or info["type"] != "Solo":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err or "Not found"))
    s, e = _ts_to_sec(start), _ts_to_sec(end)
    if e <= s or e - s > 600:
        return await event.edit("**• The Clip Must Be Between 1 Second And 10 Minutes!**")
    folder = _path(event)
    base = f"{folder}CLIP-{secrets.token_hex(5)}"
    await event.edit(f"**• Cutting Clip** `{_tstr(s)} - {_tstr(e)}` **...**")

    def run():
        last = None
        for cs in CLIENT_SETS:
            opts = _opts(cs)
            opts.update({"format": "bestaudio/best" if audio else "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
                         "outtmpl": base + ".%(ext)s", "download_ranges": yt_dlp.utils.download_range_func(None, [(s, e)]),
                         "force_keyframes_at_cuts": True})
            if audio:
                opts["postprocessors"] = [{"type": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
            else:
                opts["merge_output_format"] = "mp4"
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([link])
                return
            except Exception as ex:
                last = ex
        raise last

    path = None
    try:
        await asyncio.to_thread(run)
        for n in os.listdir(folder):
            if n.startswith(os.path.basename(base)):
                path = folder + n
        if not path:
            return await event.edit("**• The Clip Is Not Created!**")
        title = f"{info['title']} [{_tstr(s)}-{_tstr(e)}]"
        if audio:
            attrs = [types.DocumentAttributeAudio(duration=e - s, voice=False, title=title, performer=info.get("uploader") or "")]
        else:
            attrs = [types.DocumentAttributeVideo(duration=e - s, w=0, h=0, supports_streaming=True)]
        await event.client.send_file(event.chat_id, path, attributes=attrs, caption=f"**✂️ {title}**\n{_watch(info['id'])}&t={s}s")
        await event.delete()
    finally:
        _cleanup(path)


@client.Command(command=r"YtClip (\S+) ([\d:]+) ([\d:]+)(?: ([Aa]))?", limitCmd=300)
async def ytclip(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1)
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    _spawn(event, _do_clip(event, link, event.pattern_match.group(2), event.pattern_match.group(3), bool(event.pattern_match.group(4))))


async def _do_sub(event, link, lang):
    def run(url):
        opts = _opts()
        opts.update({"skip_download": True, "writesubtitles": True, "writeautomaticsub": True, "subtitleslangs": [lang],
                     "subtitlesformat": "srt/vtt/best", "outtmpl": base + ".%(ext)s"})
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=True)

    folder = _path(event)
    base = f"{folder}SUB-{secrets.token_hex(5)}"
    info = await asyncio.to_thread(run, link)
    files = [folder + n for n in os.listdir(folder) if n.startswith(os.path.basename(base))]
    if not files:
        langs = sorted(set(list((info.get("subtitles") or {}).keys()) + list((info.get("automatic_captions") or {}).keys())))
        return await event.edit(f"**• No Subtitle For** `{lang}`\n**• Available:** `{', '.join(langs[:40]) or 'None'}`")
    try:
        await event.client.send_file(event.chat_id, files[0], caption=f"**📝 {info.get('title')}**\n**Lang:** `{lang}`", force_document=True)
        await event.delete()
    finally:
        _cleanup(*files)


@client.Command(command=r"YtSub (\S+)(?: ([A-Za-z\-]+))?", limitCmd=120)
async def ytsub(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1)
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    _spawn(event, _do_sub(event, link, event.pattern_match.group(2) or "en"))


@client.Command(command=r"YtChapters (.*)", limitCmd=120)
async def ytchapters(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    info, err = await get_info(link)
    if not info or info["type"] != "Solo":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err or "Not found"))
    chapters = info.get("chapters") or []
    if not chapters:
        return await event.edit("**• This Video Has No Chapters!**")
    out = f"**📑 {info['title']}**\n\n"
    for c in chapters:
        out += f"`{_tstr(c['start_time'])}` - [{c.get('title')}]({_watch(info['id'])}&t={int(c['start_time'])}s)\n"
    await event.edit(out[:4000], link_preview=False)


async def _do_comments(event, link):
    def run():
        opts = _opts()
        opts.update({"skip_download": True, "getcomments": True,
                     "extractor_args": {"youtube": {"max_comments": ["8", "0", "0", "0"], "comment_sort": ["top"]}}})
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(link, download=False)

    info = await asyncio.to_thread(run)
    comments = (info or {}).get("comments") or []
    if not comments:
        return await event.edit("**• No Comments Found Or Comments Are Disabled!**")
    out = f"**💬 {info.get('title')}**\n\n"
    for c in comments[:8]:
        out += f"**{c.get('author')}** · ❤️ `{c.get('like_count') or 0}`\n{str(c.get('text'))[:300]}\n\n"
    await event.edit(out[:4000], link_preview=False)


@client.Command(command=r"YtComments (.*)", limitCmd=120)
async def ytcomments(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    _spawn(event, _do_comments(event, link))


@client.Command(command=r"YtShorts (.*)", limitCmd=300)
async def ytshorts(event):
    await event.edit(client.STRINGS["wait"])
    _path(event)
    link = event.pattern_match.group(1).strip()
    if not YTREGEX.search(link):
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))

    async def run():
        info, err = await get_info(link)
        if not info or info["type"] != "Solo":
            return await event.edit(client.getstrings(STRINGS)["infoerror"].format(err or "Not found"))
        await deliver(event, event.client, event.chat_id, info, "V", "1080p", "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
                      {"width": info.get("width") or 0, "height": info.get("height") or 0})
        try:
            await event.delete()
        except Exception:
            pass

    _spawn(event, run())
