import asyncio, html, json, os, re, shutil, time
from datetime import datetime, timezone

import aiohttp
from TNTSelf import tl as types

from TNTSelf import client

__NAME__ = "Instagram"
__INFO__ = {
    "Help": "Download Any Public Instagram Content (Posts, Reels, IGTV, Carousels, Profile Pictures, Latest Posts) WITHOUT Logging In. Stories/Highlights Need An Optional Session.",
    "Help_fa": "Download All Public Instagram Content (Posts, Reels, IGTV, Albums, Profile Photo, Latest Posts) Without Login. Stories And Highlights Need An Optional Session.",
    "Commands": {
        "{CMD}IN <Link|Username>": {
            "Help": "Smart Download: Post / Reel / Tv / Story / Highlight Link, Or A Username (Profile Info).",
            "Help_fa": "Smart Download: Post, Reel, Story, Highlight Link Or Username.",
        },
        "{CMD}INPost <Link>": {"Help": "Download A Post / Reel / IGTV.", "Help_fa": "Download A Post, Reel Or IGTV."},
        "{CMD}INStory <Link|Username>": {"Help": "Download Story (Needs Session).", "Help_fa": "Download Stories (Needs A Session)."},
        "{CMD}INHigh <Link>": {"Help": "Download A Highlight (Needs Session).", "Help_fa": "Download Highlights (Needs A Session)."},
        "{CMD}INUser <Username>": {"Help": "Profile Information.", "Help_fa": "Profile Information."},
        "{CMD}INPic <Username>": {"Help": "Full Size Profile Picture.", "Help_fa": "High Quality Profile Photo."},
        "{CMD}INPosts <Username> [Count]": {"Help": "Download The Latest Public Posts (Max 12).", "Help_fa": "Download The Latest Public Posts (Up To 12)."},
        "{CMD}INAudio <Link>": {"Help": "Extract The Audio Of A Reel/Video As MP3.", "Help_fa": "Extract The Audio Of A Reel As MP3."},
        "{CMD}INCaption <Link>": {"Help": "Get Caption, Hashtags And Mentions Of A Post.", "Help_fa": "Get The Caption, Hashtags And Mentions Of A Post."},
        "{CMD}INThumb <Link>": {"Help": "Get The Cover Image Of A Post/Reel.", "Help_fa": "Get The Cover Of A Post Or Reel."},
        "{CMD}INLogin <SesID>": {"Help": "(Optional) Save A Session Id For Stories/Highlights.", "Help_fa": "(Optional) Save A Session For Stories And Highlights."},
        "{CMD}INLogout": {"Help": "Delete The Saved Session.", "Help_fa": "Delete The Saved Session."},
    },
}
client.HELP.update({__NAME__: __INFO__})

APP_ID = "936619743392459"
WEB_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
APP_UA = "Instagram 275.0.0.27.98 Android (33/13; 420dpi; 1080x2400; Samsung; SM-G991B; O1s; Exynos2100; En_US; 458229237)"
POST_DOC_ID = "8845758582119845"
SESSION_KEY = "INSTAGRAM_SESSION"
RESERVED = {"p", "reel", "reels", "tv", "stories", "explore", "accounts", "s", "direct", "about", "web"}
LINK_RE = re.compile(r"(?:https?://)?(?:www\.|m\.)?instagram\.com/([^\s?#]+)", re.I)
USER_RE = re.compile(r"^@?([A-Za-z0-9._]{1,30})$")


class InstaError(Exception):
    pass


# ----------------------------------------------------------------- parsing
def parse_target(text):
    """Return (kind, value); kind is post/story/highlight/user, or (None, None)."""
    text = (text or "").strip()
    m = LINK_RE.search(text)
    if not m:
        u = USER_RE.match(text)
        return ("user", u.group(1)) if u else (None, None)
    parts = [p for p in m.group(1).split("/") if p]
    if not parts:
        return None, None
    head = parts[0].lower()
    if head in ("p", "reel", "reels", "tv") and len(parts) > 1:
        return "post", parts[1]
    if head == "stories" and len(parts) > 1:
        if parts[1].lower() == "highlights" and len(parts) > 2:
            return "highlight", parts[2]
        return "story", (parts[1], parts[2] if len(parts) > 2 else None)
    if len(parts) > 2 and parts[1].lower() in ("p", "reel", "tv"):  # /<user>/p/<code>/
        return "post", parts[2]
    if head not in RESERVED:
        return "user", parts[0]
    return None, None


