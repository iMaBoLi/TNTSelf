import asyncio, os, re, secrets, shutil, time, traceback
from urllib.parse import quote

import aiohttp
import yt_dlp
from shazamio import Shazam

from TNTSelf import client
from TNTSelf import tl as types

__NAME__ = "Shazam"
__INFO__ = {
    "Help": "Recognize Music From Audio / Video / Voice / Links With NO Login Or Key, Then Get Lyrics, Similar Tracks, Download And Charts.",
    "Commands": {
        "{CMD}SShazam": {"Help": "Recognize The Replied Music / Video / Voice.", "Reply": ["Music", "Video", "Voice"]},
        "{CMD}ShazamLink <Link>": {"Help": "Recognize A Song From Any Media Link (YouTube, Instagram, SoundCloud, ...)."},
        "{CMD}ShazamLyrics [Artist - Title]": {"Help": "Lyrics Of The Replied Audio, Or Of The Entered Song."},
        "{CMD}ShazamSimilar": {"Help": "Recognize The Replied Audio And List Similar Tracks.", "Reply": ["Music", "Video", "Voice"]},
        "{CMD}ShazamDown [Artist - Title]": {"Help": "Recognize The Replied Audio (Or Take Text) And Send The Full MP3 Song.", "Reply": ["Music", "Video", "Voice"]},
        "{CMD}ShazamSearch <Text>": {"Help": "Search Songs By Name / Artist."},
        "{CMD}ShazamTop [CountryCode] [Count]": {"Help": "Shazam Top Chart Of A Country (e.g. US, IR, TR) Or The World."},
        "{CMD}ShazamGenre <Genre> [Count]": {"Help": "World Top Chart Of A Genre (Pop, Rock, Dance, Hip-hop-rap, ...)."},
        "{CMD}ShazamHistory": {"Help": "Your Last Recognized Songs."},
    },
}
client.HELP.update({__NAME__: __INFO__})

MAX_SIZE = 2000 * 1024 * 1024
HISTORY_KEY = "SHAZAM_HISTORY"
HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
LINK_RE = re.compile(r"https?://\S+", re.I)


# ------------------------------------------------------------------ helpers
def _folder(event):
    base = getattr(event.client, "PATH", None) or "/tmp/"
    folder = os.path.join(base, "shazam") + os.sep
    os.makedirs(folder, exist_ok=True)
    return folder


