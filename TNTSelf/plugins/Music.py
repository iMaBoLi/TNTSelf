"""Music studio: search songs, artists and albums, read lyrics and download tagged MP3 files.

Catalogue data comes from the public Deezer API and lyrics from LRCLIB (no keys).
Full audio is fetched with yt-dlp (SoundCloud first, then YouTube) and matched
against the catalogue duration so remixes and hour-long loops are skipped.
"""
from __future__ import annotations

import asyncio
import os
import re
import secrets
import shutil
from collections import OrderedDict

import yt_dlp

from TNTSelf import client
from TNTSelf import tl as types
from TNTSelf.compat import Button
from TNTSelf.functions import httpclient

__NAME__ = "Music"
__INFO__ = {
    "Help": "Search Music And Artists, See Song Info And Lyrics, Download Tagged MP3 Files.",
    "Commands": {
        "{CMD}Music <text>": {"Help": "Search Songs And Browse Them With Buttons."},
        "{CMD}MArtist <name>": {"Help": "Artist Profile: Top Songs, Albums And Similar Artists."},
        "{CMD}MAlbum <name>": {"Help": "Search Albums And Download A Whole Album."},
        "{CMD}MInfo [text]": {"Help": "Full Song Information (Or Reply To A Music).", "Reply": ["Music"]},
        "{CMD}MLyrics [text]": {"Help": "Lyrics Of A Song (Or Reply To A Music).", "Reply": ["Music"]},
        "{CMD}MDown <text or Deezer link>": {"Help": "Download The Best Matching Song With Cover And Tags."},
        "{CMD}MPreview <text>": {"Help": "Send A 30 Second Preview Of A Song."},
        "{CMD}MTop": {"Help": "World Top Songs Chart."},
        "{CMD}MFav": {"Help": "Your Favourite Songs."},
        "{CMD}MHistory": {"Help": "Your Last Downloads."},
        "{CMD}MQuality <128|192|320>": {"Help": "MP3 Bitrate For Downloads."},
    },
}
client.HELP.update({__NAME__: __INFO__})

DEEZER = "https://api.deezer.com"
LRCLIB = "https://lrclib.net/api"
PAGE = 8
_STATE = OrderedDict()          # token -> {"chat": int, "kind": str, "items": list, "title": str}
_DOWNLOADS = asyncio.Semaphore(2)


class MusicError(Exception):
    """A message that is safe to show to the user."""


# ------------------------------------------------------------------ data
async def _json(url, params=None):
    response = await httpclient.aget(url, params=params, timeout=(10, 30))
    if response.status_code != 200:
        raise MusicError(f"The Music Service Answered {response.status_code}. Try Again.")
    data = response.json()
    if isinstance(data, dict) and data.get("error"):
        raise MusicError("Not Found On The Music Service.")
    return data


async def _deezer(path, **params):
    return await _json(DEEZER + path, params or None)


async def _list(path, **params):
    return (await _deezer(path, **params)).get("data") or []


async def _track(track_id):
    return await _deezer(f"/track/{track_id}")


async def _first_track(query):
    link = re.search(r"deezer\.com/(?:[a-z]{2}/)?track/(\d+)", query)
    if link:
        return await _track(link.group(1))
    found = await _list("/search", q=query, limit=1)
    if not found:
        raise MusicError(f"Nothing Found For `{query[:80]}`.")
    return await _track(found[0]["id"])


async def _lyrics(artist, title, duration=0):
    response = await httpclient.aget(f"{LRCLIB}/search", params={"track_name": title, "artist_name": artist},
                                     timeout=(10, 30))
    if response.status_code != 200:
        return None
    rows = [r for r in response.json() if r.get("plainLyrics")]
    if not rows:
        return None
    if duration:
        rows.sort(key=lambda r: abs((r.get("duration") or 0) - duration))
    return rows[0]