def _caption_of(node):
    try:
        return node["edge_media_to_caption"]["edges"][0]["node"]["text"]
    except (KeyError, IndexError, TypeError):
        cap = node.get("caption")
        return cap.get("text", "") if isinstance(cap, dict) else (cap or "")


def _count(node, *keys):
    for key in keys:
        value = node.get(key)
        if isinstance(value, dict) and "count" in value:
            return value["count"]
        if isinstance(value, int):
            return value
    return 0


def _best_image(node):
    if node.get("display_url"):
        return node["display_url"]
    cands = (node.get("image_versions2") or {}).get("candidates") or []
    return cands[0]["url"] if cands else None


def _item(node):
    video = node.get("video_url")
    if not video and node.get("video_versions"):
        video = node["video_versions"][0]["url"]
    return {
        "type": "video" if (video or node.get("is_video")) else "photo",
        "url": video or _best_image(node),
        "thumb": _best_image(node),
        "duration": node.get("video_duration"),
        "width": (node.get("dimensions") or {}).get("width") or node.get("original_width"),
        "height": (node.get("dimensions") or {}).get("height") or node.get("original_height"),
    }


def normalize_media(node):
    """Normalize web (shortcode_media) or mobile API media nodes."""
    owner = node.get("owner") or node.get("user") or {}
    children = []
    if node.get("edge_sidecar_to_children"):
        children = [e["node"] for e in node["edge_sidecar_to_children"].get("edges", [])]
    elif node.get("carousel_media"):
        children = node["carousel_media"]
    items = [_item(c) for c in children] if children else [_item(node)]
    items = [i for i in items if i["url"]]
    ts = node.get("taken_at_timestamp") or node.get("taken_at") or 0
    return {
        "id": str(node.get("id") or node.get("pk") or ""),
        "code": node.get("shortcode") or node.get("code") or "",
        "user": owner.get("username", ""),
        "fullname": owner.get("full_name") or owner.get("username", ""),
        "caption": _caption_of(node),
        "likes": _count(node, "edge_media_preview_like", "like_count"),
        "comments": _count(node, "edge_media_to_parent_comment", "edge_media_preview_comment", "comment_count"),
        "views": node.get("video_view_count") or node.get("view_count") or node.get("play_count") or 0,
        "time": ts,
        "items": items,
    }


# ----------------------------------------------------------------- network
def _session():
    return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40))


async def _get_json(url, headers=None, sessionid=None):
    h = {"User-Agent": WEB_UA, "X-IG-App-ID": APP_ID, "Accept": "*/*"}
    h.update(headers or {})
    cookies = {"sessionid": sessionid} if sessionid else None
    async with _session() as s:
        async with s.get(url, headers=h, cookies=cookies) as r:
            if r.status == 404:
                return None
            if r.status in (401, 403, 429):
                raise InstaError(f"HTTP {r.status}")
            text = await r.text()
    try:
        return json.loads(text)
    except ValueError:
        raise InstaError("Non-json Response")


async def _fetch_graphql(code, sessionid=None):
    data = {"variables": json.dumps({"shortcode": code, "fetch_tagged_user_count": None, "hoisted_comment_id": None, "hoisted_reply_id": None}), "doc_id": POST_DOC_ID}
    headers = {"User-Agent": WEB_UA, "X-IG-App-ID": APP_ID, "Content-Type": "application/x-www-form-urlencoded",
               "Referer": f"https://www.instagram.com/p/{code}/", "Origin": "https://www.instagram.com"}
    async with _session() as s:
        async with s.post("https://www.instagram.com/graphql/query", data=data, headers=headers,
                          cookies={"sessionid": sessionid} if sessionid else None) as r:
            if r.status != 200:
                raise InstaError(f"Graphql HTTP {r.status}")
            js = await r.json(content_type=None)
    d = (js or {}).get("data") or {}
    node = d.get("xdt_shortcode_media") or d.get("shortcode_media")
    if not node:
        raise InstaError("Graphql Empty")
    return node


