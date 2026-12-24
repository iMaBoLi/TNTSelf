import asyncio
import os
import re
import secrets
from datetime import datetime
from urllib.parse import urlparse

import aiohttp
import yt_dlp

from TNTSelf import client
from TNTSelf import tl as types
from TNTSelf.compat import Button

__NAME__ = "X Download"
__INFO__ = {
    "Help": "To Download X (Twitter) And Facebook Posts With Full Information And A Glass Button Panel For Video Quality, Audio, Photos And More!",
    "Commands": {
        "{CMD}XDown <Link>": {
            "Help": "To Open The Download Panel: Best Video, Quality Buttons, Audio, Photos, Everything, Post Info And Author Photo",
            "Input": {"<Link>": "Link Of X / Twitter Post Or Facebook Video / Reel / Post"},
            "Reply": ["Text (Link)"],
            "Note": "Facebook Posts Are Supported For Public Videos And Reels. Without Link Reply To A Message That Has The Link."
        },
        "{CMD}XAll <Link>": {"Help": "To Download Everything Of The Post Directly (All Photos And Videos) With Full Info Caption"},
        "{CMD}XInfo <Link>": {"Help": "To Get Full Info Of The Post: Author, Text, Date, Likes, Reposts, Replies, Views, Bookmarks, Quote, Poll And Media List"},
        "{CMD}XText <Link>": {"Help": "To Get Only The Text Of The Post (Copy Friendly)"},
        "{CMD}XAudio <Link>": {"Help": "To Download The Audio Of The Post Video As MP3"},
        "{CMD}XPhotos <Link>": {"Help": "To Download All Photos Of The Post In Original Quality"},
        "{CMD}XUser <Username>": {"Help": "To Get Profile Info Of An X Account With Avatar And Banner", "Input": {"<Username>": "X Username With Or Without @"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "wait": "**{STR} Getting The Post Information . . .**",
    "nolink": "**{STR} Send An X / Twitter Or Facebook Link Or Reply To A Message That Has One!**",
    "error": "**{STR} Could Not Get The Post:**\n\n`{}`",
    "failed": "**{STR} The Download Failed:**\n\n`{}`",
    "nomedia": "**{STR} This Post Has No** ( `{}` )**!**",
    "panel": "**{STR} X Download Panel**\n\n{}\n\n**{STR} Media:** ( `{}` )  **Caption:** ( `{}` )  **File:** ( `{}` )\n\n**{STR} Choose What To Download:**",
    "expired": "This Request Has Expired.",
    "cancel": "**{STR} The Download Request Was Cancelled!**",
    "working": "⏳ Working...",
}

X_LINK = re.compile(r"https?://(?:www\.|mobile\.|m\.)?(?:twitter\.com|x\.com|fxtwitter\.com|vxtwitter\.com|fixupx\.com|fixvx\.com)/(\w+)/status(?:es)?/(\d+)", re.I)
FB_LINK = re.compile(r"https?://(?:[\w-]+\.)?(?:facebook\.com|fb\.watch|fb\.com)/\S+", re.I)
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
KEY = "XPOST_JOBS"
MAX_ALBUM = 10
CAPTION_LIMIT = 1000


def clean(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", str(text or ""))


def num(value):
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "-"


def clip(text, limit):
    text = str(text or "").strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def human_time(seconds):
    seconds = int(seconds or 0)
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def human_date(value):
    try:
        return datetime.strptime(value, "%a %b %d %H:%M:%S %z %Y").strftime("%Y-%m-%d %H:%M UTC")
    except (TypeError, ValueError):
        pass
    value = str(value or "")
    if re.fullmatch(r"\d{8}", value):
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return value or "-"


def workdir(user):
    base = getattr(user, "PATH", None) or "/tmp/"
    folder = base.rstrip("/") + "/xpost/"
    os.makedirs(folder, exist_ok=True)
    return folder


def cleanup(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


async def get_json(url):
    async with aiohttp.ClientSession(headers=HEADERS, timeout=aiohttp.ClientTimeout(total=25)) as session:
        async with session.get(url) as resp:
            if resp.status == 404:
                return None
            if resp.status != 200:
                raise RuntimeError(f"Service Answered HTTP {resp.status}")
            return await resp.json(content_type=None)


async def http_download(url, path):
    async with aiohttp.ClientSession(headers=HEADERS, timeout=aiohttp.ClientTimeout(total=900)) as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status}")
            with open(path, "wb") as handle:
                async for chunk in resp.content.iter_chunked(1 << 16):
                    handle.write(chunk)
    return path


def ytdl_download(url, base, fmt, audio=False):
    opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "retries": 5, "socket_timeout": 30,
            "format": fmt, "outtmpl": base + ".%(ext)s", "geo_bypass": True}
    if audio:
        opts["postprocessors"] = [{"type": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
    else:
        opts["merge_output_format"] = "mp4"
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    folder, prefix = os.path.split(base)
    for name in sorted(os.listdir(folder)):
        if name.startswith(prefix):
            return os.path.join(folder, name)
    raise RuntimeError("Output File Not Found")


def ytdl_info(url):
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 30}) as ydl:
        return ydl.extract_info(url, download=False)


def heights_of(info):
    found = {f.get("height") for f in (info or {}).get("formats", []) if f.get("height") and f.get("vcodec") not in (None, "none")}
    return sorted((h for h in found if h >= 144), reverse=True)[:4]


# ---------------------------------------------------------------- post normalisation

def normalize_x(tweet):
    author = tweet.get("author") or {}
    media_data = tweet.get("media") or {}
    items = list(media_data.get("all") or [])
    if not items:
        items = list(media_data.get("photos") or []) + list(media_data.get("videos") or [])
    media = []
    for item in items:
        kind = item.get("type") or "photo"
        if kind == "gif":
            kind = "video"
        if not item.get("url"):
            continue
        media.append({"type": kind, "url": item["url"], "thumb": item.get("thumbnail_url"), "w": item.get("width"),
                      "h": item.get("height"), "duration": item.get("duration")})
    quote = tweet.get("quote") or {}
    poll = tweet.get("poll") or {}
    return {
        "src": "x", "id": str(tweet.get("id") or ""), "url": tweet.get("url") or "",
        "name": author.get("name") or "", "handle": author.get("screen_name") or "", "avatar": author.get("avatar_url"),
        "verified": bool((author.get("verification") or {}).get("verified")) if isinstance(author.get("verification"), dict) else False,
        "text": tweet.get("text") or "", "date": human_date(tweet.get("created_at")), "lang": tweet.get("lang") or "",
        "stats": {"Likes": tweet.get("likes"), "Reposts": tweet.get("retweets"), "Replies": tweet.get("replies"),
                  "Views": tweet.get("views"), "Bookmarks": tweet.get("bookmarks"), "Quotes": tweet.get("quotes")},
        "media": media, "heights": [],
        "quote": {"handle": (quote.get("author") or {}).get("screen_name") or "", "text": quote.get("text") or ""} if quote else None,
        "poll": [(c.get("label"), c.get("count")) for c in poll.get("choices", [])] if poll else [],
        "replying_to": tweet.get("replying_to") or "",
    }


def normalize_fb(info, link):
    thumb = info.get("thumbnail")
    return {
        "src": "fb", "id": str(info.get("id") or ""), "url": info.get("webpage_url") or link,
        "name": info.get("uploader") or info.get("channel") or "", "handle": str(info.get("uploader_id") or ""), "avatar": None,
        "verified": False, "text": info.get("description") or info.get("title") or "", "date": human_date(info.get("upload_date")),
        "lang": "", "stats": {"Likes": info.get("like_count"), "Reposts": info.get("repost_count"), "Replies": info.get("comment_count"),
                              "Views": info.get("view_count"), "Bookmarks": None, "Quotes": None},
        "media": [{"type": "video", "url": None, "thumb": thumb, "w": info.get("width"), "h": info.get("height"),
                   "duration": info.get("duration")}],
        "heights": heights_of(info), "quote": None, "poll": [], "replying_to": "",
    }


async def get_post(link):
    match = X_LINK.search(link)
    if match:
        data = await get_json(f"https://api.fxtwitter.com/{match.group(1)}/status/{match.group(2)}")
        tweet = (data or {}).get("tweet")
        if not tweet:
            raise ValueError("The Post Was Not Found, Is Private Or Was Deleted")
        post = normalize_x(tweet)
        post["link"] = f"https://x.com/{match.group(1)}/status/{match.group(2)}"
        if any(m["type"] == "video" for m in post["media"]):
            try:
                post["heights"] = heights_of(await asyncio.to_thread(ytdl_info, post["link"]))
            except Exception:
                post["heights"] = []
        return post
    match = FB_LINK.search(link)
    if match:
        url = match.group(0).rstrip(").,")
        info = await asyncio.to_thread(ytdl_info, url)
        if info.get("_type") == "playlist" and info.get("entries"):
            info = next(e for e in info["entries"] if e)
        post = normalize_fb(info, url)
        post["link"] = url
        return post
    raise ValueError("The Link Is Not An X / Twitter Or Facebook Post Link")


def find_link(event, arg):
    text = arg or ""
    reply = getattr(event, "reply_message", None)
    if not (X_LINK.search(text) or FB_LINK.search(text)) and reply:
        text = (getattr(reply, "text", None) or getattr(reply, "message", None) or "")
    found = X_LINK.search(text) or FB_LINK.search(text)
    return found.group(0) if found else None


# ---------------------------------------------------------------- text builders

def info_text(post, short=False):
    where = "X" if post["src"] == "x" else "Facebook"
    who = f"{post['name']} ( @{post['handle']} )" if post["handle"] and post["src"] == "x" else post["name"] or "-"
    lines = [f"**֍ {where} Post**", "", f"**֍ Author:** {who}" + (" ✔️" if post["verified"] else ""),
             f"**֍ Date:** `{post['date']}`"]
    if post["lang"]:
        lines[-1] += f"  **֍ Lang:** `{post['lang']}`"
    if post["replying_to"]:
        lines.append(f"**֍ Reply To:** `@{post['replying_to']}`")
    stats = [f"{label}: `{num(v)}`" for label, v in post["stats"].items() if v is not None]
    if stats:
        lines.append("**֍ Stats:** " + "  ".join(stats))
    media = post["media"]
    if media:
        photos = sum(1 for m in media if m["type"] == "photo")
        videos = len(media) - photos
        part = []
        if photos:
            part.append(f"{photos} Photo")
        if videos:
            part.append(f"{videos} Video")
        durations = [m["duration"] for m in media if m.get("duration")]
        extra = f" ( {human_time(durations[0])} )" if durations else ""
        lines.append("**֍ Media:** `" + ", ".join(part) + "`" + extra)
    if post["text"]:
        lines += ["", clip(post["text"], 500 if short else 2500)]
    if post["poll"] and not short:
        lines += ["", "**֍ Poll:**"] + [f"• {label}: `{num(count)}`" for label, count in post["poll"]]
    if post["quote"] and not short:
        lines += ["", f"**Quote ( @{post['quote']['handle']} ):**", clip(post["quote"]["text"], 600)]
    lines += ["", post.get("link") or post["url"]]
    return clip("\n".join(lines), CAPTION_LIMIT if short else 4000)


def short_summary(post):
    who = f"@{post['handle']}" if post["handle"] and post["src"] == "x" else post["name"] or "-"
    return f"**֍ Author:** ( `{who}` )\n**֍ Text:** ( `{clip(post['text'], 80) or '-'}` )"


# ---------------------------------------------------------------- delivery

def attrs_for(item, name):
    if item["type"] == "video" and item.get("w") and item.get("h"):
        return [types.DocumentAttributeVideo(duration=int(item.get("duration") or 0), w=int(item["w"]), h=int(item["h"]),
                                             supports_streaming=True),
                types.DocumentAttributeFilename(file_name=name)]
    return None


def file_ext(url, kind):
    suffix = os.path.splitext(urlparse(url or "").path)[1].lower()
    if suffix in (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".gif"):
        return suffix
    return ".jpg" if kind == "photo" else ".mp4"


async def fetch_item(post, item, base, link, height=None):
    """Download one media item to disk. Videos fall back to yt-dlp when the direct link fails."""
    if item["type"] == "photo":
        url = item["url"]
        if "pbs.twimg.com/media" in url and "name=" not in url:
            url += ("&" if "?" in url else "?") + "name=orig"
        return await http_download(url, base + file_ext(item["url"], "photo"))
    if post["src"] == "x" and height is None and item.get("url"):
        try:
            return await http_download(item["url"], base + file_ext(item["url"], "video"))
        except Exception:
            cleanup(base + file_ext(item["url"], "video"))
    fmt = f"bv*[height<={height}]+ba/b[height<={height}]/b" if height else "bv*+ba/b"
    return await asyncio.to_thread(ytdl_download, link, base, fmt, False)


async def send_media(sender, chat_id, reply_to, paths, items, caption, as_file):
    """Send downloaded files: photos as an album, videos one by one. Caption goes on the first message."""
    photo_paths = [p for p, i in zip(paths, items) if i["type"] == "photo"]
    sent_caption = False
    if photo_paths and not as_file:
        for start in range(0, len(photo_paths), MAX_ALBUM):
            chunk = photo_paths[start:start + MAX_ALBUM]
            note = caption if not sent_caption else None
            await sender.send_file(chat_id, chunk if len(chunk) > 1 else chunk[0], caption=note or "", reply_to=reply_to)
            sent_caption = True
    for path, item in zip(paths, items):
        if item["type"] == "photo" and not as_file:
            continue
        note = caption if not sent_caption else ""
        sent_caption = True
        await sender.send_file(chat_id, path, caption=note, reply_to=reply_to, force_document=as_file,
                               attributes=None if as_file else attrs_for(item, os.path.basename(path)))


async def deliver(sender, user, chat_id, reply_to, post, action, as_file=False, with_caption=True):
    """Run one download action. Returns an error string for 'nothing to send' cases, else None."""
    folder = workdir(user)
    token = secrets.token_hex(5)
    link = post["link"]
    caption = info_text(post, short=True) if with_caption else ""
    media = post["media"]
    videos = [m for m in media if m["type"] == "video"]
    photos = [m for m in media if m["type"] == "photo"]
    created = []
    try:
        if action == "info":
            await sender.send_message(chat_id, info_text(post), reply_to_message_id=reply_to)
            return None
        if action == "avatar":
            if not post.get("avatar"):
                return "avatar"
            path = await http_download(post["avatar"].replace("_normal.", "_400x400."), folder + f"{token}-avatar.jpg")
            created.append(path)
            await sender.send_file(chat_id, path, caption=f"**֍ {post['name']}** ( @{post['handle']} )", reply_to=reply_to, force_document=as_file)
            return None
        if action == "audio":
            if not videos:
                return "video"
            path = await asyncio.to_thread(ytdl_download, link, folder + f"{token}-audio", "ba/b", True)
            created.append(path)
            await sender.send_file(chat_id, path, caption=caption, reply_to=reply_to)
            return None
        if action == "photos":
            items = photos
        elif action in ("best", "all") or action.startswith("h"):
            items = videos if action != "all" else media
        else:
            return "action"
        if not items:
            return "photo" if action == "photos" else "video"
        height = int(action[1:]) if action.startswith("h") and action[1:].isdigit() else None
        paths = []
        for index, item in enumerate(items):
            path = await fetch_item(post, item, folder + f"{token}-{index}", link, height)
            created.append(path)
            paths.append(path)
        await send_media(sender, chat_id, reply_to, paths, items, caption, as_file)
        return None
    finally:
        cleanup(*created)


# ---------------------------------------------------------------- panel

def panel(job, token):
    post = job["post"]
    yn = lambda v: "On" if v else "Off"
    media = post["media"]
    photos = sum(1 for m in media if m["type"] == "photo")
    videos = len(media) - photos
    counts = f"{photos} photo, {videos} video"
    body = client.getstrings(STRINGS)["panel"].format(short_summary(post), counts, yn(job["caption"]), yn(job["file"]))
    sep = lambda: [Button.inline("──────────", f"XDSel:{token}:noop")]
    btn = lambda label, action: Button.inline(label, f"XDSel:{token}:{action}")
    rows = []
    if media:
        rows.append([btn("🗂 Everything", "all")])
    if videos:
        rows.append(sep())
        rows.append([btn("🎬 Best Video", "best"), btn("🎵 Audio MP3", "audio")])
        if post["heights"]:
            rows.append([btn(f"📺 {h}p", f"h{h}") for h in post["heights"]])
    if photos:
        rows.append(sep())
        rows.append([btn(f"🖼 Photos ({photos})", "photos")])
    rows.append(sep())
    rows.append([btn("📝 Post Info", "info")] + ([btn("👤 Author Photo", "avatar")] if post.get("avatar") else []))
    rows.append(sep())
    rows.append([btn(f"💬 Caption: {yn(job['caption'])}", "tcaption"), btn(f"📄 File: {yn(job['file'])}", "tfile")])
    rows.append(sep())
    rows.append([Button.inline("❌ Cancel", f"XDCancel:{token}")])
    return body, rows


async def read_post(event, arg):
    link = find_link(event, arg)
    if not link:
        await event.edit(client.getstrings(STRINGS)["nolink"])
        return None, None
    await event.edit(client.getstrings(STRINGS)["wait"])
    try:
        return await get_post(link), link
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["error"].format(clip(clean(exc), 300)))
        return None, None


@client.Command(command=r"XDown(?: ([\s\S]+))?", limitCmd=60)
async def xdown(event):
    post, link = await read_post(event, event.pattern_match.group(1))
    if not post:
        return
    token = secrets.token_hex(nbytes=5)
    jobs = event.client.DB.get_key(KEY) or {}
    for old in list(jobs)[:-20]:
        jobs.pop(old, None)
    jobs[token] = {"post": post, "chatid": event.chat_id, "reply_to": event.reply_message.id if getattr(event, "reply_message", None) else None,
                   "caption": True, "file": False}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"XDown:{token}")
    await res[0].click(event.chat_id, reply_to=jobs[token]["reply_to"])
    await event.delete()


@client.Inline(pattern=r"XDown\:(.*)")
async def xdown_inline(event):
    token = event.pattern_match.group(1)
    job = (event.user.DB.get_key(KEY) or {}).get(token)
    if not job:
        return
    body, rows = panel(job, token)
    await event.answer([event.builder.article("TNTSelf - X Download", text=body, buttons=rows)])


@client.Callback(data=r"XDSel\:(.*)\:(.*)")
async def xdown_select(event):
    token, action = (event.data_match.group(i).decode("utf-8") for i in (1, 2))
    strings = client.getstrings(STRINGS)
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    if action == "noop":
        return await event.answer()
    if action in ("tcaption", "tfile"):
        field = "caption" if action == "tcaption" else "file"
        job[field] = not job[field]
        event.user.DB.set_key(KEY, jobs)
        body, rows = panel(job, token)
        return await event.edit(text=body, buttons=rows)
    await event.answer(strings["working"])
    try:
        problem = await deliver(event.user, event.user, job["chatid"], job.get("reply_to"), job["post"], action,
                                job["file"], job["caption"])
        if problem:
            await event.user.send_message(job["chatid"], strings["nomedia"].format(problem), reply_to_message_id=job.get("reply_to"))
    except Exception as exc:
        await event.user.send_message(job["chatid"], strings["failed"].format(clip(clean(exc)[-400:], 400)),
                                      reply_to_message_id=job.get("reply_to"))


@client.Callback(data=r"XDCancel\:(.*)")
async def xdown_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    if jobs.pop(token, None) is not None:
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


# ---------------------------------------------------------------- direct commands

async def direct(event, action, label):
    post, link = await read_post(event, event.pattern_match.group(1))
    if not post:
        return
    strings = client.getstrings(STRINGS)
    try:
        await event.edit(f"**{label} . . .**")
        problem = await deliver(event.client, event.client, event.chat_id, event.reply_message.id if getattr(event, "reply_message", None) else None,
                                post, action)
        if problem:
            return await event.edit(strings["nomedia"].format(problem))
        await event.delete()
    except Exception as exc:
        await event.edit(strings["failed"].format(clip(clean(exc)[-400:], 400)))


@client.Command(command=r"XAll(?: ([\s\S]+))?", limitCmd=60)
async def xall(event):
    await direct(event, "all", "Downloading Everything")


@client.Command(command=r"XAudio(?: ([\s\S]+))?", limitCmd=60)
async def xaudio(event):
    await direct(event, "audio", "Extracting The Audio")


@client.Command(command=r"XPhotos(?: ([\s\S]+))?", limitCmd=60)
async def xphotos(event):
    await direct(event, "photos", "Downloading The Photos")


@client.Command(command=r"XInfo(?: ([\s\S]+))?", limitCmd=60)
async def xinfo(event):
    post, link = await read_post(event, event.pattern_match.group(1))
    if post:
        await event.edit(info_text(post))


@client.Command(command=r"XText(?: ([\s\S]+))?", limitCmd=60)
async def xtext(event):
    post, link = await read_post(event, event.pattern_match.group(1))
    if not post:
        return
    await event.edit(post["text"] or client.getstrings(STRINGS)["nomedia"].format("text"))


@client.Command(command=r"XUser (@?\w{1,30})", limitCmd=60)
async def xuser(event):
    name = event.pattern_match.group(1).lstrip("@")
    strings = client.getstrings(STRINGS)
    await event.edit(strings["wait"])
    folder = workdir(event.client)
    token = secrets.token_hex(5)
    created = []
    try:
        data = await get_json(f"https://api.fxtwitter.com/{name}")
        user = (data or {}).get("user")
        if not user:
            return await event.edit(strings["error"].format("The Account Was Not Found"))
        lines = [f"**{user.get('name')}** ( @{user.get('screen_name')} )" + (" ✔️" if (user.get("verification") or {}).get("verified") else ""),
                 "",
                 f"**֍ Followers:** `{num(user.get('followers'))}`  **Following:** `{num(user.get('following'))}`",
                 f"**֍ Posts:** `{num(user.get('tweets'))}`  **Likes:** `{num(user.get('likes'))}`  **Media:** `{num(user.get('media_count'))}`",
                 f"**֍ Joined:** `{human_date(user.get('joined'))}`"]
        if user.get("location"):
            lines.append(f"**֍ Location:** `{user['location']}`")
        if user.get("website"):
            website = user["website"]
            lines.append(f"**֍ Website:** {website.get('url') if isinstance(website, dict) else website}")
        if user.get("protected"):
            lines.append("**֍ Protected Account**")
        if user.get("description"):
            lines += ["", clip(user["description"], 300)]
        lines += ["", user.get("url") or f"https://x.com/{name}"]
        caption = clip("\n".join(lines), CAPTION_LIMIT)
        avatar = (user.get("avatar_url") or "").replace("_normal.", "_400x400.")
        if avatar:
            path = await http_download(avatar, folder + f"{token}-av.jpg")
            created.append(path)
            await event.client.send_file(event.chat_id, path, caption=caption)
        else:
            await event.client.send_message(event.chat_id, caption)
        if user.get("banner_url"):
            banner = await http_download(user["banner_url"], folder + f"{token}-bn.jpg")
            created.append(banner)
            await event.client.send_file(event.chat_id, banner, caption="**֍ Banner**")
        await event.delete()
    except Exception as exc:
        await event.edit(strings["error"].format(clip(clean(exc), 300)))
    finally:
        cleanup(*created)