def _clock(seconds):
    minutes, seconds = divmod(int(seconds or 0), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"


def _artists(track):
    names = [c["name"] for c in track.get("contributors") or []]
    return ", ".join(dict.fromkeys(names)) or (track.get("artist") or {}).get("name", "Unknown")


def _cover(track, size="cover_xl"):
    return (track.get("album") or {}).get(size) or ""


def _track_card(track):
    album = track.get("album") or {}
    lines = [f"**֍ {track['title']}**", f"**֍ {_artists(track)}**", ""]
    if album.get("title"):
        lines.append(f"**֍ Album:** `{album['title']}`")
    lines.append(f"**֍ Length:** `{_clock(track.get('duration'))}`")
    if track.get("release_date"):
        lines.append(f"**֍ Released:** `{track['release_date']}`")
    if track.get("track_position"):
        lines.append(f"#️⃣ Track: `{track['track_position']}`  Disc: `{track.get('disk_number', 1)}`")
    if track.get("bpm"):
        lines.append(f"**֍ BPM:** `{track['bpm']:.0f}`")
    if track.get("rank"):
        lines.append(f"**֍ Popularity:** `{min(100, track['rank'] // 10000)}/100`")
    if track.get("isrc"):
        lines.append(f"**֍ ISRC:** `{track['isrc']}`")
    if track.get("explicit_lyrics"):
        lines.append("🔞 Explicit Lyrics")
    if track.get("link"):
        lines.append(f"\n[Open On Deezer]({track['link']})")
    cover = _cover(track)
    # An invisible link makes Telegram show the cover art above the text.
    return (f"[\u200b]({cover})" if cover else "") + "\n".join(lines)


# ------------------------------------------------------------------ download
def _search_audio(query, duration):
    """Return the URL of the candidate whose length is closest to the catalogue."""
    fallback = None
    for prefix in ("scsearch6:", "ytsearch6:"):
        options = {"quiet": True, "no_warnings": True, "extract_flat": True, "socket_timeout": 30}
        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(prefix + query, download=False)
        except Exception:
            continue
        entries = [e for e in (info or {}).get("entries") or [] if e and (e.get("url") or e.get("webpage_url"))]
        if not entries:
            continue
        if not duration:
            return entries[0].get("webpage_url") or entries[0]["url"]
        best = min(entries, key=lambda e: abs((e.get("duration") or 10 ** 6) - duration))
        url = best.get("webpage_url") or best["url"]
        if abs((best.get("duration") or 10 ** 6) - duration) <= 8:
            return url
        fallback = fallback or url
    if fallback:
        return fallback
    raise MusicError("No Downloadable Source Was Found For This Song.")


def _fetch_audio(url, base, quality):
    options = {
        "quiet": True, "no_warnings": True, "noplaylist": True, "format": "bestaudio/best",
        "outtmpl": base + ".%(ext)s", "socket_timeout": 30, "retries": 3, "max_filesize": 300 * 1024 * 1024,
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": str(quality)}],
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])


async def _tag(source, target, cover, tags):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return source
    command = [ffmpeg, "-y", "-i", source]
    if cover:
        command += ["-i", cover, "-map", "0:a", "-map", "1:v", "-disposition:v", "attached_pic"]
    command += ["-c", "copy", "-id3v2_version", "3"]
    for key, value in tags.items():
        if value:
            command += ["-metadata", f"{key}={value}"]
    process = await asyncio.create_subprocess_exec(*command, target, stdout=asyncio.subprocess.DEVNULL,
                                                   stderr=asyncio.subprocess.DEVNULL)
    await process.wait()
    return target if process.returncode == 0 else source


