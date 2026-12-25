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
from pyrogram import raw
from pytgcalls import PyTgCalls
from pytgcalls.types import AudioQuality, ChatUpdate, MediaStream, StreamEnded
from pytgcalls.types.raw import VideoParameters

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import iptv
from TNTSelf.functions.youtube import yt_search

__NAME__ = "Voice Chat"
__INFO__ = {
    "Help": "To Play Music And Video In Voice Chats ( YouTube, Links, Telegram Media )!",
    "Commands": {
        "{CMD}Play <query/link/reply>": {"Help": "To Play Media ( Videos And Video Links Play With Picture, A Search Plays Audio )"},
        "{CMD}VPlay <query/link/reply>": {"Help": "To Play With Video ( Also Photos, Gifs And Stickers )"},
        "{CMD}APlay <query/link/reply>": {"Help": "To Play Only The Sound"},
        "{CMD}PlayForce <query/link/reply>": {"Help": "To Play Right Now And Keep The Queue ( Also VPlayForce, APlayForce )"},
        "{CMD}Video <on/off>": {"Help": "To Turn The Picture Of The Current Item On Or Off"},
        "{CMD}VQuality <360/480/720>": {"Help": "To Set The Video Quality ( Lower Is Smoother )"},
        "{CMD}PlaySearch <query>": {"Help": "To Search YouTube And List The Results"},
        "{CMD}PlayPick <number>": {"Help": "To Play A Search Result ( Add V For Video: PlayPick 2 V )"},
        "{CMD}PlayLast <count>": {"Help": "To Queue The Last Media Of This Chat"},
        "{CMD}PlayFrom <@channel> <count>": {"Help": "To Queue The Last Media Of A Channel"},
        "{CMD}Player": {"Help": "To Get The Control Panel"},
        "{CMD}Skip <count>": {"Help": "To Skip To The Next Item"},
        "{CMD}Previous": {"Help": "To Play The Previous Item Again"},
        "{CMD}Jump <number>": {"Help": "To Jump To An Item Of The Queue"},
        "{CMD}Pause": {"Help": "To Pause"},
        "{CMD}Resume": {"Help": "To Resume"},
        "{CMD}Stop": {"Help": "To Stop And Leave The Voice Chat"},
        "{CMD}VcMute": {"Help": "To Mute The Player"},
        "{CMD}VcUnmute": {"Help": "To Unmute The Player"},
        "{CMD}Volume <1-200>": {"Help": "To Set The Volume"},
        "{CMD}Seek <mm:ss>": {"Help": "To Jump To A Time"},
        "{CMD}Forward <seconds>": {"Help": "To Go Forward"},
        "{CMD}Rewind <seconds>": {"Help": "To Go Back"},
        "{CMD}Replay": {"Help": "To Restart The Current Item"},
        "{CMD}Loop <off/one/all/number>": {"Help": "To Set The Repeat Mode"},
        "{CMD}Shuffle": {"Help": "To Shuffle The Queue"},
        "{CMD}AutoPlay <on/off>": {"Help": "To Keep Playing Similar Songs When The Queue Ends"},
        "{CMD}Queue": {"Help": "To See The Queue"},
        "{CMD}Now": {"Help": "To See The Current Item And Position"},
        "{CMD}History": {"Help": "To See The Recently Played Items"},
        "{CMD}RemoveQ <number>": {"Help": "To Remove An Item From The Queue"},
        "{CMD}MoveQ <from> <to>": {"Help": "To Move An Item In The Queue"},
        "{CMD}ClearQ": {"Help": "To Clear The Queue"},
        "{CMD}Effect <name/off>": {"Help": "To Set An Audio Effect ( No Name: List Them )"},
        "{CMD}Sleep <minutes>": {"Help": "To Stop After Some Minutes ( 0 Cancels )"},
        "{CMD}Grab": {"Help": "To Get The File Of The Current Item In The Chat"},
        "{CMD}VcTitle <text>": {"Help": "To Change The Voice Chat Title"},
        "{CMD}Fav": {"Help": "To Add The Current Item To Favorites"},
        "{CMD}FavList": {"Help": "To See Your Favorites"},
        "{CMD}FavPlay <number>": {"Help": "To Play A Favorite ( No Number: All )"},
        "{CMD}FavDel <number>": {"Help": "To Delete A Favorite"},
        "{CMD}PlSave <name>": {"Help": "To Save The Queue As A Playlist"},
        "{CMD}PlLoad <name>": {"Help": "To Load A Saved Playlist"},
        "{CMD}PlList": {"Help": "To List The Saved Playlists"},
        "{CMD}PlDel <name>": {"Help": "To Delete A Saved Playlist"},
        "{CMD}PlayPublic <on/off>": {"Help": "To Let Members Of This Group Use Play, Queue, Now And VoteSkip"},
        "{CMD}VoteSkip": {"Help": "To Vote For Skipping ( For Members )"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "nothing": "**{STR} Nothing Is Playing!**",
    "now": "**{STR} {} {} :** ( `{}` )\n\n`{}`\n\n**{STR} Requested By :** ( `{}` )\n**{STR} Queue :** ( `{}` )\n**{STR} Loop :** ( `{}` )\n**{STR} Volume :** ( `{}` )\n**{STR} Effect :** ( `{}` )\n**{STR} AutoPlay :** ( `{}` )",
    "cantplay": "**{STR} Could Not Play :** ( `{}` )\n\n`{}`",
    "memberlimit": "**{STR} You Already Have** ( `{}` ) **Items In The Queue!**",
    "full": "**{STR} The Queue Is Full!**",
    "added": "**{STR} Added To Queue** ( `#{}` ) **:** ( `{}` ) {}",
    "onlygroup": "**{STR} The Voice Chat Commands Only Work In Groups And Channels!**",
    "nomedia": "**{STR} No Playable Media Was Found!**",
    "cantmedia": "**{STR} This Media Can Not Be Played!** ( Animated .tgs Stickers Are Not Supported )",
    "usage": "**{STR} Reply To A Media Or Send A Name Or Link :** `.Play <query>`",
    "error": "**{STR} Error :** `{}`",
    "results": "**{STR} Search Results :**\n\n{}\n\n**{STR} Use** `.PlayPick <number>` **( Add** `V` **For Video )**",
    "badnumber": "**{STR} The Number Is Not Valid!**",
    "public": "**{STR} The Public Player For This Chat Has Been {}!**",
    "votes": "**{STR} Skip Votes :** ( `{}/{}` )",
    "skipping": "**{STR} Skipping . . .**",
    "queue": "**{STR} Now Playing :** ( `{}` )\n\n{}",
    "emptyqueue": "**{STR} The Queue Is Empty!**",
    "finished": "**{STR} The Queue Finished And I Left The Voice Chat!**",
    "paused": "**{STR} The Player Has Been Paused!**",
    "resumed": "**{STR} The Player Has Been Resumed!**",
    "stopped": "**{STR} Stopped And Left The Voice Chat!**",
    "muted": "**{STR} The Player Has Been Muted!**",
    "unmuted": "**{STR} The Player Has Been Unmuted!**",
    "volume": "**{STR} The Volume Is :** ( `{}` )",
    "noseek": "**{STR} Can Not Seek In This Item!**",
    "loop": "**{STR} The Loop Mode Was Set To** ( `{}` )",
    "shuffled": "**{STR} The Queue Has Been Shuffled!** ( `{}` )",
    "removed": "**{STR} Removed From Queue :** ( `{}` )",
    "moved": "**{STR} Moved To** ( `#{}` ) **:** ( `{}` )",
    "cleared": "**{STR} The Queue Has Been Cleared!**",
    "effects": "**{STR} The Effects :**\n\n{} `off`",
    "effect": "**{STR} The Effect Was Set To** ( `{}` )",
    "speednote": "\n**{STR} The Speed Effects Only Work On Audio!**",
    "sleep": "**{STR} The Sleep Timer Was Set To** ( `{}` )",
    "plsaved": "**{STR} The Playlist** ( `{}` ) **Has Been Saved With** ( `{}` ) **Items!**",
    "plnotfound": "**{STR} The Playlist Is Not Found!**",
    "plempty": "**{STR} There Is No Saved Playlist!**",
    "pllist": "**{STR} The Playlists :**\n\n{}",
    "pldel": "**{STR} The Playlist** ( `{}` ) **Has Been Deleted!**",
    "quality": "**{STR} The Video Quality Was Set To** ( `{}p` )",
    "novideo": "**{STR} This Item Has No Picture!**",
    "noaudio": "**{STR} This Item Has No Sound, The Picture Can Not Be Turned Off!**",
    "video": "**{STR} The Video Has Been {}!**",
    "noprevious": "**{STR} There Is No Previous Item!**",
    "history": "**{STR} Recently Played :**\n\n{}",
    "autoplay": "**{STR} The AutoPlay For This Chat Has Been {}!**",
    "nograb": "**{STR} A Live Stream Can Not Be Sent!**",
    "vctitle": "**{STR} The Voice Chat Title Was Set To** ( `{}` )",
    "nocall": "**{STR} The Voice Chat Is Not Found In This Chat!**",
    "favadd": "**{STR} Added To Favorites :** ( `{}` )",
    "favexists": "**{STR} This Item Is Already In Favorites!**",
    "favfull": "**{STR} The Favorites Limit Is** ( `{}` )",
    "favempty": "**{STR} Your Favorites List Is Empty!**",
    "favlist": "**{STR} Your Favorites :**\n\n{}",
    "favdel": "**{STR} Removed From Favorites :** ( `{}` )",
}

PLAYLIST_KEY = "VC_PLAYLISTS"
FAV_KEY = "VC_FAVS"
QUALITY_KEY = "VC_QUALITY"
AUTOPLAY_KEY = "VC_AUTOPLAY"
QUALITIES = {"360": (640, 360, 24), "480": (854, 480, 24), "720": (1280, 720, 30), "1080": (1920, 1080, 30)}
MAX_HISTORY = 20
MAX_FAVS = 50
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
HISTORY = {}  # (user_id, chat_id) -> played items, newest last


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
        self.skip_history = False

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
def tr(key, *args):
    return client.getstrings(STRINGS)[key].format(*args)


def state(enabled):
    return client.STRINGS["On"] if enabled else client.STRINGS["Off"]


def quality(app):
    value = str(app.DB.get_key(QUALITY_KEY) or "480")
    return value if value in QUALITIES else "480"


def saved(item):
    """A copy of an item without runtime data, safe to store or replay."""
    return {key: value for key, value in item.items() if not key.startswith("_") and not key.startswith("by")}


def numbered(items):
    return "\n".join(f"**{number} -** `{item['title']}` ( `{clock(item['duration'])}` )"
                     for number, item in enumerate(items, 1))


def autoplay_on(app, chat_id):
    return chat_id in (app.DB.get_key(AUTOPLAY_KEY) or [])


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
    height = quality(app)
    fmt = f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best" if video else "bestaudio/best"
    # H.264 is far cheaper to decode live than VP9 or AV1.
    sort = {"format_sort": [f"res:{height}", "vcodec:h264"]} if video else {}
    last = None
    for clients in CLIENT_SETS:
        try:
            options = ydl_options(app, clients, format=fmt, **sort)
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=False)
            if info.get("is_live"):
                options["format"] = f"best[height<={height}]/best"
                with yt_dlp.YoutubeDL(options) as ydl:
                    info = ydl.extract_info(url, download=False)
                return info["url"], info, True
            if (info.get("duration") or 0) > MAX_DURATION:
                raise ValueError("Media Is Longer Than 3 Hours.")
            options.update(outtmpl=f"{folder}yt_{random.randint(0, 10**9)}.%(ext)s",
                           merge_output_format="mkv", max_filesize=client.MAX_SIZE)
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=True)
            done = info.get("requested_downloads") or []
            path = done[0].get("filepath") if done else None
            if not path or not os.path.isfile(path):
                raise ValueError("Download Failed Or The File Is Too Large.")
            return path, info, False
        except ValueError:
            raise
        except Exception as error:
            last = error
    raise RuntimeError(str(last)[:300])