def parse_embed(page):
    """Extract a media node from the public /embed/captioned/ page."""
    m = re.search(r'"contextJSON":"((?:[^"\\]|\\.)*)"', page)
    if m:
        try:
            ctx = json.loads(json.loads('"' + m.group(1) + '"'))
            node = (ctx.get("context") or ctx).get("media") or (ctx.get("gql_data") or {}).get("shortcode_media")
            if node:
                return node
        except ValueError:
            pass
    m = re.search(r"window\.__additionalDataLoaded\([^,]+,(\{.*\})\);", page)
    if m:
        try:
            node = json.loads(m.group(1)).get("shortcode_media")
            if node:
                return node
        except ValueError:
            pass
    video = re.search(r'"video_url":"((?:[^"\\]|\\.)*)"', page)
    image = re.search(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', page)
    if video or image:
        user = re.search(r'class="UsernameText">([^<]+)<', page)
        return {
            "video_url": json.loads('"' + video.group(1) + '"') if video else None,
            "is_video": bool(video),
            "display_url": html.unescape(image.group(1)) if image else None,
            "owner": {"username": user.group(1) if user else ""},
        }
    return None


async def _fetch_embed(code):
    async with _session() as s:
        async with s.get(f"https://www.instagram.com/p/{code}/embed/captioned/", headers={"User-Agent": WEB_UA}) as r:
            if r.status != 200:
                raise InstaError(f"Embed HTTP {r.status}")
            page = await r.text()
    node = parse_embed(page)
    if not node:
        raise InstaError("Embed Empty")
    return node


async def _fetch_ytdlp(code):
    exe = shutil.which("yt-dlp")
    if not exe:
        raise InstaError("yt-dlp Missing")
    proc = await asyncio.create_subprocess_exec(exe, "-J", "--no-warnings", f"https://www.instagram.com/p/{code}/",
                                                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, _ = await asyncio.wait_for(proc.communicate(), 60)
    if proc.returncode != 0 or not out:
        raise InstaError("yt-dlp Failed")
    info = json.loads(out)
    entries = info.get("entries") or [info]
    items = [{"type": "video" if e.get("ext") in ("mp4", "mov", "webm") else "photo", "url": e.get("url"), "thumb": e.get("thumbnail"),
              "duration": e.get("duration"), "width": e.get("width"), "height": e.get("height")} for e in entries if e.get("url")]
    if not items:
        raise InstaError("yt-dlp Empty")
    return {"id": str(info.get("id", "")), "code": code, "user": info.get("uploader_id") or info.get("channel") or "",
            "fullname": info.get("uploader") or "", "caption": info.get("description") or "", "likes": info.get("like_count") or 0,
            "comments": info.get("comment_count") or 0, "views": info.get("view_count") or 0, "time": info.get("timestamp") or 0, "items": items}


_ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def shortcode_to_pk(code):
    num = 0
    for ch in code:
        num = num * 64 + _ALPHA.index(ch)
    return num


async def _fetch_mobile(code, sessionid):
    """Mobile API: reliable from datacenter IPs, but needs the optional session."""
    if not sessionid:
        raise InstaError("No Session")
    js = await _get_json(f"https://i.instagram.com/api/v1/media/{shortcode_to_pk(code)}/info/", {"User-Agent": APP_UA}, sessionid)
    items = (js or {}).get("items") or []
    if not items:
        raise InstaError("Mobile Empty")
    return items[0]


MIRRORS = ("ddinstagram.com", "kkinstagram.com", "instagramez.com")


def parse_og(page):
    def meta(name):
        m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(name), page) or \
            re.search(r'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="%s"' % re.escape(name), page)
        return html.unescape(m.group(1)) if m else None
    video = meta("og:video") or meta("og:video:secure_url") or meta("twitter:player:stream")
    image = meta("og:image") or meta("twitter:image")
    if not (video or image):
        return None
    title = meta("og:title") or ""
    user = re.search(r"@([A-Za-z0-9._]+)", title)
    return {"video_url": video, "is_video": bool(video), "display_url": image,
            "owner": {"username": user.group(1) if user else title.strip(), "full_name": title.strip()},
            "edge_media_to_caption": {"edges": [{"node": {"text": meta("og:description") or ""}}]}}


async def _fetch_mirror(code):
    """Public embed-fixer mirrors (return og: tags to bots). Used only when Instagram itself blocks us."""
    ua = "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)"
    for host in MIRRORS:
        try:
            async with _session() as s:
                async with s.get(f"https://{host}/p/{code}/", headers={"User-Agent": ua}, allow_redirects=True) as r:
                    if r.status != 200:
                        continue
                    node = parse_og(await r.text())
            if node:
                return node
        except Exception:
            continue
    raise InstaError("Mirrors Empty")


async def get_post(code, sessionid=None):
    errors = []
    fetchers = [lambda: _fetch_graphql(code, sessionid), lambda: _fetch_embed(code), lambda: _fetch_mobile(code, sessionid)]
    for fetch in fetchers:
        try:
            media = normalize_media(await fetch())
            if media["items"]:
                media["code"] = media["code"] or code
                return media
        except Exception as e:
            errors.append(str(e))
    for fetch in (lambda: _fetch_ytdlp(code), lambda: _fetch_mirror(code)):
        try:
            res = await fetch()
            media = res if "items" in res else normalize_media(res)
            if media["items"]:
                media["code"] = media.get("code") or code
                return media
        except Exception as e:
            errors.append(str(e))
    raise InstaError(" | ".join(errors))


async def get_profile(username):
    try:
        js = await _get_json(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}",
                             {"Referer": f"https://www.instagram.com/{username}/"})
        user = ((js or {}).get("data") or {}).get("user")
        if user:
            return user
    except InstaError:
        pass
    # fallback: public meta tags
    async with _session() as s:
        async with s.get(f"https://www.instagram.com/{username}/", headers={"User-Agent": WEB_UA}) as r:
            page = await r.text() if r.status == 200 else ""
    desc = re.search(r'<meta property="og:description" content="([^"]*)"', page)
    img = re.search(r'<meta property="og:image" content="([^"]*)"', page)
    title = re.search(r'<meta property="og:title" content="([^"]*)"', page)
    if not (desc and img):
        return None
    nums = re.match(r"\s*([\d.,KMkm]+) Followers, ([\d.,KMkm]+) Following, ([\d.,KMkm]+) Posts", html.unescape(desc.group(1)))
    return {
        "username": username,
        "full_name": html.unescape(title.group(1)).split(" (@")[0] if title else username,
        "biography": "",
        "profile_pic_url_hd": html.unescape(img.group(1)),
        "edge_followed_by": {"count": nums.group(1) if nums else "?"},
        "edge_follow": {"count": nums.group(2) if nums else "?"},
        "edge_owner_to_timeline_media": {"count": nums.group(3) if nums else "?", "edges": []},
    }


