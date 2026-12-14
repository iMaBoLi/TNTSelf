import asyncio, os, re, secrets, shutil, time

import yt_dlp

from TNTSelf import client
from TNTSelf import tl as types

__NAME__ = "SoundCloud"
__INFO__ = {
    "Help": "Search and download anything from SoundCloud (tracks, playlists, artists' tracks, covers) with NO login or key.",
    "Commands": {
        "{CMD}SC <Link|Text>": {"Help": "Smart: track link / playlist link / artist link downloads, plain text searches and downloads the first result."},
        "{CMD}SCDown <Link|Text>": {"Help": "Download a track as MP3 (link or search text)."},
        "{CMD}SCSearch <Query>": {"Help": "Search tracks (with covers, links and quick download commands)."},
        "{CMD}SCTrack <Link>": {"Help": "Full info of a track (plays, likes, genre, tags, description)."},
        "{CMD}SCUser <Link|Name>": {"Help": "Artist profile info."},
        "{CMD}SCTracks <Link|Name> [Count]": {"Help": "Download the latest tracks of an artist (max 10)."},
        "{CMD}SCSet <Link> [Count]": {"Help": "Download tracks of a playlist/album (max 15)."},
        "{CMD}SCCover <Link>": {"Help": "Get the full size cover (original quality)."},
        "{CMD}SCTop <Query> [Count]": {"Help": "Most played tracks for a query (sorted by plays)."},
        "{CMD}SCRelated <Link>": {"Help": "Tracks similar to a given track."},
    },
}
client.HELP.update({__NAME__: __INFO__})

SC_RE = re.compile(r"(?:https?://)?(?:www\.|m\.|on\.)?(?:soundcloud\.com|snd\.sc)/\S+", re.I)
MAX_SIZE = 2000 * 1024 * 1024
BASE = {"quiet": True, "no_warnings": True, "retries": 5, "socket_timeout": 30}


