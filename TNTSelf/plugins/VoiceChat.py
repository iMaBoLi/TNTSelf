"""Voice chat music and video player (py-tgcalls)."""

import asyncio
import os
import random
import re
import shutil
import time
from urllib.parse import unquote, urlparse

import yt_dlp
from PIL import Image
from pytgcalls import PyTgCalls
from pytgcalls.types import AudioQuality, ChatUpdate, MediaStream, StreamEnded, VideoQuality

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.youtube import yt_search

__NAME__ = "Voice Chat"
__INFO__ = {
    "Help": "Play Music And Video In Voice Chats (YouTube, Links, Telegram Media)!",
    "Commands": {
        "{CMD}Play <query/link/reply>": {"Help": "Play audio (YouTube search/link/playlist, direct link, t.me link or replied media)"},
        "{CMD}VPlay <query/link/reply>": {"Help": "Play with video (also photos, gifs, stickers)"},
        "{CMD}PlayForce <query/link/reply>": {"Help": "Play right now, keep the rest of the queue"},
        "{CMD}PlaySearch <query>": {"Help": "Search YouTube and list results"},
        "{CMD}PlayPick <number>": {"Help": "Play a search result (add V for video: .PlayPick 2 V)"},
        "{CMD}PlayLast <count>": {"Help": "Queue the last media of this chat"},
        "{CMD}PlayFrom <@channel> <count>": {"Help": "Queue the last media of a channel"},
        "{CMD}Player": {"Help": "Control panel with buttons"},
        "{CMD}Skip <count>": {"Help": "Skip to the next item"},
        "{CMD}Pause": {"Help": "Pause"},
        "{CMD}Resume": {"Help": "Resume"},
        "{CMD}Stop": {"Help": "Stop and leave the voice chat"},
        "{CMD}VcMute": {"Help": "Mute the player"},
        "{CMD}VcUnmute": {"Help": "Unmute the player"},
        "{CMD}Volume <1-200>": {"Help": "Set volume"},
        "{CMD}Seek <mm:ss>": {"Help": "Jump to a time"},
        "{CMD}Forward <seconds>": {"Help": "Go forward"},
        "{CMD}Rewind <seconds>": {"Help": "Go back"},
        "{CMD}Replay": {"Help": "Restart the current item"},
        "{CMD}Loop <off/one/all/number>": {"Help": "Repeat mode"},
        "{CMD}Shuffle": {"Help": "Shuffle the queue"},
        "{CMD}Queue": {"Help": "Show the queue"},
        "{CMD}Now": {"Help": "Current item and position"},
        "{CMD}RemoveQ <number>": {"Help": "Remove from the queue"},
        "{CMD}MoveQ <from> <to>": {"Help": "Move an item in the queue"},
        "{CMD}ClearQ": {"Help": "Clear the queue"},
        "{CMD}Effect <name/off>": {"Help": "Audio effects (no name: list them)"},
        "{CMD}Sleep <minutes>": {"Help": "Stop after some minutes (0 cancels)"},
        "{CMD}PlSave <name>": {"Help": "Save the queue as a playlist"},
        "{CMD}PlLoad <name>": {"Help": "Load a saved playlist"},
        "{CMD}PlList": {"Help": "List saved playlists"},
        "{CMD}PlDel <name>": {"Help": "Delete a saved playlist"},
        "{CMD}PlayPublic <on/off>": {"Help": "Let members of this group use Play, VPlay, Queue, Now, VoteSkip"},
        "{CMD}VoteSkip": {"Help": "Members vote to skip"},
    },
}
client.HELP.update({__NAME__: __INFO__})

PLAYLIST_KEY = "VC_PLAYLISTS"
PUBLIC_KEY = "VC_PUBLIC"
MAX_QUEUE = 100
MAX_DURATION = 3 * 3600
MEMBER_LIMIT = 3
VOTES_NEEDED = 3
IMAGE_TIME = 20

BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "geo_bypass": True,
    "retries": 5,
    "fragment_retries": 5,
    "socket_timeout": 30,
}
CLIENT_SETS = [None, ["tv"], ["web_safari"], ["mweb"], ["ios"], ["android"]]

AUDIO_EXT = (".mp3", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wav", ".wma", ".amr", ".aiff", ".mka")
VIDEO_EXT = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".flv", ".wmv", ".ts", ".m4v", ".3gp", ".mpg", ".mpeg", ".m3u8", ".gif")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")