async def get_stories(target, sessionid):
    """Stories / highlights via the mobile API. Instagram only serves these to logged-in users."""
    if not sessionid:
        raise InstaError("nosession")
    headers = {"User-Agent": APP_UA, "X-IG-App-ID": APP_ID}
    kind, value = target
    if kind == "highlight":
        reel_id = f"highlight:{value}"
    else:
        prof = await get_profile(value[0])
        if not prof or not prof.get("id"):
            raise InstaError("notuser")
        reel_id = prof["id"]
    js = await _get_json(f"https://i.instagram.com/api/v1/feed/reels_media/?reel_ids={reel_id}", headers, sessionid)
    reels = (js or {}).get("reels") or {}
    reel = reels.get(str(reel_id)) or next(iter(reels.values()), None)
    if not reel or not reel.get("items"):
        raise InstaError("nostory")
    wanted = value[1] if isinstance(value, tuple) else None
    result = []
    for node in reel["items"]:
        if wanted and str(node.get("pk")) != str(wanted):
            continue
        media = normalize_media(node)
        media["user"] = media["user"] or (reel.get("user") or {}).get("username", "")
        result.append(media)
    if not result:
        raise InstaError("nostory")
    return result


async def download(url, path):
    async with _session() as s:
        async with s.get(url, headers={"User-Agent": WEB_UA}) as r:
            if r.status != 200:
                raise InstaError(f"Download HTTP {r.status}")
            with open(path, "wb") as f:
                async for chunk in r.content.iter_chunked(1 << 16):
                    f.write(chunk)
    return path