async def _download(app, chat, track, reply_to=None):
    title, artists = track["title"], _artists(track)
    main = (track.get("artist") or {}).get("name") or artists
    quality = app.DB.get_key("MUSIC_QUALITY") or 320
    folder = os.path.join(app.PATH, "music", secrets.token_hex(5))
    os.makedirs(folder, exist_ok=True)
    base = os.path.join(folder, "audio")
    try:
        async with _DOWNLOADS:
            url = await asyncio.to_thread(_search_audio, f"{main} {title}", track.get("duration") or 0)
            await asyncio.to_thread(_fetch_audio, url, base, quality)
        path = base + ".mp3"
        if not os.path.exists(path):
            raise MusicError("The Download Did Not Produce An Audio File.")
        cover = None
        if _cover(track):
            try:
                cover = await client.functions.download_file(_cover(track, "cover_big"), os.path.join(folder, "cover.jpg"))
            except Exception:
                cover = None
        album = (track.get("album") or {}).get("title")
        path = await _tag(path, os.path.join(folder, "tagged.mp3"), cover, {
            "title": title, "artist": artists, "album": album,
            "track": track.get("track_position"), "date": str(track.get("release_date") or "")[:4],
        })
        safe = re.sub(r'[\\/:*?"<>|]+', " ", f"{main} - {title}")[:120]
        attributes = [
            types.DocumentAttributeAudio(duration=int(track.get("duration") or 0), voice=False, title=title, performer=artists),
            types.DocumentAttributeFilename(file_name=f"{safe}.mp3"),
        ]
        await app.send_file(chat, path, thumb=cover, attributes=attributes, reply_to=reply_to,
                            caption=f"**֍ {title}**\n**֍ {artists}**")
        _push(app, "MUSIC_HISTORY", {"id": track["id"], "name": f"{main} - {title}"})
    finally:
        shutil.rmtree(folder, ignore_errors=True)


async def _preview(app, chat, track):
    if not track.get("preview"):
        raise MusicError("This Song Has No Preview.")
    folder = os.path.join(app.PATH, "music", secrets.token_hex(5))
    try:
        path = await client.functions.download_file(track["preview"], os.path.join(folder, "preview.mp3"))
        attributes = [types.DocumentAttributeAudio(duration=30, voice=False, title=f"{track['title']} (preview)",
                                                   performer=_artists(track))]
        await app.send_file(chat, path, attributes=attributes)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _saved(app, key):
    value = app.DB.get_key(key)
    return value if isinstance(value, list) else []


def _push(app, key, entry, limit=50):
    items = [e for e in _saved(app, key) if e.get("id") != entry["id"]]
    app.DB.set_key(key, [entry, *items][:limit])


# ------------------------------------------------------------------ views
def _new_state(chat, kind, title, items):
    token = secrets.token_hex(3)
    _STATE[token] = {"chat": chat, "kind": kind, "title": title, "items": items}
    while len(_STATE) > 150:
        _STATE.popitem(last=False)
    return token


def _btn(o, label, *parts, style="primary"):
    return Button.inline(label, data=":".join(["TP", str(o), "MU", *map(str, parts)]), style=style)


def _close(o):
    return [_btn(o, "Close", "close", style="danger")]


def view_list(o, token, page=0):
    state = _STATE[token]
    items, kind = state["items"], state["kind"]
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))
    lines = [f"**֍ {state['title']}**", ""]
    numbers = []
    for n, item in enumerate(items[page * PAGE:(page + 1) * PAGE], page * PAGE):
        if kind == "track":
            lines.append(f"**{n + 1}.** {item['title']} — `{item['artist']['name']}` ({_clock(item.get('duration'))})")
        elif kind == "album":
            owner = (item.get("artist") or {}).get("name")
            lines.append(f"**{n + 1}.** 💿 {item['title']}" + (f" — `{owner}`" if owner else ""))
        else:
            lines.append(f"**{n + 1}.** 👤 {item['name']} ({item.get('nb_fan', 0):,} Fans)")
        numbers.append(_btn(o, str(n + 1), kind, token, n))
    rows = [numbers[i:i + 4] for i in range(0, len(numbers), 4)]
    nav = []
    if page > 0:
        nav.append(_btn(o, "‹ Prev", "list", token, page - 1))
    if page < pages - 1:
        nav.append(_btn(o, "Next ›", "list", token, page + 1))
    if nav:
        rows.append(nav)
    rows.append(_close(o))
    return "\n".join(lines)[:3900], rows