def _rm(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _g(obj, key, default=None):
    """Read from dict or attribute object (shazamio versions differ)."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _clean(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", str(text))


def _flag(cc):
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc.upper()) if len(cc) == 2 and cc.isalpha() else "🌍"


async def _getjson(url, params=None):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25), headers=HEAD) as s:
        async with s.get(url, params=params) as r:
            if r.status != 200:
                return None
            return await r.json(content_type=None)


async def _trim(src):
    """Cut the first 30 seconds as a small mp3 (faster + more reliable recognition)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return src, False
    dst = src + ".shz.mp3"
    proc = await asyncio.create_subprocess_exec(ffmpeg, "-y", "-i", src, "-vn", "-t", "30", "-ac", "1", "-ar", "44100", "-b:a", "128k", dst,
                                                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    await proc.wait()
    return (dst, True) if os.path.exists(dst) and os.path.getsize(dst) > 1000 else (src, False)


async def identify(path):
    """Recognize a file; returns the Shazam `track` dict or None."""
    use, trimmed = await _trim(path)
    try:
        out = await Shazam().recognize(use)
    finally:
        if trimmed:
            _rm(use)
    track = out.get("track") if isinstance(out, dict) else None
    return track or None


def _meta(track):
    meta = {}
    for sec in track.get("sections") or []:
        if sec.get("type") == "SONG":
            for item in sec.get("metadata") or []:
                meta[item.get("title")] = item.get("text")
    return meta


def _lyrics(track):
    for sec in track.get("sections") or []:
        if sec.get("type") == "LYRICS" and sec.get("text"):
            return "\n".join(sec["text"])
    return None


def _links(track):
    links = {}
    share = (track.get("share") or {}).get("href") or track.get("url")
    if share:
        links["Shazam"] = share
    for action in (track.get("hub") or {}).get("actions") or []:
        uri = action.get("uri") or ""
        if uri.startswith("https://music.apple.com"):
            links.setdefault("Apple Music", uri)
    for sec in track.get("sections") or []:
        yt = sec.get("youtubeurl") if sec.get("type") == "VIDEO" else None
        if isinstance(yt, str) and yt.startswith("http"):
            links["YouTube"] = yt
    return links


def _query(track):
    return f"{track.get('subtitle', '')} {track.get('title', '')}".strip()


def _share(cmd, query):
    return f"http://t.me/share/text?text={client.CMD}{cmd}+{query.replace(' ', '+')}"


def _card(track):
    meta = _meta(track)
    genre = (track.get("genres") or {}).get("primary")
    text = f"**🎵 {track.get('title', '-')}**\n**👤 {track.get('subtitle', '-')}**\n"
    if meta.get("Album"):
        text += f"\n**💿 Album:** `{meta['Album']}`"
    if meta.get("Label"):
        text += f"\n**🏷 Label:** `{meta['Label']}`"
    if meta.get("Released"):
        text += f"\n**📅 Released:** `{meta['Released']}`"
    if genre:
        text += f"\n**🎼 Genre:** `{genre}`"
    links = _links(track)
    if links:
        text += "\n\n" + " · ".join(f"[{k}]({v})" for k, v in links.items())
    q = _query(track)
    text += f"\n\n[📝 Lyrics]({_share('ShazamLyrics', q)}) · [⬇️ Download]({_share('ShazamDown', q)})"
    return text


def _remember(event, track):
    try:
        hist = event.client.DB.get_key(HISTORY_KEY) or []
        hist = [h for h in hist if h.get("key") != track.get("key")]
        hist.insert(0, {"key": track.get("key"), "title": track.get("title"), "artist": track.get("subtitle"), "time": int(time.time())})
        event.client.DB.set_key(HISTORY_KEY, hist[:30])
    except Exception:
        pass


async def _media_from_reply(event):
    reply = event.reply_message
    if not reply or not reply.file:
        raise ValueError("**⚠️ Reply To A Music / Video / Voice Message.**")
    if reply.file.size and reply.file.size > min(client.MAX_SIZE, 200 * 1024 * 1024):
        raise ValueError("**⚠️ The File Is Too Large For Recognition (Max 200MB).**")
    callback = event.progress(download=True)
    return await reply.download_media(_folder(event), progress_callback=callback)


async def _track_from_reply(event):
    path = await _media_from_reply(event)
    try:
        return await identify(path)
    finally:
        _rm(path)


async def _download_link(event, url):
    folder = _folder(event)
    base = f"SHL-{secrets.token_hex(5)}"

    def run():
        opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "format": "bestaudio/best", "outtmpl": folder + base + ".%(ext)s",
                "socket_timeout": 30, "retries": 3, "max_filesize": 300 * 1024 * 1024}
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

    await asyncio.to_thread(run)
    for n in os.listdir(folder):
        if n.startswith(base):
            return folder + n
    raise ValueError("**⚠️ Could Not Download Audio From The Link.**")


async def _send_card(event, track, reply_to=None):
    caption = _card(track)
    images = track.get("images") or {}
    cover = images.get("coverarthq") or images.get("coverart")
    kwargs = {"reply_to": reply_to} if reply_to else {}
    if cover:
        try:
            return await event.client.send_file(event.chat_id, cover, caption=caption, **kwargs)
        except Exception:
            pass
    return await event.client.send_message(event.chat_id, caption, **kwargs)


async def guard(event, coro):
    try:
        await coro
    except ValueError as e:
        await event.edit(str(e))
    except Exception as e:
        client.LOGS.exception("Shazam failed")
        frames = traceback.extract_tb(e.__traceback__)
        where = f"{os.path.basename(frames[-1].filename)}:{frames[-1].lineno} in {frames[-1].name}" if frames else "unknown"
        await event.edit(f"**❌ Shazam Error:**\n`{type(e).__name__}: {_clean(e)[-300:]}`\n\n**Where:** `{where}`")


def _start(event, coro):
    asyncio.create_task(guard(event, coro))


# ------------------------------------------------------------------ recognize
async def do_shazam(event):
    track = await _track_from_reply(event)
    if not track:
        return await event.edit("**⚠️ The Song Was Not Recognized.** Try A Clearer / Longer Part (10+ Seconds).")
    _remember(event, track)
    await _send_card(event, track, event.reply_message.id)
    await event.delete()


@client.Command(command="SShazam", limitCmd=120)
async def searchshazam(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_shazam(event))


async def do_link(event, url):
    path = await _download_link(event, url)
    try:
        track = await identify(path)
    finally:
        _rm(path)
    if not track:
        return await event.edit("**⚠️ The Song Was Not Recognized From This Link.**")
    _remember(event, track)
    await _send_card(event, track)
    await event.delete()


@client.Command(command=r"ShazamLink (.*)", limitCmd=120)
async def shazamlink(event):
    await event.edit(client.STRINGS["wait"])
    m = LINK_RE.search(event.pattern_match.group(1))
    if not m:
        return await event.edit("**⚠️ Invalid Link.**")
    _start(event, do_link(event, m.group(0)))


# ------------------------------------------------------------------ lyrics
async def _itunes(query, limit=8):
    js = await _getjson("https://itunes.apple.com/search", {"term": query, "media": "music", "entity": "song", "limit": limit})
    return (js or {}).get("results") or []


async def lyrics_for(query=None, track=None):
    if track:
        text = _lyrics(track)
        if text:
            return track.get("title"), track.get("subtitle"), text
        artist, title = track.get("subtitle"), track.get("title")
    elif "-" in query:
        artist, title = [x.strip() for x in query.split("-", 1)]
    else:
        found = await _itunes(query, 1)
        if not found:
            return None, None, None
        artist, title = found[0]["artistName"], found[0]["trackName"]
    js = await _getjson(f"https://api.lyrics.ovh/v1/{quote(artist, safe='')}/{quote(title, safe='')}")
    return title, artist, (js or {}).get("lyrics")


async def do_lyrics(event, query):
    if query:
        title, artist, text = await lyrics_for(query=query)
    else:
        track = await _track_from_reply(event)
        if not track:
            return await event.edit("**⚠️ The Song Was Not Recognized.**")
        _remember(event, track)
        title, artist, text = await lyrics_for(track=track)
    if not text:
        return await event.edit("**⚠️ Lyrics Not Found.**")
    head = f"**📝 {title}** — {artist}\n\n"
    text = text.strip()
    size = 3900 - len(head)
    await event.edit(head + text[:size] + ("…" if len(text) > size else ""))
    for i in range(size, len(text), 3900):
        await event.client.send_message(event.chat_id, text[i:i + 3900])


@client.Command(command=r"ShazamLyrics(?: (.*))?", limitCmd=120)
async def shazamlyrics(event):
    await event.edit(client.STRINGS["wait"])
    query = (event.pattern_match.group(1) or "").strip()
    if not query and not event.reply_message:
        return await event.edit("**⚠️ Reply To A Song Or Enter** `Artist - Title`")
    _start(event, do_lyrics(event, query))


# ------------------------------------------------------------------ similar
async def do_similar(event):
    track = await _track_from_reply(event)
    if not track:
        return await event.edit("**⚠️ The Song Was Not Recognized.**")
    _remember(event, track)
    url = track.get("relatedtracksurl") or (
        f"https://cdn.shazam.com/shazam/v3/en/US/web/-/tracks/track-similarities-id-{track['key']}?startFrom=0&pageSize=20" if track.get("key") else None)
    js = None
    try:
        js = await _getjson(url) if url else None
    except Exception:
        pass
    tracks = (js or {}).get("tracks") or []
    if not tracks:  # fallback: more songs from the same artist
        more = [r for r in await _itunes(track.get("subtitle") or "", 15) if r.get("trackName") and r["trackName"] != track.get("title")]
        tracks = [{"title": r["trackName"], "subtitle": r.get("artistName")} for r in more]
    if not tracks:
        return await event.edit(f"**🎵 {track.get('title')}** — {track.get('subtitle')}\n\n**⚠️ No Similar Tracks Found.**")
    out = f"**🎼 Similar To** `{track.get('title')}` **—** `{track.get('subtitle')}`\n\n"
    for n, t in enumerate(tracks[:12], 1):
        q = f"{t.get('subtitle', '')} {t.get('title', '')}".strip()
        out += f"**{n}.** {t.get('title')} — `{t.get('subtitle')}`\n   [⬇️ Download]({_share('ShazamDown', q)})\n"
    await event.edit(out[:4000], link_preview=False)


@client.Command(command="ShazamSimilar", limitCmd=120)
async def shazamsimilar(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_similar(event))


# ------------------------------------------------------------------ search
async def do_search(event, query):
    results = await _itunes(query, 8)
    if not results:
        return await event.edit(f"**⚠️ Nothing Found For** `{query}`")
    out = f"**🔎 Songs For** `{query}`\n\n"
    for n, r in enumerate(results, 1):
        q = f"{r.get('artistName', '')} {r.get('trackName', '')}"
        out += (f"**{n}.** [{r.get('trackName')}]({r.get('trackViewUrl', '')}) — `{r.get('artistName')}`\n"
                f"   💿 `{r.get('collectionName', '-')}` · 🎼 `{r.get('primaryGenreName', '-')}` · 📅 `{str(r.get('releaseDate', ''))[:4]}`\n"
                f"   [⬇️ Download]({_share('ShazamDown', q)}) · [📝 Lyrics]({_share('ShazamLyrics', q)})\n\n")
    await event.edit(out[:4000], link_preview=False)


@client.Command(command=r"ShazamSearch (.*)", limitCmd=120)
async def shazamsearch(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_search(event, event.pattern_match.group(1).strip()))


# ------------------------------------------------------------------ download full song
def _dl_song(query, base):
    last = None
    for prefix in ("scsearch1:", "ytsearch1:"):
        opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "format": "bestaudio/best", "outtmpl": base + ".%(ext)s",
                "socket_timeout": 30, "retries": 3,
                "postprocessors": [{"type": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(prefix + query, download=True)
            entry = ((info or {}).get("entries") or [info])[0]
            if entry:
                return entry
        except Exception as e:
            last = e
    raise last or RuntimeError("not found")


async def do_down(event, query, track=None):
    folder = _folder(event)
    token = secrets.token_hex(5)
    base = f"{folder}SHD-{token}"
    await event.edit(f"**⬇️ Downloading** `{query}` ...")
    path = thumb = None
    try:
        info = await asyncio.to_thread(_dl_song, query, base)
        path = base + ".mp3"
        if not os.path.exists(path):
            cand = [n for n in os.listdir(folder) if n.startswith(f"SHD-{token}")]
            path = folder + cand[0] if cand else None
        if not path:
            raise RuntimeError("Download Failed")
        if os.path.getsize(path) > MAX_SIZE:
            raise RuntimeError("File Is Bigger Than Telegram Limit")
        title = (track or {}).get("title") or info.get("title") or query
        artist = (track or {}).get("subtitle") or info.get("uploader") or ""
        cover = ((track or {}).get("images") or {}).get("coverart") or info.get("thumbnail")
        if cover:
            try:
                await client.functions.download_file(cover, base + ".jpg")
                thumb = base + ".jpg" if os.path.exists(base + ".jpg") else None
            except Exception:
                thumb = None
        attrs = [types.DocumentAttributeAudio(duration=int(info.get("duration") or 0), voice=False, title=title, performer=artist),
                 types.DocumentAttributeFilename(file_name=f"{artist} - {title}.mp3")]
        await event.client.send_file(event.chat_id, path, thumb=thumb, attributes=attrs, caption=f"**🎵 {title}**\n**👤 {artist}**")
    finally:
        _rm(path, thumb)
    await event.delete()


async def do_down_entry(event, query):
    if query:
        return await do_down(event, query)
    track = await _track_from_reply(event)
    if not track:
        return await event.edit("**⚠️ The Song Was Not Recognized.**")
    _remember(event, track)
    await do_down(event, _query(track), track)


@client.Command(command=r"ShazamDown(?: (.*))?", limitCmd=300)
async def shazamdown(event):
    await event.edit(client.STRINGS["wait"])
    query = (event.pattern_match.group(1) or "").strip()
    if not query and not event.reply_message:
        return await event.edit("**⚠️ Reply To A Song Or Enter** `Artist - Title`")
    _start(event, do_down_entry(event, query))


# ------------------------------------------------------------------ charts
async def _chart(event, title, items, count):
    rows = [(_g(it, "rank"), _g(it, "artist") or _g(it, "subtitle") or "-", _g(it, "title") or "-") for it in (items or [])][:count]
    if not rows:
        return await event.edit("**⚠️ The Chart Is Empty.**")
    out = f"**{title}**\n\n"
    for n, (rank, artist, name) in enumerate(rows, 1):
        out += f"**{rank or n}.** {name} — `{artist}`\n   [⬇️]({_share('ShazamDown', f'{artist} {name}')})\n"
    await event.edit(out[:4000], link_preview=False)


async def do_top(event, country, count):
    shazam = Shazam()
    if country:
        items = await shazam.top_country_tracks(country.upper(), limit=count)
        await _chart(event, f"{_flag(country)} Shazam Top {country.upper()}", items, count)
    else:
        items = await shazam.top_world_tracks(limit=count)
        await _chart(event, "🌍 Shazam Top World", items, count)


@client.Command(command=r"ShazamTop(?: ([A-Za-z]{2}))?(?: (\d+))?", limitCmd=120)
async def shazamtop(event):
    await event.edit(client.STRINGS["wait"])
    count = max(1, min(int(event.pattern_match.group(2) or 10), 30))
    _start(event, do_top(event, event.pattern_match.group(1), count))


async def do_genre(event, genre, count):
    items = await Shazam().top_world_genre_tracks(genre.lower(), limit=count)
    await _chart(event, f"🎼 Shazam Top — {genre}", items, count)


@client.Command(command=r"ShazamGenre (\S+)(?: (\d+))?", limitCmd=120)
async def shazamgenre(event):
    await event.edit(client.STRINGS["wait"])
    count = max(1, min(int(event.pattern_match.group(2) or 10), 30))
    _start(event, do_genre(event, event.pattern_match.group(1), count))


# ------------------------------------------------------------------ history
@client.Command(command="ShazamHistory", limitCmd=60)
async def shazamhistory(event):
    hist = event.client.DB.get_key(HISTORY_KEY) or []
    if not hist:
        return await event.edit("**⚠️ No Recognized Songs Yet.**")
    out = "**🕘 Recognized Songs:**\n\n"
    for n, h in enumerate(hist[:20], 1):
        q = f"{h.get('artist', '')} {h.get('title', '')}".strip()
        out += f"**{n}.** {h.get('title')} — `{h.get('artist')}`\n   [⬇️]({_share('ShazamDown', q)})\n"
    await event.edit(out[:4000], link_preview=False)