# ----------------------------------------------------------------- helpers
def _ago(ts):
    if not ts:
        return "—"
    seconds = datetime.now(timezone.utc).timestamp() - float(ts)
    return client.functions.convert_time(seconds) + " Ago"


def _caption(media, link=None):
    who = f"[{media['fullname'] or media['user']}](https://www.instagram.com/{media['user']})" if media["user"] else "—"
    text = (media["caption"] or "").strip()
    if len(text) > 600:
        text = text[:600] + "…"
    cap = f"**֍ Instagram:** {link or ''}\n**֍ Publisher:** {who}\n"
    cap += f"**֍ Likes:** `{media['likes']}`  **Comments:** `{media['comments']}`"
    if media["views"]:
        cap += f"  **Views:** `{media['views']}`"
    cap += f"\n**֍ Posted:** `{_ago(media['time'])}`"
    if text:
        cap += f"\n\n{text}"
    return cap[:1020]


def _path(event, name):
    return os.path.join(event.client.PATH, name)


async def send_media(event, media, caption):
    """Download every item of a media dict and send it (albums grouped by 10)."""
    stamp = f"in{int(time.time() * 1000)}"
    files, extra = [], []
    try:
        for i, item in enumerate(media["items"]):
            ext = "mp4" if item["type"] == "video" else "jpg"
            files.append((await download(item["url"], _path(event, f"{stamp}_{i}.{ext}")), item))
        if len(files) == 1:
            path, item = files[0]
            attrs, thumb = None, None
            if item["type"] == "video":
                attrs = [types.DocumentAttributeVideo(duration=int(item.get("duration") or 0), w=item.get("width") or 0,
                                                      h=item.get("height") or 0, supports_streaming=True)]
                if item.get("thumb"):
                    try:
                        thumb = await download(item["thumb"], _path(event, f"{stamp}_t.jpg"))
                        extra.append(thumb)
                    except Exception:
                        thumb = None
            await event.client.send_file(event.chat_id, path, caption=caption, attributes=attrs, thumb=thumb, supports_streaming=True)
        else:
            for n, group in enumerate(client.functions.chunks([p for p, _ in files], 10)):
                await event.client.send_file(event.chat_id, group, caption=caption if n == 0 else None)
    finally:
        for path in [p for p, _ in files] + extra:
            if os.path.exists(path):
                os.remove(path)


def _err(error):
    key = str(error)
    if key == "nosession":
        return "**֍ Stories And Highlights Need A Session.**\nUse `INLogin <SessionID>`."
    if key == "nostory":
        return "**֍ No Active Story Was Found.**"
    if key == "notuser":
        return "**֍ The User Was Not Found.**"
    hint = "\n\n💡 Instagram Limited The Server IP. Save An Optional Session With `INLogin <SessionID>` To Use The Mobile API." if re.search(r"403|429|empty|missing|no session", key) else ""
    return f"**֍ Could Not Download.** The Post Is Private Or Deleted, Or Instagram Limited The Request.\n`{key[:200]}`{hint}"


def _sid(event):
    return event.client.DB.get_key(SESSION_KEY)


async def run(event, coro):
    try:
        await coro
    except Exception as e:
        await event.edit(_err(e))


# ----------------------------------------------------------------- actions
async def handle_post(event, code, link):
    media = await get_post(code, _sid(event))
    await event.edit(f"**֍ Downloading** ( `{len(media['items'])}` ) **File(s) ...**")
    await send_media(event, media, _caption(media, link))
    await event.delete()


async def handle_stories(event, target):
    stories = await get_stories(target, _sid(event))
    await event.edit(f"**֍ Downloading** ( `{len(stories)}` ) **Story ...**")
    for media in stories:
        await send_media(event, media, _caption(media))
    await event.delete()