def view_track(o, token, track):
    tid = track["id"]
    rows = [
        [_btn(o, "⬇️ Download MP3", "down", token, tid, style="success"), _btn(o, "🎧 Preview", "prev", token, tid)],
        [_btn(o, "📝 Lyrics", "lyr", token, tid), _btn(o, "❤️ Favourite", "fav", token, tid)],
        [_btn(o, "👤 Artist", "art", token, track["artist"]["id"]), _btn(o, "💿 Album", "alb", token, track["album"]["id"])],
        [_btn(o, "✨ Similar Songs", "sim", token, track["artist"]["id"])],
        [_btn(o, "‹ Results", "list", token, 0), _btn(o, "Close", "close", style="danger")],
    ]
    return _track_card(track), rows


async def view_artist(o, token, artist_id):
    artist, top = await asyncio.gather(_deezer(f"/artist/{artist_id}"), _list(f"/artist/{artist_id}/top", limit=5))
    lines = [f"**֍ {artist['name']}**", "",
             f"**֍ Fans:** `{artist.get('nb_fan', 0):,}`", f"**֍ Albums:** `{artist.get('nb_album', 0)}`", "", "**֍ Top Songs**"]
    lines += [f"{n}. {t['title']}" for n, t in enumerate(top, 1)]
    if artist.get("link"):
        lines.append(f"\n[Open On Deezer]({artist['link']})")
    picture = artist.get("picture_xl")
    rows = [
        [_btn(o, "🔥 Top Songs", "top", token, artist_id), _btn(o, "💿 Albums", "albs", token, artist_id)],
        [_btn(o, "🧑‍🤝‍🧑 Similar Artists", "rel", token, artist_id), _btn(o, "📻 Artist Mix", "sim", token, artist_id)],
        _close(o),
    ]
    return (f"[\u200b]({picture})" if picture else "") + "\n".join(lines), rows


async def view_album(o, token, album_id):
    album = await _deezer(f"/album/{album_id}")
    tracks = (album.get("tracks") or {}).get("data") or []
    genres = ", ".join(g["name"] for g in (album.get("genres") or {}).get("data") or [])
    lines = [f"**֍ {album['title']}**", f"**֍ {album['artist']['name']}**", "",
             f"📅 `{album.get('release_date', '-')}`  🎵 `{album.get('nb_tracks', len(tracks))}` Songs  ⏱ `{_clock(album.get('duration'))}`"]
    if genres:
        lines.append(f"🎼 {genres}")
    if album.get("label"):
        lines.append(f"🏷 {album['label']}")
    lines.append("")
    lines += [f"{n}. {t['title']} ({_clock(t.get('duration'))})" for n, t in enumerate(tracks[:30], 1)]
    cover = album.get("cover_xl")
    rows = [
        [_btn(o, "🎵 Pick A Song", "albt", token, album_id), _btn(o, "⬇️ Whole Album", "all", token, album_id, style="success")],
        [_btn(o, "👤 Artist", "art", token, album["artist"]["id"])],
        _close(o),
    ]
    return ((f"[\u200b]({cover})" if cover else "") + "\n".join(lines))[:3900], rows