async def has_stream(path, kind):
    """kind: "a" for audio, "V" for real video (cover art does not count)."""
    process = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=index", "-of", "csv=p=0", path,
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
            raise ValueError("The Telegram Message No Longer Has Media.")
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
            raise ValueError("Download Failed.")
    elif item["kind"] == "tv":
        path, headers, picture = await iptv.working_source(item["sources"])
        item["_live"], item["video"] = True, picture
    else:
        path = item["ref"]
    extension = os.path.splitext(urlparse(str(path)).path)[1].lower()
    item["_image"] = item["video"] and extension in IMAGE_EXT
    if item["_image"] and os.path.isfile(path) and extension != ".png":
        path = await asyncio.to_thread(to_png, path)
    item["_headers"] = headers
    item["_audio"] = True if item.get("_live") else await has_stream(path, "a")
    if item.get("_live") or item["_image"]:
        item["_hasvideo"] = True
    else:
        item["_hasvideo"] = await has_stream(path, "V")
    if item["video"] and not item["_hasvideo"]:
        item["video"] = False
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
    # REQUIRED: fail loudly instead of silently dropping the picture.
    stream = MediaStream(
        item["_path"],
        AudioQuality.HIGH,
        VideoParameters(*QUALITIES[item.get("quality") or quality(session.app)]),
        video_flags=MediaStream.Flags.REQUIRED if item["video"] else MediaStream.Flags.IGNORE,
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
        return tr("nothing")
    total = item["duration"]
    position = session.position()
    if item.get("_live"):
        bar = "LIVE"
    elif total:
        filled = min(14, int(position * 15 / total))
        bar = f"{clock(position)} {'━' * filled}●{'─' * (14 - filled)} {clock(total)}"
    else:
        bar = clock(position)
    kind = f"Video {item.get('quality') or quality(session.app)}p" if item["video"] else "Audio"
    return tr(
        "now", "Paused" if session.paused else "Playing", kind, item["title"], bar,
        item.get("by") or "Owner", len(session.queue), session.loop, session.volume,
        session.effect or "off", state(autoplay_on(session.app, session.chat_id)),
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
            elif previous["kind"] == "tv" and not session.queue and time.time() - session.started > 60:
                # A live channel that dropped after running for a while is reconnected.
                previous.pop("_path", None)
                again = True
        if not again and previous:
            if session.loop == "all":
                session.queue.append(dict(previous))
                session.queue[-1].pop("_path", None)
            if not session.skip_history:
                history = HISTORY.setdefault((session.app.me.id, session.chat_id), [])
                history.append(saved(previous))
                del history[:-MAX_HISTORY]
            remove_file(previous)
        session.skip_history = False
        session.votes.clear()
        item = previous if again else (session.queue.pop(0) if session.queue else None)
        if not item and previous and autoplay_on(session.app, session.chat_id):
            item = await similar(session, previous)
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
                await announce(session, tr("cantplay", item["title"], f"{type(error).__name__}: {str(error)[:300]}"))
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


async def similar(session, previous):
    """AutoPlay: a YouTube result related to the last title that was not played yet."""
    history = HISTORY.get((session.app.me.id, session.chat_id)) or []
    played = {item["title"].lower() for item in history}
    played.add(previous["title"].lower())
    try:
        entries = await search(session.app, previous["title"], 10)
    except Exception as error:
        client.LOGS.debug("AutoPlay search failed: %s", error)
        return None
    fresh = [entry for entry in entries
             if clean(entry.get("title")).lower() not in played and (entry.get("duration") or 0) <= 900]
    return entry_item(random.choice(fresh), previous["video"]) if fresh else None


async def set_video(session, enabled):
    """Switch the picture of the current item. Returns an error key or None."""
    async with session.lock:
        item = session.current
        if not item or session.dead:
            return "nothing"
        position = session.position()
        if not enabled:
            if not item.get("_audio", True):
                return "noaudio"
            item["video"] = False
        elif item.get("_hasvideo"):
            item["video"] = True
        elif item["kind"] == "yt":
            # Only the sound was downloaded: fetch again with the picture.
            fresh = {key: value for key, value in item.items() if not key.startswith("_")}
            fresh["video"] = True
            await resolve(session, fresh)
            if not fresh["video"]:
                remove_file(fresh)
                return "novideo"
            remove_file(item)
            item.clear()
            item.update(fresh)
        else:
            return "novideo"
        await start_stream(session, position)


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
            return await say(event, tr("memberlimit", MEMBER_LIMIT))
    items = items[:MAX_QUEUE - len(session.queue)]
    if not items:
        return await say(event, tr("full"))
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
    await status.edit(tr("added", number, items[0]["title"], extra))


# ------------------------------------------------------------------ building items
def media_item(message, video=None):
    """Queue item for a Telegram message, or None if it can't be played.

    video: True or False to force it, None to show the picture when there is one.
    """
    if not message or not message.media:
        return None
    kind = message.media.value
    media = getattr(message, kind, None)
    if kind not in ("audio", "voice", "video", "video_note", "animation", "document", "photo", "sticker"):
        return None
    name = getattr(media, "file_name", None)
    silent = kind in ("photo", "sticker", "animation")
    picture = kind in ("video", "video_note")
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
            silent = True
        elif mime.startswith("video/") or extension in VIDEO_EXT:
            picture = True
        else:
            return None
    if silent:
        if video is False:
            return None
        video = True
    elif video is None:
        video = picture
    if (getattr(media, "file_size", 0) or 0) > client.MAX_SIZE:
        return None
    title = getattr(media, "title", None) or name or getattr(message, "caption", None) or kind.replace("_", " ").title()
    if getattr(media, "performer", None):
        title = f"{media.performer} - {title}"
    return make_item("tg", message.chat.id, title, getattr(media, "duration", 0), video, msg_id=message.id)


def entry_item(entry, video):
    url = entry.get("url") or ""
    if not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={entry['id']}"
    return make_item("yt", url, entry.get("title") or entry.get("id"), entry.get("duration"), video)


async def search(app, query, limit):
    entries, status = await asyncio.to_thread(yt_search, query, limit, app.PATH + "youtube-cookies.txt")
    if not entries:
        raise ValueError("No Results." if status == "NoResults" else "YouTube Search Failed.")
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
            raise ValueError("Members Can't Use Telegram Links.")
        private, chat, msg_id = link.groups()
        chat = int(f"-100{chat}") if private else chat
        item = media_item(await app.get_messages(chat, ids=int(msg_id)), video)
        if not item:
            raise ValueError("That Message Has No Playable Media.")
        return [item]
    if re.match(r"^https?://\S+$", text):
        host = (urlparse(text).hostname or "").lower()
        youtube = host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com")
        if youtube:
            if owner and ("list=" in text or "/playlist" in text):
                entries = await asyncio.to_thread(playlist_entries, app, text)
                if entries:
                    return [entry_item(entry, video is not False) for entry in entries]
            return [make_item("yt", text, "YouTube", 0, video is not False)]
        if not owner:
            raise ValueError("Members Can Only Use YouTube Links.")
        path = urlparse(text).path
        extension = os.path.splitext(path)[1].lower()
        if extension in AUDIO_EXT + VIDEO_EXT + IMAGE_EXT:
            name = unquote(os.path.basename(path))
            picture = extension in IMAGE_EXT or (video is not False and extension not in AUDIO_EXT)
            return [make_item("url", text, name, 0, picture)]
        return [make_item("yt", text, host, 0, video is not False)]
    # A plain search is a music request unless VPlay was used.
    return [entry_item((await search(app, text, 1))[0], bool(video))]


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
    await event.edit(tr("onlygroup"))
    return True


async def active(event):
    session = session_of(event.client, event.chat_id)
    if not session or not session.current:
        await say(event, tr("nothing"))
        return None
    return session


async def queue_from(event, chat, count):
    status = await event.edit(client.STRINGS["wait"])
    items = []
    async for message in event.client.get_chat_history(chat, limit=500):
        if message.media and message.media.value in ("audio", "voice", "video", "video_note", "document"):
            item = media_item(message)
            if item:
                items.append(item)
        if len(items) >= max(1, min(count, 30)):
            break
    if not items:
        return await status.edit(tr("nomedia"))
    await enqueue(event, items[::-1], status=status)


@client.Command(command=r"((?:V|A)?Play)(Force)?(?:\s+([\s\S]+))?", onlysudo=False, allowedits=False)
async def play(event):
    if event.chat_id >= 0:
        if is_owner(event):
            await need_group(event)
        return
    if not allowed(event):
        return
    video = {"vplay": True, "aplay": False}.get(event.pattern_match.group(1).lower())
    force = bool(event.pattern_match.group(2)) and is_owner(event)
    text = (event.pattern_match.group(3) or "").strip()
    try:
        if text:
            status = await say(event, client.STRINGS["wait"])
            items = await items_from_text(event, text, video)
        elif event.is_reply and event.reply_message:
            item = media_item(event.reply_message, video)
            if not item:
                return await say(event, tr("cantmedia"))
            status, items = await say(event, client.STRINGS["wait"]), [item]
        else:
            return await say(event, tr("usage"))
        await enqueue(event, requester(event, items), force=force, status=status)
    except Exception as error:
        client.LOGS.warning("Voice chat request failed: %s", error)
        await say(event, tr("error", str(error)[:300]))


@client.Command(command=r"PlaySearch\s+([\s\S]+)")
async def play_search(event):
    if await need_group(event):
        return
    await event.edit(client.STRINGS["wait"])
    try:
        entries = await search(event.client, event.pattern_match.group(1).strip(), 10)
    except ValueError as error:
        return await event.edit(tr("error", error))
    SEARCHES[(event.client.me.id, event.chat_id)] = entries
    lines = [f"**{number} -** `{clean(entry.get('title'))}` ( `{clock(entry.get('duration'))}` )"
             for number, entry in enumerate(entries, 1)]
    await event.edit(tr("results", "\n".join(lines)))


@client.Command(command=r"PlayPick\s+(\d+)(\s+v)?")
async def play_pick(event):
    if await need_group(event):
        return
    entries = SEARCHES.get((event.client.me.id, event.chat_id)) or []
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(entries):
        return await event.edit(tr("badnumber"))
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
        await event.edit(tr("error", str(error)[:300]))


@client.Command(command=r"PlayPublic\s+(on|off)")
async def play_public(event):
    if await need_group(event):
        return
    enabled = event.pattern_match.group(1).lower() == "on"
    chats = [chat for chat in event.client.DB.get_key(PUBLIC_KEY) or [] if chat != event.chat_id]
    if enabled:
        chats.append(event.chat_id)
    event.client.DB.set_key(PUBLIC_KEY, chats)
    await event.edit(tr("public", state(enabled)))


@client.Command(command=r"VoteSkip", onlysudo=False, allowedits=False)
async def vote_skip(event):
    if not allowed(event):
        return
    session = await active(event)
    if not session:
        return
    session.votes.add(event.sender_id)
    if len(session.votes) < VOTES_NEEDED and not is_owner(event):
        return await say(event, tr("votes", len(session.votes), VOTES_NEEDED))
    await say(event, tr("skipping"))
    await advance(session, force=True)


@client.Command(command=r"Queue", onlysudo=False, allowedits=False)
async def show_queue(event):
    if not allowed(event):
        return
    session = await active(event)
    if not session:
        return
    listing = numbered(session.queue[:20]) if session.queue else tr("emptyqueue")
    if len(session.queue) > 20:
        listing += f"\n... +{len(session.queue) - 20}"
    await say(event, tr("queue", session.current["title"], listing))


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
    if not session.queue and session.loop != "all" and not autoplay_on(event.client, event.chat_id):
        await destroy(session)
        return await status.edit(tr("finished"))
    await advance(session, force=True, status=status)


@client.Command(command=r"(Pause|Resume)")
async def pause_resume(event):
    session = await active(event)
    if not session:
        return
    pause = event.pattern_match.group(1).lower() == "pause"
    await toggle_pause(session, pause)
    await event.edit(tr("paused" if pause else "resumed"))


@client.Command(command=r"Stop")
async def stop(event):
    session = session_of(event.client, event.chat_id)
    if not session:
        return await event.edit(tr("nothing"))
    await destroy(session)
    await event.edit(tr("stopped"))


@client.Command(command=r"(VcMute|VcUnmute)")
async def mute(event):
    session = await active(event)
    if not session:
        return
    muted = event.pattern_match.group(1).lower() == "vcmute"
    calls = await get_calls(event.client)
    await (calls.mute if muted else calls.unmute)(event.chat_id)
    session.muted = muted
    await event.edit(tr("muted" if muted else "unmuted"))


@client.Command(command=r"Volume(?:\s+(\d+))?")
async def volume(event):
    session = await active(event)
    if not session:
        return
    if event.pattern_match.group(1):
        await set_volume(session, int(event.pattern_match.group(1)))
    await event.edit(tr("volume", session.volume))


@client.Command(command=r"Seek\s+([\d:]+)")
async def seek_to(event):
    session = await active(event)
    if not session:
        return
    seconds = parse_time(event.pattern_match.group(1))
    if seconds is None or not await seek(session, seconds):
        return await event.edit(tr("noseek"))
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
        return await event.edit(tr("noseek"))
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
    await event.edit(tr("loop", mode))


@client.Command(command=r"Shuffle")
async def shuffle(event):
    session = await active(event)
    if session:
        random.shuffle(session.queue)
        await event.edit(tr("shuffled", len(session.queue)))


@client.Command(command=r"RemoveQ\s+(\d+)")
async def remove_queue(event):
    session = await active(event)
    if not session:
        return
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(session.queue):
        return await event.edit(tr("badnumber"))
    item = session.queue.pop(number - 1)
    await event.edit(tr("removed", item["title"]))


@client.Command(command=r"MoveQ\s+(\d+)\s+(\d+)")
async def move_queue(event):
    session = await active(event)
    if not session:
        return
    source, target = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if not (1 <= source <= len(session.queue) and 1 <= target <= len(session.queue)):
        return await event.edit(tr("badnumber"))
    item = session.queue.pop(source - 1)
    session.queue.insert(target - 1, item)
    await event.edit(tr("moved", target, item["title"]))


@client.Command(command=r"ClearQ")
async def clear_queue(event):
    session = await active(event)
    if session:
        session.queue.clear()
        await event.edit(tr("cleared"))


@client.Command(command=r"Effect(?:\s+(\w+))?")
async def effect(event):
    name = (event.pattern_match.group(1) or "").lower()
    if name != "off" and name not in EFFECTS:
        names = " ".join(f"`{key}`" for key in EFFECTS)
        return await event.edit(tr("effects", names))
    session = await active(event)
    if not session:
        return
    position = session.position()
    session.effect = None if name == "off" else name
    await restart(session, position)
    note = ""
    if session.effect and session.current and session.current["video"] and EFFECTS[session.effect][1] != 1.0:
        note = tr("speednote")
    await event.edit(tr("effect", name) + note)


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
    await event.edit(tr("sleep", f"{minutes} Minutes" if minutes else "Off"))


# ------------------------------------------------------------------ saved playlists
@client.Command(command=r"PlSave\s+(\S+)")
async def playlist_save(event):
    session = await active(event)
    if not session:
        return
    name = event.pattern_match.group(1).lower()
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    playlists[name] = [saved(item) for item in [session.current] + session.queue]
    event.client.DB.set_key(PLAYLIST_KEY, playlists)
    await event.edit(tr("plsaved", name, len(playlists[name])))


@client.Command(command=r"PlLoad\s+(\S+)")
async def playlist_load(event):
    if await need_group(event):
        return
    items = (event.client.DB.get_key(PLAYLIST_KEY) or {}).get(event.pattern_match.group(1).lower())
    if not items:
        return await event.edit(tr("plnotfound"))
    await enqueue(event, [dict(item) for item in items])


@client.Command(command=r"PlList")
async def playlist_list(event):
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    if not playlists:
        return await event.edit(tr("plempty"))
    listing = "\n".join(f"**{client.STR} -** `{name}` ( `{len(items)}` )" for name, items in playlists.items())
    await event.edit(tr("pllist", listing))


@client.Command(command=r"PlDel\s+(\S+)")
async def playlist_delete(event):
    playlists = event.client.DB.get_key(PLAYLIST_KEY) or {}
    name = event.pattern_match.group(1).lower()
    if playlists.pop(name, None) is None:
        return await event.edit(tr("plnotfound"))
    event.client.DB.set_key(PLAYLIST_KEY, playlists)
    await event.edit(tr("pldel", name))


# ------------------------------------------------------------------ video, history, favorites
@client.Command(command=r"Video\s+(on|off)")
async def video_switch(event):
    session = await active(event)
    if not session:
        return
    enabled = event.pattern_match.group(1).lower() == "on"
    await event.edit(client.STRINGS["wait"])
    try:
        failed = await set_video(session, enabled)
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    await event.edit(tr(failed) if failed else tr("video", state(enabled)))


@client.Command(command=r"VQuality(?:\s+(360|480|720))?")
async def video_quality(event):
    value = event.pattern_match.group(1)
    if value:
        event.client.DB.set_key(QUALITY_KEY, value)
        session = session_of(event.client, event.chat_id)
        if session and session.current and session.current["video"]:
            session.current.pop("quality", None)
            await restart(session, session.position())
    await event.edit(tr("quality", quality(event.client)))


@client.Command(command=r"AutoPlay\s+(on|off)")
async def autoplay(event):
    if await need_group(event):
        return
    enabled = event.pattern_match.group(1).lower() == "on"
    chats = [chat for chat in event.client.DB.get_key(AUTOPLAY_KEY) or [] if chat != event.chat_id]
    if enabled:
        chats.append(event.chat_id)
    event.client.DB.set_key(AUTOPLAY_KEY, chats)
    await event.edit(tr("autoplay", state(enabled)))


@client.Command(command=r"Previous")
async def previous_item(event):
    if await need_group(event):
        return
    history = HISTORY.get((event.client.me.id, event.chat_id))
    if not history:
        return await event.edit(tr("noprevious"))
    session = session_of(event.client, event.chat_id, create=True)
    item = history.pop()
    if session.current:
        session.queue.insert(0, saved(session.current))
        session.skip_history = True
    session.queue.insert(0, item)
    status = await event.edit(client.STRINGS["wait"])
    await advance(session, force=True, status=status)


@client.Command(command=r"Jump\s+(\d+)")
async def jump_queue(event):
    session = await active(event)
    if not session:
        return
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(session.queue):
        return await event.edit(tr("badnumber"))
    del session.queue[:number - 1]
    status = await event.edit(client.STRINGS["wait"])
    await advance(session, force=True, status=status)


@client.Command(command=r"History")
async def show_history(event):
    history = HISTORY.get((event.client.me.id, event.chat_id))
    if not history:
        return await event.edit(tr("noprevious"))
    await event.edit(tr("history", numbered(history[::-1])))


@client.Command(command=r"Grab")
async def grab(event):
    session = await active(event)
    if not session:
        return
    item = session.current
    if item.get("_live") or not item.get("_path") or not os.path.isfile(item["_path"]):
        return await event.edit(tr("nograb"))
    await event.edit(client.STRINGS["wait"])
    app, path = event.client, item["_path"]
    if item.get("_image"):
        send = app.send_photo
    elif item.get("_hasvideo"):
        send = app.send_video
    else:
        send = app.send_audio
    try:
        await send(event.chat_id, path, caption=f"**{client.STR} {item['title']}**")
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    await event.delete()


@client.Command(command=r"VcTitle\s+([\s\S]+)")
async def vc_title(event):
    if await need_group(event):
        return
    title = event.pattern_match.group(1).strip()[:64]
    app = event.client
    try:
        peer = await app.resolve_peer(event.chat_id)
        if isinstance(peer, raw.types.InputPeerChannel):
            full = await app.invoke(raw.functions.channels.GetFullChannel(channel=peer))
        else:
            full = await app.invoke(raw.functions.messages.GetFullChat(chat_id=peer.chat_id))
        if not full.full_chat.call:
            return await event.edit(tr("nocall"))
        await app.invoke(raw.functions.phone.EditGroupCallTitle(call=full.full_chat.call, title=title))
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    await event.edit(tr("vctitle", title))


@client.Command(command=r"Fav")
async def fav_add(event):
    session = await active(event)
    if not session:
        return
    favorites = event.client.DB.get_key(FAV_KEY) or []
    item = saved(session.current)
    if any(fav["kind"] == item["kind"] and fav["ref"] == item["ref"] and fav.get("msg_id") == item.get("msg_id")
           for fav in favorites):
        return await event.edit(tr("favexists"))
    if len(favorites) >= MAX_FAVS:
        return await event.edit(tr("favfull", MAX_FAVS))
    favorites.append(item)
    event.client.DB.set_key(FAV_KEY, favorites)
    await event.edit(tr("favadd", item["title"]))


@client.Command(command=r"FavList")
async def fav_list(event):
    favorites = event.client.DB.get_key(FAV_KEY) or []
    if not favorites:
        return await event.edit(tr("favempty"))
    await event.edit(tr("favlist", numbered(favorites)))


@client.Command(command=r"FavPlay(?:\s+(\d+))?")
async def fav_play(event):
    if await need_group(event):
        return
    favorites = event.client.DB.get_key(FAV_KEY) or []
    if not favorites:
        return await event.edit(tr("favempty"))
    number = event.pattern_match.group(1)
    if number:
        if not 1 <= int(number) <= len(favorites):
            return await event.edit(tr("badnumber"))
        favorites = [favorites[int(number) - 1]]
    await enqueue(event, [dict(item) for item in favorites])


@client.Command(command=r"FavDel\s+(\d+)")
async def fav_delete(event):
    favorites = event.client.DB.get_key(FAV_KEY) or []
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(favorites):
        return await event.edit(tr("badnumber"))
    item = favorites.pop(number - 1)
    event.client.DB.set_key(FAV_KEY, favorites)
    await event.edit(tr("favdel", item["title"]))


# ------------------------------------------------------------------ control panel
def panel(user_id, chat_id, session):
    def button(label, action):
        return Button.inline(label, data=f"TP:{user_id}:VC:{action}:{chat_id}")

    if not session or not session.current:
        return tr("nothing"), [[button("🔄 Refresh", "ref")]]
    rows = [
        [button("⏮ Previous", "prev"), button("▶️ Resume" if session.paused else "⏸ Pause", "pause"),
         button("Next ⏭", "skip")],
        [button("⏪ 30s", "b30"), button("◀️ 10s", "b10"), button("10s ▶️", "f10"), button("30s ⏩", "f30")],
        [button("🔉 Vol -", "vd"), button("🔊 Unmute" if session.muted else "🔇 Mute", "mute"), button("Vol + 🔊", "vu")],
        [button(f"🎬 Video {state(session.current['video'])}", "video")],
        [button(f"🔁 Loop : {session.loop}", "loop"), button("🔀 Shuffle", "shuf"), button("🔂 Replay", "replay")],
        [button("🔄 Refresh", "ref"), button("⏹ Stop", "stop")],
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
        elif action in ("skip", "replay", "b10", "b30", "f10", "f30", "video", "prev"):
            await event.answer("Please Wait . . .")
            if action == "video":
                try:
                    await set_video(session, not session.current["video"])
                except Exception as error:
                    client.LOGS.warning("Voice chat video switch failed: %s", error)
            elif action == "prev":
                history = HISTORY.get((event.user.me.id, chat_id))
                if history:
                    item = history.pop()
                    session.queue[:0] = [item, saved(session.current)]
                    session.skip_history = True
                    await advance(session, force=True)
            elif action == "skip":
                await advance(session, force=True)
            elif action == "replay":
                await restart(session, 0)
            else:
                step = int(action[1:]) * (1 if action[0] == "f" else -1)
                await seek(session, session.position() + step)
    text, rows = panel(event.sender_id, chat_id, session_of(event.user, chat_id))
    await event.edit(text, buttons=rows)