# name: (ffmpeg audio filter, playback speed). Speed changes are applied to audio-only items.
EFFECTS = {
    "bass": ("bass=g=12", 1.0),
    "treble": ("treble=g=8", 1.0),
    "loud": ("volume=2.0", 1.0),
    "soft": ("lowpass=f=2500", 1.0),
    "vocal": ("highpass=f=200,lowpass=f=3000", 1.0),
    "karaoke": ("stereotools=mlev=0.03", 1.0),
    "echo": ("aecho=0.8:0.9:500:0.3", 1.0),
    "reverb": ("aecho=0.8:0.88:60:0.4", 1.0),
    "8d": ("apulsator=hz=0.08", 1.0),
    "flanger": ("flanger", 1.0),
    "chorus": ("chorus=0.5:0.9:50:0.4:0.25:2", 1.0),
    "phone": ("highpass=f=500,lowpass=f=2000", 1.0),
    "nightcore": ("aresample=48000,asetrate=60000,aresample=48000", 1.25),
    "slowed": ("aresample=48000,asetrate=40800,aresample=48000", 0.85),
    "fast": ("atempo=1.5", 1.5),
    "slow": ("atempo=0.75", 0.75),
}

CALLS = {}  # user_id -> PyTgCalls
CALL_LOCKS = {}
SESSIONS = {}  # (user_id, chat_id) -> Session
SEARCHES = {}  # (user_id, chat_id) -> entries


class Session:
    def __init__(self, app, chat_id):
        self.app = app
        self.chat_id = chat_id
        self.queue = []
        self.current = None
        self.loop = "off"  # off, one, all or remaining repeat count
        self.volume = 100
        self.effect = None
        self.paused = False
        self.muted = False
        self.offset = 0.0
        self.started = 0.0
        self.paused_at = 0.0
        self.lock = asyncio.Lock()
        self.timer = None
        self.sleeper = None
        self.notice = None
        self.votes = set()
        self.dead = False

    @property
    def folder(self):
        path = f"{self.app.PATH}vc/{self.chat_id}/"
        os.makedirs(path, exist_ok=True)
        return path

    def speed(self):
        if self.effect and self.current and not self.current["video"]:
            return EFFECTS[self.effect][1]
        return 1.0

    def position(self):
        if not self.current or not self.started:
            return 0
        now = self.paused_at if self.paused else time.time()
        return max(0, self.offset + (now - self.started) * self.speed())


# ------------------------------------------------------------------ helpers
def clock(seconds):
    if not seconds:
        return "--:--"
    h, r = divmod(int(seconds), 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def parse_time(text):
    parts = text.strip().split(":")
    if not 1 <= len(parts) <= 3 or not all(part.isdigit() for part in parts):
        return None
    total = 0
    for part in parts:
        total = total * 60 + int(part)
    return total


def clean(text):
    return re.sub(r"[\[\]`*_\n]+", " ", str(text or "Unknown")).strip()[:60] or "Unknown"


def make_item(kind, ref, title, duration=None, video=False, **extra):
    return {"kind": kind, "ref": ref, "title": clean(title), "duration": int(duration or 0), "video": video, **extra}


def session_of(app, chat_id, create=False):
    key = (app.me.id, chat_id)
    session = SESSIONS.get(key)
    if session is None and create:
        session = SESSIONS[key] = Session(app, chat_id)
    return session


def is_owner(event):
    return bool(event.is_sudo or event.out)


def is_public(app, chat_id):
    return chat_id in (app.DB.get_key(PUBLIC_KEY) or [])


async def say(event, text):
    """Edit the owner's command; reply to members."""
    if is_owner(event):
        return await event.edit(text)
    return await event.reply(text)


def cancel(task):
    if task and task is not asyncio.current_task():
        task.cancel()


def remove_file(item):
    path = item.pop("_path", None) if item else None
    if path and os.path.isfile(path):
        os.remove(path)


async def get_calls(app):
    user_id = app.me.id
    async with CALL_LOCKS.setdefault(user_id, asyncio.Lock()):
        if user_id not in CALLS:
            calls = PyTgCalls(app)

            async def on_update(_, update):
                session = SESSIONS.get((user_id, update.chat_id))
                if not session:
                    return
                if isinstance(update, ChatUpdate):
                    if update.status & ChatUpdate.Status.LEFT_CALL:
                        await destroy(session, leave=False)
                elif isinstance(update, StreamEnded) and session.current:
                    audio = update.stream_type == StreamEnded.Type.AUDIO
                    if audio == session.current.get("_audio", True) and not session.current.get("_image"):
                        asyncio.create_task(advance(session, ended=session.current))

            calls.add_handler(on_update)
            await calls.start()
            CALLS[user_id] = calls
    return CALLS[user_id]


async def destroy(session, leave=True):
    session.dead = True
    SESSIONS.pop((session.app.me.id, session.chat_id), None)
    cancel(session.timer)
    cancel(session.sleeper)
    if leave:
        try:
            calls = await get_calls(session.app)
            await calls.leave_call(session.chat_id)
        except Exception as error:
            client.LOGS.debug("Voice chat leave failed: %s", error)
    shutil.rmtree(session.folder, ignore_errors=True)


# ------------------------------------------------------------------ resolving
def ydl_options(app, clients=None, **extra):
    options = dict(BASE_OPTS, **extra)
    cookie = app.PATH + "youtube-cookies.txt"
    if os.path.isfile(cookie):
        options["cookiefile"] = cookie
    if clients:
        options["extractor_args"] = {"youtube": {"player_client": clients}}
    return options


def fetch_online(app, url, video, folder):
    """Blocking. Returns (path_or_stream_url, info, is_live)."""
    fmt = "bestvideo[height<=720]+bestaudio/best[height<=720]/best" if video else "bestaudio/best"
    last = None
    for clients in CLIENT_SETS:
        try:
            options = ydl_options(app, clients, format=fmt)
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=False)
            if info.get("is_live"):
                options["format"] = "best[height<=720]/best"
                with yt_dlp.YoutubeDL(options) as ydl:
                    info = ydl.extract_info(url, download=False)
                return info["url"], info, True
            if (info.get("duration") or 0) > MAX_DURATION:
                raise ValueError("Media is longer than 3 hours.")
            options.update(outtmpl=f"{folder}yt_{random.randint(0, 10**9)}.%(ext)s",
                           merge_output_format="mkv", max_filesize=client.MAX_SIZE)
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=True)
            done = info.get("requested_downloads") or []
            path = done[0].get("filepath") if done else None
            if not path or not os.path.isfile(path):
                raise ValueError("Download failed or the file is too large.")
            return path, info, False
        except ValueError:
            raise
        except Exception as error:
            last = error
    raise RuntimeError(str(last)[:300])