def _clean(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", str(text))


def _tstr(sec):
    sec = int(sec or 0)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _num(n):
    return f"{int(n or 0):,}"


def _folder(event):
    base = getattr(event.client, "PATH", None) or "/tmp/"
    folder = os.path.join(base, "soundcloud") + os.sep
    os.makedirs(folder, exist_ok=True)
    return folder


def _link(text):
    m = SC_RE.search(text or "")
    if not m:
        return None
    url = m.group(0).rstrip(").,")
    return url if url.startswith("http") else "https://" + url


def _kind(url):
    path = re.sub(r"^https?://[^/]+/", "", url).split("?")[0].strip("/")
    parts = [p for p in path.split("/") if p]
    if "sets" in parts:
        return "set"
    if len(parts) == 1 or (len(parts) == 2 and parts[1] in ("tracks", "popular-tracks", "albums", "reposts", "likes")):
        return "user"
    return "track"


def _hq(url):
    return re.sub(r"-(large|t\d+x\d+|crop|badge|small|tiny|mini)\.", "-original.", url or "")


def _extract(target, flat=False, end=None):
    opts = dict(BASE)
    if flat:
        opts["extract_flat"] = True
    if end:
        opts["playlistend"] = end
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(target, download=False)


async def info_of(target, flat=False, end=None):
    return await asyncio.to_thread(_extract, target, flat, end)


async def search(query, count=10, sort=None):
    data = await info_of(f"scsearch{count}:{query}", True)
    entries = [e for e in ((data or {}).get("entries") or []) if e]
    if sort == "plays":
        entries.sort(key=lambda e: e.get("view_count") or 0, reverse=True)
    return entries


def _dl(url, base):
    opts = dict(BASE)
    opts.update({
        "format": "bestaudio/best", "outtmpl": base + ".%(ext)s", "noplaylist": True,
        "postprocessors": [{"type": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"}],
    })
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])


async def _fetch(url, path):
    try:
        await client.functions.download_file(url, path)
        return path if os.path.exists(path) and os.path.getsize(path) > 500 else None
    except Exception:
        return None


def _rm(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def _caption(t):
    link = t.get("webpage_url") or t.get("url") or ""
    text = (f"**🎧 {t.get('title')}**\n\n**👤 Artist:** `{t.get('uploader') or '-'}`\n"
            f"**▶️ Plays:** `{_num(t.get('view_count'))}`  **❤️** `{_num(t.get('like_count'))}`  **🔁** `{_num(t.get('repost_count'))}`\n"
            f"**⏱ Duration:** `{_tstr(t.get('duration'))}`")
    genres = t.get("genres") or ([t["genre"]] if t.get("genre") else [])
    if genres:
        text += f"\n**🏷 Genre:** `{', '.join(genres)}`"
    return text + f"\n\n{link}"


async def send_track(event, url, info=None, status=None):
    """Download one track as MP3 and send it with its cover."""
    folder = _folder(event)
    token = secrets.token_hex(5)
    base = f"{folder}SC-{token}"
    thumb = path = None
    try:
        if not info or not info.get("duration"):
            info = await info_of(url)
        if status:
            await status(f"**⬇️ Downloading** `{info.get('title')}` ...")
        await asyncio.to_thread(_dl, url, base)
        path = base + ".mp3"
        if not os.path.exists(path):
            cand = [n for n in os.listdir(folder) if n.startswith(f"SC-{token}")]
            path = folder + cand[0] if cand else None
        if not path:
            raise RuntimeError("download failed")
        if os.path.getsize(path) > MAX_SIZE:
            raise RuntimeError("file is bigger than Telegram limit")
        if info.get("thumbnail"):
            thumb = await _fetch(_hq(info["thumbnail"]), f"{base}.jpg") or await _fetch(info["thumbnail"], f"{base}.jpg")
        attrs = [types.DocumentAttributeAudio(duration=int(info.get("duration") or 0), voice=False, title=info.get("title") or "",
                                              performer=info.get("uploader") or ""),
                 types.DocumentAttributeFilename(file_name=f"{info.get('uploader') or 'SoundCloud'} - {info.get('title')}.mp3")]
        await event.client.send_file(event.chat_id, path, caption=_caption(info), thumb=thumb, attributes=attrs)
    finally:
        _rm(path, thumb)


async def guard(event, coro):
    try:
        await coro
    except Exception as e:
        await event.edit(f"**❌ SoundCloud error:**\n`{_clean(e)[-400:]}`")


def _start(event, coro):
    event.client.loop.create_task(guard(event, coro))


def _count(match, default, limit):
    try:
        return max(1, min(int(match), limit))
    except (TypeError, ValueError):
        return default


async def do_down(event, text):
    url = _link(text)
    if url:
        kind = _kind(url)
        if kind == "set":
            return await do_set(event, url, 5)
        if kind == "user":
            return await do_tracks(event, url, 3)
        await send_track(event, url, status=event.edit)
    else:
        await event.edit(f"**🔎 Searching** `{text}` ...")
        results = await search(text, 1)
        if not results:
            return await event.edit(f"**⚠️ Nothing found for** `{text}`")
        first = results[0]
        await send_track(event, first.get("webpage_url") or first.get("url"), None, event.edit)
    await event.delete()


async def do_set(event, url, count):
    data = await info_of(url, True, count)
    entries = [e for e in (data.get("entries") or []) if e][:count]
    if not entries:
        return await event.edit("**⚠️ The playlist is empty or private.**")
    for n, e in enumerate(entries, 1):
        await event.edit(f"**📀 {data.get('title')}** — `{n}/{len(entries)}`")
        try:
            await send_track(event, e.get("webpage_url") or e.get("url"))
        except Exception as ex:
            await event.client.send_message(event.chat_id, f"**⚠️ Skipped** `{e.get('title')}`: `{_clean(ex)[-120:]}`")
    await event.delete()


async def do_tracks(event, target, count):
    url = _link(target)
    if not url:
        url = f"https://soundcloud.com/{target.strip().lstrip('@').strip('/')}"
    if _kind(url) == "user" and not url.rstrip("/").endswith(("tracks", "popular-tracks")):
        url = url.rstrip("/") + "/tracks"
    await do_set(event, url, count)


# ------------------------------------------------------------------ commands
@client.Command(command=r"SC (.*)", limitCmd=300)
async def scsmart(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_down(event, event.pattern_match.group(1).strip()))


@client.Command(command=r"SCDown (.*)", limitCmd=300)
async def scdown(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_down(event, event.pattern_match.group(1).strip()))


async def do_search(event, query, sort=None, count=8):
    results = await search(query, count if not sort else 20, sort)
    results = results[:count]
    if not results:
        return await event.edit(f"**⚠️ Nothing found for** `{query}`")
    text = f"**🔎 SoundCloud {'Top' if sort else 'Search'}:** `{query}`\n\n"
    for n, r in enumerate(results, 1):
        link = r.get("webpage_url") or r.get("url")
        text += (f"**{n}.** [{r.get('title')}]({link})\n   👤 `{r.get('uploader') or '-'}` · ⏱ `{_tstr(r.get('duration'))}` · "
                 f"▶️ `{_num(r.get('view_count'))}` · ❤️ `{_num(r.get('like_count'))}`\n"
                 f"   [⬇️ Download](http://t.me/share/text?text={client.CMD}SCDown+{link}) · "
                 f"[ℹ️ Info](http://t.me/share/text?text={client.CMD}SCTrack+{link})\n\n")
    await event.edit(text[:4000], link_preview=False)


@client.Command(command=r"SCSearch (.*)", limitCmd=120)
async def scsearch(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_search(event, event.pattern_match.group(1).strip()))


@client.Command(command=r"SCTop (.*?)(?: (\d+))?", limitCmd=120)
async def sctop(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_search(event, event.pattern_match.group(1).strip(), "plays", _count(event.pattern_match.group(2), 8, 15)))


async def do_track(event, text):
    url = _link(text)
    if not url:
        res = await search(text, 1)
        if not res:
            return await event.edit(f"**⚠️ Nothing found for** `{text}`")
        url = res[0].get("webpage_url") or res[0].get("url")
    t = await info_of(url)
    caption = _caption(t)
    if t.get("tags"):
        tags = t["tags"] if isinstance(t["tags"], list) else []
        caption += "\n\n**#️⃣ Tags:** " + " ".join("#" + re.sub(r"\W", "", x) for x in tags[:8] if re.sub(r"\W", "", x))
    if t.get("description"):
        caption += f"\n\n**📝** {str(t['description'])[:350]}"
    thumb = await _fetch(_hq(t.get("thumbnail")), _folder(event) + f"SCI-{secrets.token_hex(4)}.jpg") if t.get("thumbnail") else None
    try:
        if thumb:
            await event.client.send_file(event.chat_id, thumb, caption=caption[:1020])
        else:
            await event.client.send_message(event.chat_id, caption[:4000])
    finally:
        _rm(thumb)
    await event.delete()


@client.Command(command=r"SCTrack (.*)", limitCmd=120)
async def sctrack(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_track(event, event.pattern_match.group(1).strip()))


async def do_user(event, target):
    url = _link(target) or f"https://soundcloud.com/{target.strip().lstrip('@').strip('/')}"
    data = await info_of(url.rstrip("/") + "/tracks" if _kind(url) == "user" and "/tracks" not in url else url, True, 5)
    entries = [e for e in (data.get("entries") or []) if e]
    name = data.get("uploader") or data.get("title") or target
    text = f"**👤 {name}**\n\n**🔗** {data.get('webpage_url') or url}\n**🆔 ID:** `{data.get('id')}`\n"
    if entries:
        text += "\n**🎶 Latest tracks:**\n"
        for n, e in enumerate(entries[:5], 1):
            link = e.get("webpage_url") or e.get("url")
            text += f"{n}. [{e.get('title')}]({link}) · ▶️ `{_num(e.get('view_count'))}`\n"
        text += f"\n[⬇️ Download latest 3](http://t.me/share/text?text={client.CMD}SCTracks+{url}+3)"
    await event.edit(text[:4000], link_preview=False)


@client.Command(command=r"SCUser (.*)", limitCmd=120)
async def scuser(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_user(event, event.pattern_match.group(1).strip()))


@client.Command(command=r"SCTracks (\S+)(?: (\d+))?", limitCmd=300)
async def sctracks(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_tracks(event, event.pattern_match.group(1), _count(event.pattern_match.group(2), 3, 10)))


@client.Command(command=r"SCSet (\S+)(?: (\d+))?", limitCmd=300)
async def scset(event):
    await event.edit(client.STRINGS["wait"])
    url = _link(event.pattern_match.group(1))
    if not url:
        return await event.edit("**⚠️ Invalid SoundCloud playlist link.**")
    _start(event, do_set(event, url, _count(event.pattern_match.group(2), 5, 15)))


async def do_cover(event, text):
    url = _link(text)
    if not url:
        return await event.edit("**⚠️ Invalid SoundCloud link.**")
    t = await info_of(url)
    thumbs = [x["url"] for x in (t.get("thumbnails") or []) if x.get("url")]
    cover = _hq(t.get("thumbnail") or (thumbs[-1] if thumbs else None))
    if not cover:
        return await event.edit("**⚠️ This track has no cover.**")
    path = _folder(event) + f"SCC-{secrets.token_hex(4)}.jpg"
    if not (await _fetch(cover, path) or await _fetch(t.get("thumbnail"), path)):
        return await event.edit("**⚠️ Could not download the cover.**")
    try:
        await event.client.send_file(event.chat_id, path, caption=f"**🖼 {t.get('title')}**", force_document=True)
    finally:
        _rm(path)
    await event.delete()


@client.Command(command=r"SCCover (.*)", limitCmd=60)
async def sccover(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_cover(event, event.pattern_match.group(1).strip()))


async def do_related(event, text):
    url = _link(text)
    if not url:
        return await event.edit("**⚠️ Invalid SoundCloud track link.**")
    data = await info_of(url.split("?")[0].rstrip("/") + "/recommended", True, 10)
    entries = [e for e in (data.get("entries") or []) if e][:10]
    if not entries:
        return await event.edit("**⚠️ No similar tracks found.**")
    out = "**🎼 Similar tracks:**\n\n"
    for n, e in enumerate(entries, 1):
        link = e.get("webpage_url") or e.get("url")
        out += f"**{n}.** [{e.get('title')}]({link}) — `{e.get('uploader') or '-'}`\n   [⬇️ Download](http://t.me/share/text?text={client.CMD}SCDown+{link})\n"
    await event.edit(out[:4000], link_preview=False)


@client.Command(command=r"SCRelated (.*)", limitCmd=120)
async def screlated(event):
    await event.edit(client.STRINGS["wait"])
    _start(event, do_related(event, event.pattern_match.group(1).strip()))