async def handle_user(event, username):
    user = await get_profile(username)
    if not user:
        return await event.edit(_err("notuser"))
    posts = user.get("edge_owner_to_timeline_media") or {}
    flags = ("🔒 Private" if user.get("is_private") else "🌐 Public") + (" · ✅ Verified" if user.get("is_verified") else "")
    cap = (f"**֍ Name:** `{user.get('full_name') or '—'}`\n**֍ Username:** `{user.get('username')}`\n"
           f"**֍ ID:** `{user.get('id', '—')}`\n**֍ Followers:** `{(user.get('edge_followed_by') or {}).get('count', '?')}`\n"
           f"**֍ Following:** `{(user.get('edge_follow') or {}).get('count', '?')}`\n**֍ Posts:** `{posts.get('count', '?')}`\n"
           f"**{flags}**\n")
    if user.get("category_name"):
        cap += f"**֍ Category:** `{user['category_name']}`\n"
    if user.get("external_url"):
        cap += f"**֍ Link:** {user['external_url']}\n"
    if user.get("biography"):
        cap += f"\n**֍ Bio:**\n{user['biography']}"
    pic = user.get("profile_pic_url_hd") or user.get("profile_pic_url")
    if pic:
        path = await download(pic, _path(event, f"inuser{int(time.time())}.jpg"))
        try:
            await event.client.send_file(event.chat_id, path, caption=cap[:1020])
        finally:
            os.remove(path)
        await event.delete()
    else:
        await event.edit(cap)


async def handle_pic(event, username):
    user = await get_profile(username)
    pic = user and (user.get("profile_pic_url_hd") or user.get("profile_pic_url"))
    if not pic:
        return await event.edit(_err("notuser"))
    path = await download(pic, _path(event, f"inpic{int(time.time())}.jpg"))
    try:
        await event.client.send_file(event.chat_id, path, caption=f"**֍ @{username}**")
    finally:
        os.remove(path)
    await event.delete()


async def handle_posts(event, username, count):
    user = await get_profile(username)
    if not user:
        return await event.edit(_err("notuser"))
    edges = (user.get("edge_owner_to_timeline_media") or {}).get("edges") or []
    if user.get("is_private"):
        return await event.edit("**֍ This Account Is Private.**")
    if not edges:
        return await event.edit("**֍ No Post Was Found (Or Instagram Does Not List Posts Without Login).**")
    for edge in edges[:count]:
        node = edge["node"]
        code = node.get("shortcode")
        try:
            media = await get_post(code, _sid(event))
        except InstaError:
            media = normalize_media(node)
            media["user"] = media["user"] or username
        await send_media(event, media, _caption(media, f"https://www.instagram.com/p/{code}/"))
    await event.delete()


