import asyncio
import os
import re
import secrets
from datetime import datetime, timezone
from urllib.parse import urlencode

import aiohttp

from TNTSelf import client
from TNTSelf import tl as types
from TNTSelf.compat import Button
from .XPost import (clean, cleanup, clip, get_json, http_download, human_time, num, workdir, ytdl_download, ytdl_info)

__NAME__ = "TikTok"
__INFO__ = {
    "Help": "To Download TikTok Videos Without Watermark, Slideshow Photos, Sounds And Covers, And Browse Users, Posts, Comments, Search And Trends, With A Glass Button Panel!",
    "Commands": {
        "{CMD}TtDown <Link>": {
            "Help": "To Open The Download Panel: HD / Standard / Watermark Video, Audio, Photos, Cover, Author Photo, Info And Everything",
            "Input": {"<Link>": "TikTok Video / Slideshow Link ( Short Links Are Supported )"},
            "Reply": ["Text (Link)"],
            "Note": "Without Link Reply To A Message That Has The Link. Use The Panel Buttons To Turn The Info Caption And Send As File On Or Off."
        },
        "{CMD}TtNow <Link>": {"Help": "To Download The HD Video Without Watermark Directly (Photos For Slideshows)"},
        "{CMD}TtAudio <Link>": {"Help": "To Download The Sound Of The Video As MP3 With Title And Artist"},
        "{CMD}TtCover <Link>": {"Help": "To Download The Cover Image Of The Video"},
        "{CMD}TtInfo <Link>": {"Help": "To Get Full Info: Author, Description, Date, Duration, Views, Likes, Comments, Shares, Saves, Sound And File Sizes"},
        "{CMD}TtUser <Username>": {"Help": "To Get Profile Info Of A TikTok Account With Its Photo", "Input": {"<Username>": "TikTok Username With Or Without @"}},
        "{CMD}TtPosts <Username> [Count]": {"Help": "To List The Latest Videos Of A User With Stats And Links ( Max 20 )"},
        "{CMD}TtSearch <Text> [Count]": {"Help": "To Search TikTok Videos ( Max 20 )"},
        "{CMD}TtComments <Link> [Count]": {"Help": "To Show The Top Comments Of A Video ( Max 20 )"},
        "{CMD}TtTrend [Region]": {"Help": "To List The Trending Videos Of A Region, Default US", "Input": {"[Region]": "Country Code Like US, GB, DE, IR"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "wait": "**{STR} Getting The TikTok Information . . .**",
    "nolink": "**{STR} Send A TikTok Link Or Reply To A Message That Has One!**",
    "error": "**{STR} TikTok Error:**\n\n`{}`",
    "failed": "**{STR} The Download Failed:**\n\n`{}`",
    "nomedia": "**{STR} This Post Has No** ( `{}` )**!**",
    "panel": "**{STR} TikTok Download Panel**\n\n{}\n\n**{STR} Type:** ( `{}` )  **Caption:** ( `{}` )  **File:** ( `{}` )\n\n**{STR} Choose What To Download:**",
    "expired": "This Request Has Expired.",
    "cancel": "**{STR} The Download Request Was Cancelled!**",
    "working": "⏳ Working...",
    "empty": "**{STR} Nothing Was Found!**",
}

TT_LINK = re.compile(r"https?://(?:[\w-]+\.)?(?:tiktok\.com|tiktokv\.com)/\S+", re.I)
KEY = "TIKTOK_JOBS"
API = "https://www.tikwm.com/api/"
CAPTION_LIMIT = 1000
MAX_ALBUM = 10


# ---------------------------------------------------------------- api

async def tikwm(path="", **params):
    """Call tikwm. The free API allows one request per second, so retry politely on rate limits."""
    url = API + path + ("?" + urlencode(params) if params else "")
    last = "No Data"
    for attempt in range(4):
        try:
            data = await get_json(url)
        except (ValueError, aiohttp.ContentTypeError):
            raise RuntimeError("The TikTok Service Is Blocked Or Unreachable Right Now")
        if data and data.get("code") == 0 and data.get("data") is not None:
            return data["data"]
        last = (data or {}).get("msg") or "No Data"
        if "limit" in last.lower():
            await asyncio.sleep(1.4)
            continue
        break
    raise RuntimeError(last)


def tt_date(stamp):
    try:
        return datetime.fromtimestamp(int(stamp), timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (TypeError, ValueError, OSError):
        return "-"


def video_link(user, vid):
    return f"https://www.tiktok.com/@{user}/video/{vid}"


def normalize(data, link):
    author = data.get("author") or {}
    music = data.get("music_info") or {}
    images = [i for i in (data.get("images") or []) if i]
    handle = author.get("unique_id") or ""
    return {
        "id": str(data.get("id") or ""), "link": video_link(handle, data.get("id")) if handle and data.get("id") else link,
        "ytdlp": False, "name": author.get("nickname") or "", "handle": handle, "avatar": author.get("avatar"),
        "text": data.get("title") or "", "date": tt_date(data.get("create_time")), "duration": int(data.get("duration") or 0),
        "region": data.get("region") or "",
        "stats": {"Views": data.get("play_count"), "Likes": data.get("digg_count"), "Comments": data.get("comment_count"),
                  "Shares": data.get("share_count"), "Saves": data.get("collect_count"), "Downloads": data.get("download_count")},
        "hd": data.get("hdplay") or "", "sd": data.get("play") or "", "wm": data.get("wmplay") or "",
        "sizes": {"hd": data.get("hd_size"), "sd": data.get("size"), "wm": data.get("wm_size")},
        "cover": data.get("origin_cover") or data.get("cover") or "", "images": images,
        "music": {"title": music.get("title") or "", "author": music.get("author") or "", "url": music.get("play") or data.get("music") or "",
                  "original": music.get("original"), "duration": music.get("duration")},
    }


def normalize_ytdlp(info, link):
    return {
        "id": str(info.get("id") or ""), "link": info.get("webpage_url") or link, "ytdlp": True,
        "name": info.get("uploader") or info.get("channel") or "", "handle": str(info.get("uploader_id") or "").lstrip("@"),
        "avatar": None, "text": info.get("description") or info.get("title") or "", "date": clean(info.get("upload_date") or "-"),
        "duration": int(info.get("duration") or 0), "region": "",
        "stats": {"Views": info.get("view_count"), "Likes": info.get("like_count"), "Comments": info.get("comment_count"),
                  "Shares": info.get("repost_count"), "Saves": None, "Downloads": None},
        "hd": "", "sd": "", "wm": "", "sizes": {}, "cover": info.get("thumbnail") or "", "images": [],
        "music": {"title": info.get("track") or "", "author": info.get("artist") or "", "url": "", "original": None, "duration": None},
    }


async def get_post(link):
    try:
        return normalize(await tikwm("", url=link, hd=1), link)
    except Exception as first:
        try:
            info = await asyncio.to_thread(ytdl_info, link)
            return normalize_ytdlp(info, link)
        except Exception:
            raise first


def find_link(event, arg):
    text = arg or ""
    reply = getattr(event, "reply_message", None)
    if not TT_LINK.search(text) and reply:
        text = getattr(reply, "text", None) or getattr(reply, "message", None) or ""
    found = TT_LINK.search(text)
    return found.group(0).rstrip(").,") if found else None


# ---------------------------------------------------------------- text builders

def kind_of(post):
    return "slideshow" if post["images"] else "video"


def info_text(post, short=False):
    who = f"{post['name']} ( @{post['handle']} )" if post["handle"] else post["name"] or "-"
    lines = ["**TikTok " + ("Slideshow" if post["images"] else "Video") + "**", "", f"**֍ Author:** {who}",
             f"**֍ Date:** `{post['date']}`" + (f"  **֍ Region:** `{post['region']}`" if post["region"] else "")]
    if post["duration"]:
        lines.append(f"**֍ Duration:** `{human_time(post['duration'])}`")
    if post["images"]:
        lines.append(f"**֍ Photos:** `{len(post['images'])}`")
    stats = [f"{label}: `{num(v)}`" for label, v in post["stats"].items() if v is not None and (not short or label in ("Views", "Likes", "Comments", "Shares"))]
    if stats:
        lines.append("**֍ Stats:** " + "  ".join(stats))
    music = post["music"]
    if music["title"]:
        lines.append(f"**֍ Sound:** `{clip(music['title'], 60)}`" + (f" - `{clip(music['author'], 40)}`" if music["author"] else ""))
    sizes = {k: v for k, v in post["sizes"].items() if v}
    if sizes and not short:
        names = {"hd": "HD", "sd": "SD", "wm": "WM"}
        lines.append("**֍ Sizes:** " + "  ".join(f"{names[k]}: `{int(v) / 1048576:.1f} MB`" for k, v in sizes.items()))
    if post["text"]:
        lines += ["", clip(post["text"], 400 if short else 2000)]
    lines += ["", post["link"]]
    return clip("\n".join(lines), CAPTION_LIMIT if short else 4000)


def short_summary(post):
    return f"**֍ Author:** ( `@{post['handle'] or post['name'] or '-'}` )\n**֍ Text:** ( `{clip(post['text'], 80) or '-'}` )"


# ---------------------------------------------------------------- delivery

def video_attrs(post, name):
    return [types.DocumentAttributeVideo(duration=post["duration"], w=0, h=0, supports_streaming=True),
            types.DocumentAttributeFilename(file_name=name)]


async def deliver(sender, user, chat_id, reply_to, post, action, as_file=False, with_caption=True):
    """Run one action. Returns a short word for 'nothing to send' cases, otherwise None."""
    folder = workdir(user)
    token = secrets.token_hex(5)
    caption = info_text(post, short=True) if with_caption else ""
    created = []

    async def fetch(url, suffix):
        path = await http_download(url, folder + f"{token}-{suffix}")
        created.append(path)
        return path

    async def send_video(quality):
        if post["ytdlp"] or not post.get(quality):
            path = await asyncio.to_thread(ytdl_download, post["link"], folder + f"{token}-vid", "bv*+ba/b", False)
            created.append(path)
        else:
            path = await fetch(post[quality], f"{quality}.mp4")
        await sender.send_file(chat_id, path, caption=caption, reply_to=reply_to, force_document=as_file,
                               attributes=None if as_file else video_attrs(post, os.path.basename(path)))

    async def send_photos():
        paths = []
        for index, url in enumerate(post["images"]):
            paths.append(await fetch(url, f"p{index}.jpg"))
        first = True
        for start in range(0, len(paths), MAX_ALBUM):
            chunk = paths[start:start + MAX_ALBUM]
            if as_file:
                for path in chunk:
                    await sender.send_file(chat_id, path, caption=caption if first else "", reply_to=reply_to, force_document=True)
                    first = False
            else:
                await sender.send_file(chat_id, chunk if len(chunk) > 1 else chunk[0], caption=caption if first else "", reply_to=reply_to)
                first = False

    async def send_audio():
        music = post["music"]
        if music["url"]:
            path = await fetch(music["url"], "audio.mp3")
        else:
            path = await asyncio.to_thread(ytdl_download, post["link"], folder + f"{token}-aud", "ba/b", True)
            created.append(path)
        title = music["title"] or f"TikTok {post['id']}"
        attrs = [types.DocumentAttributeAudio(duration=int(music.get("duration") or post["duration"] or 0), voice=False, title=title,
                                              performer=music["author"] or post["name"]),
                 types.DocumentAttributeFilename(file_name=clip(title, 60) + ".mp3")]
        await sender.send_file(chat_id, path, caption=caption, reply_to=reply_to, attributes=None if as_file else attrs,
                               force_document=as_file)

    try:
        if action == "info":
            await sender.send_message(chat_id, info_text(post), reply_to_message_id=reply_to)
        elif action in ("hd", "sd", "wm"):
            if post["images"]:
                return "video"
            if not post["ytdlp"] and not post.get(action):
                return "video"
            await send_video(action)
        elif action == "photos":
            if not post["images"]:
                return "photos"
            await send_photos()
        elif action == "audio":
            if not post["music"]["url"] and not post["ytdlp"]:
                return "sound"
            await send_audio()
        elif action == "cover":
            if not post["cover"]:
                return "cover"
            path = await fetch(post["cover"], "cover.jpg")
            await sender.send_file(chat_id, path, caption=caption, reply_to=reply_to, force_document=as_file)
        elif action == "avatar":
            if not post["avatar"]:
                return "Author Photo"
            path = await fetch(post["avatar"], "avatar.jpg")
            await sender.send_file(chat_id, path, caption=f"**֍ {post['name']}** ( @{post['handle']} )", reply_to=reply_to, force_document=as_file)
        elif action == "all":
            if post["images"]:
                await send_photos()
            else:
                await send_video("hd")
            if post["music"]["url"] or post["ytdlp"]:
                await send_audio()
        else:
            return "action"
        return None
    finally:
        cleanup(*created)


# ---------------------------------------------------------------- panel

def panel(job, token):
    post = job["post"]
    yn = lambda v: "On" if v else "Off"
    body = client.getstrings(STRINGS)["panel"].format(short_summary(post), kind_of(post), yn(job["caption"]), yn(job["file"]))
    sep = lambda: [Button.inline("──────────", f"TTSel:{token}:noop")]
    btn = lambda label, action: Button.inline(label, f"TTSel:{token}:{action}")
    sizes = post["sizes"]
    size = lambda key: f" ({int(sizes[key]) / 1048576:.1f}MB)" if sizes.get(key) else ""
    rows = [[btn("🗂 Everything", "all")], sep()]
    if post["images"]:
        rows.append([btn(f"🖼 Photos ({len(post['images'])})", "photos")])
    else:
        rows.append([btn("🎬 HD No Watermark" + size("hd"), "hd")])
        if not post["ytdlp"]:
            rows.append([btn("📱 Standard" + size("sd"), "sd"), btn("💧 Watermark" + size("wm"), "wm")])
    rows.append(sep())
    rows.append([btn("🎵 Sound MP3", "audio"), btn("🏞 Cover", "cover")])
    rows.append([btn("📝 Info", "info")] + ([btn("👤 Author Photo", "avatar")] if post["avatar"] else []))
    rows.append(sep())
    rows.append([btn(f"💬 Caption: {yn(job['caption'])}", "tcaption"), btn(f"📄 File: {yn(job['file'])}", "tfile")])
    rows.append(sep())
    rows.append([Button.inline("❌ Cancel", f"TTCancel:{token}")])
    return body, rows


async def read_post(event, arg):
    link = find_link(event, arg)
    strings = client.getstrings(STRINGS)
    if not link:
        await event.edit(strings["nolink"])
        return None
    await event.edit(strings["wait"])
    try:
        return await get_post(link)
    except Exception as exc:
        await event.edit(strings["error"].format(clip(clean(exc), 300)))
        return None


@client.Command(command=r"TtDown(?: ([\s\S]+))?", limitCmd=60)
async def ttdown(event):
    post = await read_post(event, event.pattern_match.group(1))
    if not post:
        return
    token = secrets.token_hex(nbytes=5)
    jobs = event.client.DB.get_key(KEY) or {}
    for old in list(jobs)[:-20]:
        jobs.pop(old, None)
    reply_to = event.reply_message.id if getattr(event, "reply_message", None) else None
    jobs[token] = {"post": post, "chatid": event.chat_id, "reply_to": reply_to, "caption": True, "file": False}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"TtDown:{token}")
    await res[0].click(event.chat_id, reply_to=reply_to)
    await event.delete()


@client.Inline(pattern=r"TtDown\:(.*)")
async def ttdown_inline(event):
    token = event.pattern_match.group(1)
    job = (event.user.DB.get_key(KEY) or {}).get(token)
    if not job:
        return
    body, rows = panel(job, token)
    await event.answer([event.builder.article("TNTSelf - TikTok Download", text=body, buttons=rows)])


@client.Callback(data=r"TTSel\:(.*)\:(.*)")
async def ttdown_select(event):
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
        problem = await deliver(event.user, event.user, job["chatid"], job.get("reply_to"), job["post"], action, job["file"], job["caption"])
        if problem:
            await event.user.send_message(job["chatid"], strings["nomedia"].format(problem), reply_to_message_id=job.get("reply_to"))
    except Exception as exc:
        await event.user.send_message(job["chatid"], strings["failed"].format(clip(clean(exc)[-400:], 400)),
                                      reply_to_message_id=job.get("reply_to"))


@client.Callback(data=r"TTCancel\:(.*)")
async def ttdown_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    if jobs.pop(token, None) is not None:
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


# ---------------------------------------------------------------- direct commands

async def direct(event, action, label):
    post = await read_post(event, event.pattern_match.group(1))
    if not post:
        return
    strings = client.getstrings(STRINGS)
    try:
        await event.edit(f"**{label} . . .**")
        reply_to = event.reply_message.id if getattr(event, "reply_message", None) else None
        if action == "now":
            action = "photos" if post["images"] else "hd"
        problem = await deliver(event.client, event.client, event.chat_id, reply_to, post, action)
        if problem:
            return await event.edit(strings["nomedia"].format(problem))
        await event.delete()
    except Exception as exc:
        await event.edit(strings["failed"].format(clip(clean(exc)[-400:], 400)))


@client.Command(command=r"TtNow(?: ([\s\S]+))?", limitCmd=60)
async def ttnow(event):
    await direct(event, "now", "Downloading")


@client.Command(command=r"TtAudio(?: ([\s\S]+))?", limitCmd=60)
async def ttaudio(event):
    await direct(event, "audio", "Downloading The Sound")


@client.Command(command=r"TtCover(?: ([\s\S]+))?", limitCmd=60)
async def ttcover(event):
    await direct(event, "cover", "Downloading The Cover")


@client.Command(command=r"TtInfo(?: ([\s\S]+))?", limitCmd=60)
async def ttinfo(event):
    post = await read_post(event, event.pattern_match.group(1))
    if post:
        await event.edit(info_text(post))


@client.Command(command=r"TtUser (@?[\w.]{1,40})", limitCmd=60)
async def ttuser(event):
    name = event.pattern_match.group(1).lstrip("@")
    strings = client.getstrings(STRINGS)
    await event.edit(strings["wait"])
    folder = workdir(event.client)
    path = None
    try:
        data = await tikwm("user/info", unique_id=name)
        user, stats = data.get("user") or {}, data.get("stats") or {}
        if not user:
            return await event.edit(strings["empty"])
        lines = [f"**{user.get('nickname')}** ( @{user.get('uniqueId')} )" + (" ✔️" if user.get("verified") else ""), "",
                 f"**֍ Followers:** `{num(stats.get('followerCount'))}`  **Following:** `{num(stats.get('followingCount'))}`",
                 f"**֍ Likes:** `{num(stats.get('heartCount'))}`  **Videos:** `{num(stats.get('videoCount'))}`  **Friends:** `{num(stats.get('friendCount'))}`",
                 f"**֍ Created:** `{tt_date(user.get('createTime'))}`"]
        if user.get("region"):
            lines.append(f"**֍ Region:** `{user['region']}`")
        if user.get("privateAccount"):
            lines.append("**֍ Private Account**")
        if user.get("signature"):
            lines += ["", clip(user["signature"], 300)]
        lines += ["", f"https://www.tiktok.com/@{user.get('uniqueId')}"]
        caption = clip("\n".join(lines), CAPTION_LIMIT)
        avatar = user.get("avatarLarger") or user.get("avatarMedium")
        if avatar:
            path = await http_download(avatar, folder + f"{secrets.token_hex(4)}-user.jpg")
            await event.client.send_file(event.chat_id, path, caption=caption)
        else:
            await event.client.send_message(event.chat_id, caption)
        await event.delete()
    except Exception as exc:
        await event.edit(strings["error"].format(clip(clean(exc), 300)))
    finally:
        cleanup(path)


def video_lines(videos, start=1):
    lines = []
    for index, item in enumerate(videos, start):
        author = (item.get("author") or {}).get("unique_id") or ""
        vid = item.get("video_id") or item.get("id")
        link = video_link(author, vid) if author else f"https://www.tiktok.com/@/video/{vid}"
        line = (f"**{index}.** {clip(item.get('title'), 70) or '(No Text)'}\n"
                f"👁 `{num(item.get('play_count'))}`  ❤️ `{num(item.get('digg_count'))}`  💬 `{num(item.get('comment_count'))}`"
                f"  ⏱ `{human_time(item.get('duration'))}`")
        lines.append(line + ("\n" + link if author else ""))
    return lines


async def show_list(event, title, videos):
    strings = client.getstrings(STRINGS)
    if not videos:
        return await event.edit(strings["empty"])
    text = f"**֍ {title}**\n\n" + "\n\n".join(video_lines(videos)) + "\n\n`TtDown <Link>` To Download."
    await event.edit(clip(text, 4000))


def split_count(text, default=10):
    parts = (text or "").split()
    count = default
    if parts and parts[-1].isdigit():
        count = max(1, min(20, int(parts.pop())))
    return " ".join(parts), count


@client.Command(command=r"TtPosts (@?[\w.]{1,40})(?: (\d{1,2}))?", limitCmd=60)
async def ttposts(event):
    name = event.pattern_match.group(1).lstrip("@")
    count = max(1, min(20, int(event.pattern_match.group(2) or 10)))
    await event.edit(client.getstrings(STRINGS)["wait"])
    try:
        data = await tikwm("user/posts", unique_id=name, count=count, cursor=0)
        videos = (data.get("videos") or [])[:count]
        for item in videos:
            item.setdefault("author", {"unique_id": name})
        await show_list(event, f"Latest Videos Of @{name}", videos)
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["error"].format(clip(clean(exc), 300)))


@client.Command(command=r"TtSearch ([\s\S]+)", limitCmd=60)
async def ttsearch(event):
    query, count = split_count(event.pattern_match.group(1))
    if not query:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    await event.edit(client.getstrings(STRINGS)["wait"])
    try:
        data = await tikwm("feed/search", keywords=query, count=count, cursor=0)
        await show_list(event, f"TikTok Search: {query}", (data.get("videos") or [])[:count])
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["error"].format(clip(clean(exc), 300)))


@client.Command(command=r"TtTrend(?: ([A-Za-z]{2}))?", limitCmd=60)
async def tttrend(event):
    region = (event.pattern_match.group(1) or "US").upper()
    await event.edit(client.getstrings(STRINGS)["wait"])
    try:
        data = await tikwm("feed/list", region=region, count=10)
        videos = data if isinstance(data, list) else data.get("videos") or []
        await show_list(event, f"TikTok Trending ({region})", videos[:10])
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["error"].format(clip(clean(exc), 300)))


@client.Command(command=r"TtComments ([\s\S]+)", limitCmd=60)
async def ttcomments(event):
    arg, count = split_count(event.pattern_match.group(1))
    link = find_link(event, arg)
    strings = client.getstrings(STRINGS)
    if not link:
        return await event.edit(strings["nolink"])
    await event.edit(strings["wait"])
    try:
        data = await tikwm("comment/list", url=link, count=count, cursor=0)
        comments = (data.get("comments") or [])[:count]
        if not comments:
            return await event.edit(strings["empty"])
        lines = []
        for index, item in enumerate(comments, 1):
            user = item.get("user") or {}
            lines.append(f"**{index}.** `@{user.get('unique_id') or user.get('nickname') or '-'}`: {clip(item.get('text'), 220)}\n"
                         f"❤️ `{num(item.get('digg_count'))}`  💬 `{num(item.get('reply_total'))}`  🕒 `{tt_date(item.get('create_time'))}`")
        await event.edit(clip("**TikTok Comments**\n\n" + "\n\n".join(lines), 4000))
    except Exception as exc:
        await event.edit(strings["error"].format(clip(clean(exc), 300)))