# ------------------------------------------------------------------ callbacks
@client.Callback(data=r"^TP:(\d+):MU:([a-z]+)(?::([0-9a-f]+))?(?::(\d+))?$")
async def music_callback(event):
    owner, action = int(event.data_match.group(1)), str(event.data_match.group(2))
    token, value = event.data_match.group(3), event.data_match.group(4)
    if action == "close":
        return await event.edit("**֍ Music Panel Closed.**")
    state = _STATE.get(str(token))
    if not state or value is None:
        return await event.answer("This Search Expired. Run The Command Again.", alert=True)
    token, value, app, chat = str(token), int(value), event.user, state["chat"]
    try:
        if action == "down":
            await event.answer("Downloading, This Can Take A Minute…")
            return await _download(app, chat, await _track(value))
        if action == "prev":
            await event.answer("Sending Preview…")
            return await _preview(app, chat, await _track(value))
        if action == "fav":
            track = await _track(value)
            _push(app, "MUSIC_FAVS", {"id": value, "name": f"{track['artist']['name']} - {track['title']}"})
            return await event.answer("Added To Favourites")
        if action == "all":
            tracks = await _list(f"/album/{value}/tracks", limit=30)
            await event.answer(f"Downloading {len(tracks)} Songs, One By One…", alert=True)
            failed = 0
            for item in tracks:
                try:
                    await _download(app, chat, await _track(item["id"]))
                except Exception:
                    failed += 1
                    client.LOGS.warning("Album track download failed", exc_info=True)
            return await app.send_message(chat, f"**֍ Album Finished: {len(tracks) - failed} Sent, {failed} Failed.**")
        await event.answer()
        if action == "list":
            text, rows = view_list(owner, token, value)
        elif action == "track":
            text, rows = view_track(owner, token, await _track(state["items"][value]["id"]))
        elif action == "lyr":
            track = await _track(value)
            found = await _lyrics(track["artist"]["name"], track["title"], track.get("duration"))
            body = found["plainLyrics"] if found else "No Lyrics Found."
            text = f"**֍ {track['title']}** — {track['artist']['name']}\n\n{body}"[:3900]
            rows = [[_btn(owner, "‹ Song", "song", token, value)], _close(owner)]
        elif action == "song":
            text, rows = view_track(owner, token, await _track(value))
        elif action in ("art", "artist"):
            artist_id = state["items"][value]["id"] if action == "artist" else value
            text, rows = await view_artist(owner, token, artist_id)
        elif action in ("alb", "album"):
            album_id = state["items"][value]["id"] if action == "album" else value
            text, rows = await view_album(owner, token, album_id)
        else:
            if action == "top":
                kind, title, items = "track", "Top Songs", await _list(f"/artist/{value}/top", limit=40)
            elif action == "sim":
                kind, title, items = "track", "Songs You May Like", await _list(f"/artist/{value}/radio", limit=40)
            elif action == "albs":
                kind, title, items = "album", "Albums", await _list(f"/artist/{value}/albums", limit=40)
            elif action == "rel":
                kind, title, items = "artist", "Similar Artists", await _list(f"/artist/{value}/related", limit=16)
            elif action == "albt":
                kind, title, items = "track", "Album Songs", await _list(f"/album/{value}/tracks", limit=50)
            else:
                return
            text, rows = view_list(owner, _new_state(chat, kind, title, items))
        await event.edit(text, buttons=rows)
    except MusicError as error:
        await app.send_message(chat, f"**֍ Error:** {error}")
    except Exception as error:
        client.LOGS.exception("Music action failed")
        await app.send_message(chat, f"**֍ Music Error: {type(error).__name__}: {str(error)[:200]}**")


@client.Inline(pattern=r"^MU:(list|art):([0-9a-f]+)$")
async def music_inline(event):
    mode, token = event.pattern_match.group(1), str(event.pattern_match.group(2))
    state = _STATE.get(token)
    if not state:
        return await event.answer([event.builder.article("Expired", text="**֍ This Search Expired.**")], cache_time=0)
    if mode == "art":
        text, rows = await view_artist(event.sender_id, token, state["items"][0]["id"])
    else:
        text, rows = view_list(event.sender_id, token)
    await event.answer([event.builder.article("Music", text=text, buttons=rows)], cache_time=0)


# ------------------------------------------------------------------ commands
async def _open(event, kind, title, items, mode="list"):
    if not items:
        raise MusicError("Nothing Found.")
    token = _new_state(event.chat_id, kind, title, items)
    try:
        result = await event.client.inline_query(client.bot.me.username, f"MU:{mode}:{token}")
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception:
        client.LOGS.warning("Music inline panel failed", exc_info=True)
        lines = [f"**֍ {title}**", ""]
        lines += [f"• [{i.get('title') or i.get('name')}]({i.get('link', '')})" for i in items[:10]]
        lines.append(f"\nDownload With `{client.CMD}MDown <name or link>`")
        await event.edit("\n".join(lines), link_preview=False)


async def _run(event, work):
    """Show a wait message, run ``work`` and turn failures into readable text."""
    await event.edit(client.STRINGS["wait"])
    try:
        await work()
    except MusicError as error:
        await event.edit(f"**֍ Error:** {error}")
    except Exception as error:
        client.LOGS.exception("Music command failed")
        await event.edit(f"**֍ Music Error: {type(error).__name__}: {str(error)[:200]}**")