async def has_audio(path):
    process = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    output, _ = await asyncio.wait_for(process.communicate(), 30)
    return bool(output.strip())


def to_png(path):
    target = os.path.splitext(path)[0] + "_frame.png"
    with Image.open(path) as image:
        image = image.convert("RGBA")
        image.thumbnail((1280, 720))
        canvas = Image.new("RGB", (max(2, image.width // 2 * 2), max(2, image.height // 2 * 2)), (0, 0, 0))
        canvas.paste(image, (0, 0), image)
        canvas.save(target)
    os.remove(path)
    return target


async def resolve(session, item, status=None):
    """Make the item playable: sets item["_path"] and helper flags."""
    if item.get("_path"):
        return
    app, headers = session.app, None
    if item["kind"] == "yt":
        path, info, live = await asyncio.to_thread(fetch_online, app, item["ref"], item["video"], session.folder)
        item["title"] = clean(info.get("title") or item["title"])
        item["duration"] = 0 if live else int(info.get("duration") or item["duration"])
        item["_live"] = live
        if live:
            agent = (info.get("http_headers") or {}).get("User-Agent")
            headers = {"User-Agent": agent} if agent else None
    elif item["kind"] == "tg":
        message = await app.get_messages(item["ref"], ids=item["msg_id"])
        if not message or not message.media:
            raise ValueError("The Telegram message no longer has media.")
        name = (message.file.name if message.file else None) or ""
        extension = os.path.splitext(name)[1].lower() or {
            "audio": ".mp3", "voice": ".ogg", "video": ".mp4", "video_note": ".mp4",
            "animation": ".mp4", "photo": ".jpg",
        }.get(message.media.value, "")
        if message.media.value == "sticker":
            extension = ".webm" if message.sticker.is_video else ".webp"
        target = f"{session.folder}tg_{item['msg_id']}_{random.randint(0, 10**9)}{extension}"
        extra = {"progress_callback": status.progress(download=True)} if status else {}
        path = await message.download_media(target, **extra)
        if not path:
            raise ValueError("Download failed.")
    else:
        path = item["ref"]
    extension = os.path.splitext(urlparse(str(path)).path)[1].lower()
    item["_image"] = item["video"] and extension in IMAGE_EXT
    if item["_image"] and os.path.isfile(path) and extension != ".png":
        path = await asyncio.to_thread(to_png, path)
    item["_headers"] = headers
    item["_audio"] = True if item.get("_live") else await has_audio(path)
    item["_path"] = path


# ------------------------------------------------------------------ playback
async def start_stream(session, offset=0):
    item = session.current
    calls = await get_calls(session.app)
    parameters = []
    if offset and not item.get("_live") and not item.get("_image"):
        parameters.append(f"-ss {int(offset)}")
    if session.effect:
        audio_filter, speed = EFFECTS[session.effect]
        if speed == 1.0 or not item["video"]:
            parameters.append(f"--audio ---mid -af {audio_filter}")
    stream = MediaStream(
        item["_path"],
        AudioQuality.HIGH,
        VideoQuality.HD_720p,
        video_flags=MediaStream.Flags.AUTO_DETECT if item["video"] else MediaStream.Flags.IGNORE,
        headers=item.get("_headers"),
        ffmpeg_parameters=" ".join(parameters) or None,
    )
    await calls.play(session.chat_id, stream)
    session.offset = offset
    session.started = time.time()
    session.paused = False
    if session.volume != 100:
        try:
            await calls.change_volume_call(session.chat_id, session.volume)
        except Exception as error:
            client.LOGS.debug("Volume change failed: %s", error)
    if session.muted:
        await calls.mute(session.chat_id)
    cancel(session.timer)
    session.timer = None
    if item.get("_image"):
        session.timer = asyncio.create_task(image_timer(session, item))


async def image_timer(session, item):
    remaining = IMAGE_TIME
    while remaining > 0:
        await asyncio.sleep(1)
        if not session.paused:
            remaining -= 1
    await advance(session, ended=item)


def now_text(session):
    item = session.current
    if not item:
        return "**• Nothing is playing.**"
    total = item["duration"]
    position = session.position()
    if item.get("_live"):
        bar = "LIVE"
    elif total:
        filled = min(14, int(position * 15 / total))
        bar = f"{clock(position)} {'━' * filled}●{'─' * (14 - filled)} {clock(total)}"
    else:
        bar = clock(position)
    state = "Paused" if session.paused else "Playing"
    return (
        f"**• {state} {'Video' if item['video'] else 'Audio'}:** `{item['title']}`\n\n`{bar}`\n\n"
        f"**• Requested By:** `{item.get('by') or 'Owner'}`\n"
        f"**• Queue:** `{len(session.queue)}`  **Loop:** `{session.loop}`  **Volume:** `{session.volume}`"
        f"  **Effect:** `{session.effect or 'off'}`"
    )


async def announce(session, text):
    try:
        if session.notice:
            await session.notice.delete()
        session.notice = await session.app.send_message(session.chat_id, text)
    except Exception as error:
        client.LOGS.debug("Voice chat notice failed: %s", error)


async def advance(session, ended=None, force=False, status=None):
    """Move to the next item.

    ended: the item that finished by itself. force: skip the current item.
    With neither, only start playing if the player is idle.
    """
    async with session.lock:
        if session.dead:
            return
        previous = session.current
        if ended is not None:
            if previous is not ended:
                return
        elif previous and not force:
            return
        again = False
        if ended is not None and previous:
            if session.loop == "one":
                again = True
            elif isinstance(session.loop, int):
                again = True
                session.loop = session.loop - 1 if session.loop > 1 else "off"
        if not again and previous:
            if session.loop == "all":
                session.queue.append(dict(previous))
                session.queue[-1].pop("_path", None)
            remove_file(previous)
        session.votes.clear()
        item = previous if again else (session.queue.pop(0) if session.queue else None)
        while item:
            session.current = item
            session.started = 0
            try:
                await resolve(session, item, status)
                if session.dead:
                    return
                await start_stream(session)
                break
            except Exception as error:
                client.LOGS.warning("Voice chat play failed: %s", error)
                if session.dead:
                    return
                remove_file(item)
                await announce(session, f"**• Can't Play:** `{item['title']}`\n\n`{type(error).__name__}: {str(error)[:300]}`")
                item = session.queue.pop(0) if session.queue else None
        if not item:
            session.current = None
            await destroy(session)
            return
        if status:
            try:
                await status.edit(now_text(session))
                return
            except Exception:
                pass
        await announce(session, now_text(session))


async def restart(session, offset):
    async with session.lock:
        if session.current and not session.dead:
            await start_stream(session, offset)


async def toggle_pause(session, pause):
    if not session.current or session.paused == pause:
        return
    calls = await get_calls(session.app)
    if pause:
        await calls.pause(session.chat_id)
        session.paused_at = time.time()
    else:
        await calls.resume(session.chat_id)
        session.started += time.time() - session.paused_at
    session.paused = pause


async def set_volume(session, volume):
    session.volume = max(1, min(200, volume))
    calls = await get_calls(session.app)
    await calls.change_volume_call(session.chat_id, session.volume)


async def seek(session, seconds):
    item = session.current
    if not item or item.get("_live") or item.get("_image"):
        return False
    if item["duration"]:
        seconds = min(seconds, max(0, item["duration"] - 2))
    await restart(session, max(0, seconds))
    return True


async def enqueue(event, items, force=False, status=None):
    session = session_of(event.client, event.chat_id, create=True)
    if not is_owner(event):
        mine = sum(1 for item in session.queue if item.get("by_id") == event.sender_id)
        items = items[:max(0, MEMBER_LIMIT - mine)]
        if not items:
            return await say(event, f"**• You already have {MEMBER_LIMIT} items in the queue.**")
    items = items[:MAX_QUEUE - len(session.queue)]
    if not items:
        return await say(event, "**• The queue is full.**")
    if force:
        session.queue[:0] = items
    else:
        session.queue.extend(items)
    status = status or await say(event, client.STRINGS["wait"])
    if force and session.current:
        return await advance(session, force=True, status=status)
    if session.current is None:
        return await advance(session, status=status)
    number = len(session.queue) - len(items) + 1
    extra = f" (+{len(items) - 1} more)" if len(items) > 1 else ""
    await status.edit(f"**• Added To Queue #{number}:** `{items[0]['title']}`{extra}")


# ------------------------------------------------------------------ building items
def media_item(message, video):
    """Queue item for a Telegram message, or None if it can't be played."""
    if not message or not message.media:
        return None
    kind = message.media.value
    media = getattr(message, kind, None)
    if kind not in ("audio", "voice", "video", "video_note", "animation", "document", "photo", "sticker"):
        return None
    name = getattr(media, "file_name", None)
    visual_only = kind in ("photo", "sticker", "animation")
    if kind in ("audio", "voice"):
        video = False
    elif kind == "sticker" and media.is_animated:
        return None
    elif kind == "document":
        mime = media.mime_type or ""
        extension = os.path.splitext(name or "")[1].lower()
        if mime.startswith("audio/") or extension in AUDIO_EXT:
            video = False
        elif mime.startswith("image/") or extension in IMAGE_EXT:
            visual_only = True
        elif not (mime.startswith("video/") or extension in VIDEO_EXT):
            return None
    if (getattr(media, "file_size", 0) or 0) > client.MAX_SIZE:
        return None
    title = getattr(media, "title", None) or name or getattr(message, "caption", None) or kind.replace("_", " ").title()
    if getattr(media, "performer", None):
        title = f"{media.performer} - {title}"
    return make_item("tg", message.chat.id, title, getattr(media, "duration", 0),
                     video or visual_only, msg_id=message.id)


def entry_item(entry, video):
    url = entry.get("url") or ""
    if not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={entry['id']}"
    return make_item("yt", url, entry.get("title") or entry.get("id"), entry.get("duration"), video)


async def search(app, query, limit):
    entries, status = await asyncio.to_thread(yt_search, query, limit, app.PATH + "youtube-cookies.txt")
    if not entries:
        raise ValueError("No results." if status == "NoResults" else "YouTube search failed.")
    return entries


def playlist_entries(app, url):
    options = ydl_options(app, extract_flat="in_playlist", noplaylist=False, playlistend=25)
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)
    return [entry for entry in info.get("entries") or [] if entry and entry.get("id")]


async def items_from_text(event, text, video):
    app, owner = event.client, is_owner(event)
    link = re.match(r"^(?:https?://)?t\.me/(c/)?(\w+)/(?:\d+/)?(\d+)", text)
    if link:
        if not owner:
            raise ValueError("Members can't use Telegram links.")
        private, chat, msg_id = link.groups()
        chat = int(f"-100{chat}") if private else chat
        item = media_item(await app.get_messages(chat, ids=int(msg_id)), video)
        if not item:
            raise ValueError("That message has no playable media.")
        return [item]
    if re.match(r"^https?://\S+$", text):
        host = (urlparse(text).hostname or "").lower()
        youtube = host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com")
        if youtube:
            if owner and ("list=" in text or "/playlist" in text):
                entries = await asyncio.to_thread(playlist_entries, app, text)
                if entries:
                    return [entry_item(entry, video) for entry in entries]
            return [make_item("yt", text, "YouTube", 0, video)]
        if not owner:
            raise ValueError("Members can only use YouTube links.")
        path = urlparse(text).path
        extension = os.path.splitext(path)[1].lower()
        if extension in AUDIO_EXT + VIDEO_EXT + IMAGE_EXT:
            name = unquote(os.path.basename(path))
            video = extension in IMAGE_EXT or (video and extension not in AUDIO_EXT)
            return [make_item("url", text, name, 0, video)]
        return [make_item("yt", text, host, 0, video)]
    return [entry_item((await search(app, text, 1))[0], video)]


# ------------------------------------------------------------------ commands
def allowed(event):
    if event.chat_id >= 0:
        return False
    return is_owner(event) or is_public(event.client, event.chat_id)


def requester(event, items):
    if not is_owner(event):
        user = event.from_user
        for item in items:
            item["by"] = clean(user.first_name if user else "Member")
            item["by_id"] = event.sender_id
    return items


async def need_group(event):
    if event.chat_id < 0:
        return False
    await event.edit("**• Voice chat commands only work in groups and channels.**")
    return True


async def active(event):
    session = session_of(event.client, event.chat_id)
    if not session or not session.current:
        await say(event, "**• Nothing is playing.**")
        return None
    return session


async def queue_from(event, chat, count, video=False):
    status = await event.edit(client.STRINGS["wait"])
    items = []
    async for message in event.client.get_chat_history(chat, limit=500):
        if message.media and message.media.value in ("audio", "voice", "video", "video_note", "document"):
            item = media_item(message, video or message.media.value in ("video", "video_note"))
            if item:
                items.append(item)
        if len(items) >= max(1, min(count, 30)):
            break
    if not items:
        return await status.edit("**• No playable media found.**")
    await enqueue(event, items[::-1], status=status)


@client.Command(command=r"(V?Play)(Force)?(?:\s+([\s\S]+))?", onlysudo=False, allowedits=False)
async def play(event):
    if event.chat_id >= 0:
        if is_owner(event):
            await need_group(event)
        return
    if not allowed(event):
        return
    video = event.pattern_match.group(1).lower() == "vplay"
    force = bool(event.pattern_match.group(2)) and is_owner(event)
    text = (event.pattern_match.group(3) or "").strip()
    try:
        if text:
            status = await say(event, client.STRINGS["wait"])
            items = await items_from_text(event, text, video)
        elif event.is_reply and event.reply_message:
            item = media_item(event.reply_message, video)
            if not item:
                return await say(event, "**• This media can't be played.** (animated .tgs stickers are not supported)")
            status, items = await say(event, client.STRINGS["wait"]), [item]
        else:
            return await say(event, "**• Reply to a media or send a name or link:** `.Play <query>`")
        await enqueue(event, requester(event, items), force=force, status=status)
    except Exception as error:
        client.LOGS.warning("Voice chat request failed: %s", error)
        await say(event, f"**• Error:** `{str(error)[:300]}`")


@client.Command(command=r"PlaySearch\s+([\s\S]+)")
async def play_search(event):
    if await need_group(event):
        return
    await event.edit(client.STRINGS["wait"])
    try:
        entries = await search(event.client, event.pattern_match.group(1).strip(), 10)
    except ValueError as error:
        return await event.edit(f"**• {error}**")
    SEARCHES[(event.client.me.id, event.chat_id)] = entries
    lines = [f"`{number}.` {clean(entry.get('title'))} ({clock(entry.get('duration'))})"
             for number, entry in enumerate(entries, 1)]
    await event.edit("**• Results:**\n\n" + "\n".join(lines) + "\n\n`.PlayPick <number>` (add `V` for video)")


@client.Command(command=r"PlayPick\s+(\d+)(\s+v)?")
async def play_pick(event):
    if await need_group(event):
        return
    entries = SEARCHES.get((event.client.me.id, event.chat_id)) or []
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(entries):
        return await event.edit("**• Invalid number. Use `.PlaySearch` first.**")
    await enqueue(event, [entry_item(entries[number - 1], bool(event.pattern_match.group(2)))])


@client.Command(command=r"PlayLast(?:\s+(\d+))?")
async def play_last(event):
    if await need_group(event):
        return
    await queue_from(event, event.chat_id, int(event.pattern_match.group(1) or 10))


@client.Command(command=r"PlayFrom\s+(\S+)(?:\s+(\d+))?")
async def play_from(event):
    if await need_group(event):
        return
    chat = event.pattern_match.group(1)
    chat = int(chat) if chat.lstrip("-").isdigit() else chat
    try:
        await queue_from(event, chat, int(event.pattern_match.group(2) or 10))
    except Exception as error:
        await event.edit(f"**• Error:** `{str(error)[:300]}`")


@client.Command(command=r"PlayPublic\s+(on|off)")
async def play_public(event):
    if await need_group(event):
        return
    enabled = event.pattern_match.group(1).lower() == "on"
    chats = [chat for chat in event.client.DB.get_key(PUBLIC_KEY) or [] if chat != event.chat_id]
    if enabled:
        chats.append(event.chat_id)
    event.client.DB.set_key(PUBLIC_KEY, chats)
    await event.edit(f"**• Public player is now {'On' if enabled else 'Off'} in this chat.**")


@client.Command(command=r"VoteSkip", onlysudo=False, allowedits=False)
async def vote_skip(event):
    if not allowed(event):
        return
    session = await active(event)
    if not session:
        return
    session.votes.add(event.sender_id)
    if len(session.votes) < VOTES_NEEDED and not is_owner(event):
        return await say(event, f"**• Skip votes:** `{len(session.votes)}/{VOTES_NEEDED}`")
    await say(event, "**• Skipping.**")
    await advance(session, force=True)


@client.Command(command=r"Queue", onlysudo=False, allowedits=False)
async def show_queue(event):
    if not allowed(event):
        return
    session = await active(event)
    if not session:
        return
    lines = [f"**• Now:** `{session.current['title']}`", ""]
    lines += [f"`{number}.` {item['title']} ({clock(item['duration'])})"
              for number, item in enumerate(session.queue[:20], 1)]
    if len(session.queue) > 20:
        lines.append(f"... and {len(session.queue) - 20} more")
    if not session.queue:
        lines.append("The queue is empty.")
    await say(event, "\n".join(lines))


@client.Command(command=r"Now", onlysudo=False, allowedits=False)
async def show_now(event):
    if not allowed(event):
        return
    session = await active(event)
    if session:
        await say(event, now_text(session))


@client.Command(command=r"Skip(?:\s+(\d+))?")
async def skip(event):
    session = await active(event)
    if not session:
        return
    del session.queue[:max(0, int(event.pattern_match.group(1) or 1) - 1)]
    status = await event.edit(client.STRINGS["wait"])
    if not session.queue and session.loop != "all":
        await destroy(session)
        return await status.edit("**• Queue finished, left the voice chat.**")
    await advance(session, force=True, status=status)


@client.Command(command=r"(Pause|Resume)")
async def pause_resume(event):
    session = await active(event)
    if not session:
        return
    pause = event.pattern_match.group(1).lower() == "pause"
    await toggle_pause(session, pause)
    await event.edit(f"**• {'Paused' if pause else 'Resumed'}.**")


@client.Command(command=r"Stop")
async def stop(event):
    session = session_of(event.client, event.chat_id)
    if not session:
        return await event.edit("**• Nothing is playing.**")
    await destroy(session)
    await event.edit("**• Stopped and left the voice chat.**")


@client.Command(command=r"(VcMute|VcUnmute)")
async def mute(event):
    session = await active(event)
    if not session:
        return
    muted = event.pattern_match.group(1).lower() == "vcmute"
    calls = await get_calls(event.client)
    await (calls.mute if muted else calls.unmute)(event.chat_id)
    session.muted = muted
    await event.edit(f"**• {'Muted' if muted else 'Unmuted'}.**")


@client.Command(command=r"Volume(?:\s+(\d+))?")
async def volume(event):
    session = await active(event)
    if not session:
        return
    if event.pattern_match.group(1):
        await set_volume(session, int(event.pattern_match.group(1)))
    await event.edit(f"**• Volume:** `{session.volume}`")


@client.Command(command=r"Seek\s+([\d:]+)")
async def seek_to(event):
    session = await active(event)
    if not session:
        return
    seconds = parse_time(event.pattern_match.group(1))
    if seconds is None or not await seek(session, seconds):
        return await event.edit("**• Can't seek here.**")
    await event.edit(now_text(session))


@client.Command(command=r"(Forward|Rewind)(?:\s+(\d+))?")
async def jump(event):
    session = await active(event)
    if not session:
        return
    step = int(event.pattern_match.group(2) or 10)
    if event.pattern_match.group(1).lower() == "rewind":
        step = -step
    if not await seek(session, session.position() + step):
        return await event.edit("**• Can't seek here.**")
    await event.edit(now_text(session))


@client.Command(command=r"Replay")
async def replay(event):
    session = await active(event)
    if session:
        await restart(session, 0)
        await event.edit(now_text(session))


@client.Command(command=r"Loop(?:\s+(off|one|all|\d+))?")
async def loop(event):
    session = await active(event)
    if not session:
        return
    mode = (event.pattern_match.group(1) or ("off" if session.loop != "off" else "one")).lower()
    if mode.isdigit():
        mode = int(mode) or "off"
    session.loop = mode
    await event.edit(f"**• Loop:** `{mode}`")


@client.Command(command=r"Shuffle")
async def shuffle(event):
    session = await active(event)
    if session:
        random.shuffle(session.queue)
        await event.edit(f"**• Shuffled {len(session.queue)} items.**")


@client.Command(command=r"RemoveQ\s+(\d+)")
async def remove_queue(event):
    session = await active(event)
    if not session:
        return
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(session.queue):
        return await event.edit("**• Invalid number.**")
    item = session.queue.pop(number - 1)
    await event.edit(f"**• Removed:** `{item['title']}`")


@client.Command(command=r"MoveQ\s+(\d+)\s+(\d+)")
async def move_queue(event):
    session = await active(event)
    if not session:
        return
    source, target = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if not (1 <= source <= len(session.queue) and 1 <= target <= len(session.queue)):
        return await event.edit("**• Invalid number.**")
    item = session.queue.pop(source - 1)
    session.queue.insert(target - 1, item)
    await event.edit(f"**• Moved to #{target}:** `{item['title']}`")


@client.Command(command=r"ClearQ")
async def clear_queue(event):
    session = await active(event)
    if session:
        session.queue.clear()
        await event.edit("**• Queue cleared.**")


@client.Command(command=r"Effect(?:\s+(\w+))?")
async def effect(event):
    name = (event.pattern_match.group(1) or "").lower()
    if name != "off" and name not in EFFECTS:
        names = " ".join(f"`{key}`" for key in EFFECTS)
        return await event.edit(f"**• Effects:** {names} `off`")
    session = await active(event)
    if not session:
        return
    position = session.position()
    session.effect = None if name == "off" else name
    await restart(session, position)
    note = ""
    if session.effect and session.current and session.current["video"] and EFFECTS[session.effect][1] != 1.0:
        note = "\nSpeed effects only apply to audio items."
    await event.edit(f"**• Effect:** `{name}`{note}")


async def sleep_timer(session, minutes):
    await asyncio.sleep(minutes * 60)
    await destroy(session)


@client.Command(command=r"Sleep\s+(\d+)")
async def sleep(event):
    session = await active(event)
    if not session:
        return
    minutes = int(event.pattern_match.group(1))
    cancel(session.sleeper)
    session.sleeper = asyncio.create_task(sleep_timer(session, minutes)) if minutes else None
    await event.edit(f"**• Sleep timer:** `{f'{minutes} minutes' if minutes else 'off'}`")


# ------------------------------------------------------------------ saved playlists
@client.Command(command=r"PlSave\s+(\S+)")
async def playlist_save(event):
    session = await active(event)
    if not session:
        return
    name = event.pattern_match.group(1).lower()
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    playlists[name] = [
        {key: value for key, value in item.items() if not key.startswith("_") and not key.startswith("by")}
        for item in [session.current] + session.queue
    ]
    event.client.DB.set_key(PLAYLIST_KEY, playlists)
    await event.edit(f"**• Playlist** `{name}` **saved** ({len(playlists[name])} items).")


@client.Command(command=r"PlLoad\s+(\S+)")
async def playlist_load(event):
    if await need_group(event):
        return
    items = (event.client.DB.get_key(PLAYLIST_KEY) or {}).get(event.pattern_match.group(1).lower())
    if not items:
        return await event.edit("**• Playlist not found.**")
    await enqueue(event, [dict(item) for item in items])


@client.Command(command=r"PlList")
async def playlist_list(event):
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    if not playlists:
        return await event.edit("**• No saved playlists.**")
    await event.edit("**• Playlists:**\n\n" + "\n".join(f"`{name}` ({len(items)})" for name, items in playlists.items()))


@client.Command(command=r"PlDel\s+(\S+)")
async def playlist_delete(event):
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    if playlists.pop(event.pattern_match.group(1).lower(), None) is None:
        return await event.edit("**• Playlist not found.**")
    event.client.DB.set_key(PLAYLIST_KEY, playlists)
    await event.edit("**• Playlist deleted.**")


# ------------------------------------------------------------------ control panel
def panel(user_id, chat_id, session):
    def button(label, action):
        return Button.inline(label, data=f"TP:{user_id}:VC:{action}:{chat_id}")

    if not session or not session.current:
        return "**• Nothing is playing.**", [[button("Refresh", "ref")]]
    rows = [
        [button("Replay", "replay"), button("Resume" if session.paused else "Pause", "pause"), button("Skip", "skip")],
        [button("-30s", "b30"), button("-10s", "b10"), button("+10s", "f10"), button("+30s", "f30")],
        [button("Vol -", "vd"), button("Unmute" if session.muted else "Mute", "mute"), button("Vol +", "vu")],
        [button(f"Loop: {session.loop}", "loop"), button("Shuffle", "shuf")],
        [button("Refresh", "ref"), button("Stop", "stop")],
    ]
    return now_text(session), rows


@client.Command(command=r"Player")
async def player(event):
    if await need_group(event):
        return
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, f"vcpanel {event.chat_id}")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern=r"^vcpanel (-?\d+)$")
async def player_inline(event):
    chat_id = int(event.pattern_match.group(1))
    text, rows = panel(event.sender_id, chat_id, session_of(event.user, chat_id))
    await event.answer([event.builder.article("Player", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^TP:(\d+):VC:(\w+):(-?\d+)$")
async def player_callback(event):
    action, chat_id = str(event.data_match.group(2)), int(event.data_match.group(3))
    session = session_of(event.user, chat_id)
    if session and session.current:
        if action == "pause":
            await toggle_pause(session, not session.paused)
        elif action == "stop":
            await destroy(session)
        elif action in ("vd", "vu"):
            await set_volume(session, session.volume + (10 if action == "vu" else -10))
        elif action == "mute":
            calls = await get_calls(event.user)
            await (calls.unmute if session.muted else calls.mute)(chat_id)
            session.muted = not session.muted
        elif action == "loop":
            session.loop = {"off": "one", "one": "all"}.get(session.loop, "off")
        elif action == "shuf":
            random.shuffle(session.queue)
        elif action in ("skip", "replay", "b10", "b30", "f10", "f30"):
            await event.answer("Please wait...")
            if action == "skip":
                await advance(session, force=True)
            elif action == "replay":
                await restart(session, 0)
            else:
                step = int(action[1:]) * (1 if action[0] == "f" else -1)
                await seek(session, session.position() + step)
    text, rows = panel(event.sender_id, chat_id, session_of(event.user, chat_id))
    await event.edit(text, buttons=rows)