async def handle_audio(event, code):
    media = await get_post(code, _sid(event))
    video = next((i for i in media["items"] if i["type"] == "video"), None)
    if not video:
        return await event.edit("**֍ This Post Has No Video.**")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return await event.edit("**֍ FFmpeg Is Not Installed.**")
    stamp = int(time.time() * 1000)
    src, dst = _path(event, f"inaud{stamp}.mp4"), _path(event, f"inaud{stamp}.mp3")
    try:
        await download(video["url"], src)
        proc = await asyncio.create_subprocess_exec(ffmpeg, "-y", "-i", src, "-vn", "-acodec", "libmp3lame", "-q:a", "2", dst,
                                                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        await proc.wait()
        if not os.path.exists(dst):
            return await event.edit("**֍ Audio Extraction Failed.**")
        attrs = [types.DocumentAttributeAudio(duration=int(video.get("duration") or 0), title=f"{media['user']} - {code}", performer=media["user"])]
        await event.client.send_file(event.chat_id, dst, caption=f"**֍ Audio Of** `{code}`", attributes=attrs)
    finally:
        for p in (src, dst):
            if os.path.exists(p):
                os.remove(p)
    await event.delete()


async def handle_caption(event, code):
    media = await get_post(code, _sid(event))
    text = media["caption"] or "—"
    tags = " ".join(sorted(set(re.findall(r"#\w+", text))))
    mentions = " ".join(sorted(set(re.findall(r"@[\w.]+", text))))
    out = f"**֍ Caption** (@{media['user']}):\n\n{text}"
    if tags:
        out += f"\n\n**#️⃣ Hashtags:**\n{tags}"
    if mentions:
        out += f"\n\n**֍ Mentions:**\n{mentions}"
    await event.edit(out[:4000], link_preview=False)


async def handle_thumb(event, code):
    media = await get_post(code, _sid(event))
    url = media["items"][0].get("thumb") or media["items"][0]["url"]
    path = await download(url, _path(event, f"inthumb{int(time.time())}.jpg"))
    try:
        await event.client.send_file(event.chat_id, path, caption=_caption(media, f"https://www.instagram.com/p/{code}/"))
    finally:
        os.remove(path)
    await event.delete()


# ----------------------------------------------------------------- commands
def _start(event, coro):
    asyncio.create_task(run(event, coro))


@client.Command(command=r"IN (.*)")
async def instasmart(event):
    await event.edit(client.STRINGS["wait"])
    text = event.pattern_match.group(1)
    kind, value = parse_target(text)
    if kind == "post":
        _start(event, handle_post(event, value, text.strip()))
    elif kind in ("story", "highlight"):
        _start(event, handle_stories(event, (kind, value)))
    elif kind == "user":
        _start(event, handle_user(event, value))
    else:
        await event.edit("**֍ The Link Or Username Is Invalid.**")


@client.Command(command=r"INPost (.*)")
async def instapostdl(event):
    await event.edit(client.STRINGS["wait"])
    text = event.pattern_match.group(1)
    kind, value = parse_target(text)
    if kind != "post":
        return await event.edit("**֍ The Post Or Reel Link Is Invalid.**")
    _start(event, handle_post(event, value, text.strip()))


@client.Command(command=r"INStory (.*)")
async def instastorydl(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind == "user":
        kind, value = "story", (value, None)
    if kind != "story":
        return await event.edit("**֍ The Story Link Or Username Is Invalid.**")
    _start(event, handle_stories(event, (kind, value)))


@client.Command(command=r"INHigh (.*)")
async def instahighlight(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "highlight":
        return await event.edit("**֍ The Highlight Link Is Invalid.**")
    _start(event, handle_stories(event, (kind, value)))


@client.Command(command=r"INUser (.*)")
async def instauserinfo(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "user":
        return await event.edit(_err("notuser"))
    _start(event, handle_user(event, value))


@client.Command(command=r"INPic (.*)")
async def instapic(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "user":
        return await event.edit(_err("notuser"))
    _start(event, handle_pic(event, value))


@client.Command(command=r"INPosts (\S+)(?: (\d+))?")
async def instaposts(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "user":
        return await event.edit(_err("notuser"))
    count = max(1, min(int(event.pattern_match.group(2) or 5), 12))
    _start(event, handle_posts(event, value, count))


@client.Command(command=r"INAudio (.*)")
async def instaaudio(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "post":
        return await event.edit("**֍ The Link Is Invalid.**")
    _start(event, handle_audio(event, value))


@client.Command(command=r"INCaption (.*)")
async def instacaption(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "post":
        return await event.edit("**֍ The Link Is Invalid.**")
    _start(event, handle_caption(event, value))


@client.Command(command=r"INThumb (.*)")
async def instathumb(event):
    await event.edit(client.STRINGS["wait"])
    kind, value = parse_target(event.pattern_match.group(1))
    if kind != "post":
        return await event.edit("**֍ The Link Is Invalid.**")
    _start(event, handle_thumb(event, value))


@client.Command(command=r"INLogin (.*)")
async def instalogin(event):
    await event.edit(client.STRINGS["wait"])
    sessionid = event.pattern_match.group(1).strip()
    try:
        js = await _get_json("https://i.instagram.com/api/v1/accounts/current_user/?edit=true", {"User-Agent": APP_UA}, sessionid)
        name = js["user"]["username"]
    except Exception:
        return await event.edit("**֍ The Session ID Is Invalid.**")
    event.client.DB.set_key(SESSION_KEY, sessionid)
    await event.edit(f"**֍ The Session Of** `{name}` **Was Saved. (Only For Stories And Highlights)**")


@client.Command(command=r"INLogout")
async def instalogout(event):
    event.client.DB.del_key(SESSION_KEY)
    await event.edit("**֍ The Instagram Session Was Deleted.**")