async def _query_from(event):
    """Text after the command, else title/artist of the replied audio."""
    typed = (event.pattern_match.group(1) or "").strip()
    if typed:
        return typed
    reply = event.reply_message
    audio = getattr(reply, "audio", None) if reply else None
    if audio:
        name = f"{audio.performer or ''} {audio.title or ''}".strip()
        name = name or os.path.splitext(audio.file_name or "")[0]
        if name:
            return name
    raise MusicError("Write A Song Name, Or Reply To A Music That Has A Title.")


@client.Command(command=r"Music(?:\s+(.+))?")
async def music_search(event):
    async def work():
        query = await _query_from(event)
        await _open(event, "track", f"Songs For “{query[:50]}”", await _list("/search", q=query, limit=40))
    await _run(event, work)


@client.Command(command=r"MArtist\s+(.+)")
async def music_artist(event):
    async def work():
        query = event.pattern_match.group(1).strip()
        await _open(event, "artist", "Artist", await _list("/search/artist", q=query, limit=1), mode="art")
    await _run(event, work)


@client.Command(command=r"MAlbum\s+(.+)")
async def music_album(event):
    async def work():
        query = event.pattern_match.group(1).strip()
        await _open(event, "album", f"Albums For “{query[:50]}”", await _list("/search/album", q=query, limit=24))
    await _run(event, work)


@client.Command(command=r"MTop")
async def music_top(event):
    async def work():
        await _open(event, "track", "🌍 World Top Songs", await _list("/chart/0/tracks", limit=40))
    await _run(event, work)


@client.Command(command=r"MInfo(?:\s+(.+))?")
async def music_info(event):
    async def work():
        track = await _first_track(await _query_from(event))
        await event.edit(_track_card(track))
    await _run(event, work)


@client.Command(command=r"MLyrics(?:\s+(.+))?")
async def music_lyrics(event):
    async def work():
        query = await _query_from(event)
        track = await _first_track(query)
        found = await _lyrics(track["artist"]["name"], track["title"], track.get("duration"))
        if not found:
            raise MusicError("No Lyrics Found For This Song.")
        text = f"**֍ {track['title']}** — {track['artist']['name']}\n\n{found['plainLyrics']}"
        await event.edit(text[:4000])
        for start in range(4000, len(text), 4000):
            await event.client.send_message(event.chat_id, text[start:start + 4000])
    await _run(event, work)


@client.Command(command=r"MDown(?:\s+(.+))?", limitCmd=60)
async def music_down(event):
    async def work():
        track = await _first_track(await _query_from(event))
        await event.edit(f"**֍ Downloading {track['title']}** — {_artists(track)} …")
        await _download(event.client, event.chat_id, track, event.reply_to_message_id)
        await event.delete()
    await _run(event, work)


@client.Command(command=r"MPreview(?:\s+(.+))?")
async def music_preview(event):
    async def work():
        track = await _first_track(await _query_from(event))
        await _preview(event.client, event.chat_id, track)
        await event.delete()
    await _run(event, work)


async def _show_saved(event, key, title):
    items = _saved(event.client, key)
    if not items:
        return await event.edit(f"**֍ {title}: Nothing Yet.**")
    lines = [f"**֍ {title}**", ""]
    lines += [f"{n}. {e['name']}\n   `{client.CMD}MDown https://www.deezer.com/track/{e['id']}`" for n, e in enumerate(items[:20], 1)]
    await event.edit("\n".join(lines)[:4000], link_preview=False)


@client.Command(command=r"MFav")
async def music_favs(event):
    await _show_saved(event, "MUSIC_FAVS", "❤️ Favourite Songs")


@client.Command(command=r"MHistory")
async def music_history(event):
    await _show_saved(event, "MUSIC_HISTORY", "🕘 Last Downloads")


@client.Command(command=r"MQuality\s+(128|192|320)")
async def music_quality(event):
    event.client.DB.set_key("MUSIC_QUALITY", int(event.pattern_match.group(1)))
    await event.edit(f"**֍ Download Quality Is Now {event.pattern_match.group(1)} kbps.**")
