"""Wallpaper and photo finder: one search over many free sources, in full resolution.

No key needed: Wallhaven, Openverse, Wikimedia Commons, NASA, Cleveland Museum of Art,
Bing daily photo and Lorem Picsum. Unsplash and Pixabay join in when their keys are
already saved (.SetUnsplashKey / .SetPixabayKey).
"""
from __future__ import annotations

import asyncio
import os
import random
import re
import secrets
import shutil
from collections import OrderedDict
from itertools import zip_longest

from PIL import Image, ImageOps

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import httpclient

__NAME__ = "Wallpaper"
__INFO__ = {
    "Help": "Search High Quality Wallpapers And Photos From Many Free Sources.",
    "Commands": {
        "{CMD}Wall <text>": {"Help": "Search Wallpapers And Browse Them With Filters (English Or Persian).",
                             "Input": {"<text>": "For Example: Mountain Night"}},
        "{CMD}WallPhone <text>": {"Help": "Search Portrait Wallpapers For Phones."},
        "{CMD}WallDesk <text>": {"Help": "Search Wide Wallpapers For Desktops."},
        "{CMD}WallGet <1-10> <text>": {"Help": "Download Several Photos At Once, Original Quality Files."},
        "{CMD}WallRandom [text]": {"Help": "One Random High Quality Wallpaper."},
        "{CMD}WallDaily": {"Help": "Photos Of The Day From The Last Week."},
        "{CMD}WallFav [number]": {"Help": "Saved Wallpapers, Or Download One Of Them."},
    },
}
client.HELP.update({__NAME__: __INFO__})

UA = "TNTSelf/1.0 (https://github.com/iMaBoLi/TNTSelf)"
MAX_BYTES = 45 * 1024 * 1024
SHAPES = ("any", "phone", "desk", "square")
SHAPE_NAMES = {"any": "Any Shape", "phone": "📱 Phone", "desk": "🖥 Desktop", "square": "⬜ Square"}
QUALITIES = (0, 1920, 3840)
QUALITY_NAMES = {0: "Any Size", 1920: "HD+", 3840: "4K+"}
_STATE = OrderedDict()
_DOWNLOADS = asyncio.Semaphore(3)


class WallError(Exception):
    """A message that is safe to show to the user."""


# ------------------------------------------------------------------ sources
async def _json(url, params=None):
    response = await httpclient.aget(url, params=params, headers={"User-Agent": UA}, timeout=(8, 25))
    response.raise_for_status()
    return response.json()


def _item(source, url, preview=None, width=0, height=0, title="", author="", page=""):
    return {"source": source, "url": url, "preview": preview or url, "w": int(width or 0), "h": int(height or 0),
            "title": str(title or "")[:90], "author": str(author or "")[:60], "page": page or url}


async def _wallhaven(query, shape):
    params = {"q": query, "purity": "100", "categories": "111", "sorting": "relevance", "atleast": "1280x720"}
    if shape == "phone":
        params.update(ratios="portrait", atleast="720x1280")
    elif shape == "desk":
        params["ratios"] = "landscape"
    elif shape == "square":
        params["ratios"] = "1x1"
    data = await _json("https://wallhaven.cc/api/v1/search", params)
    return [_item("Wallhaven", r["path"], r["thumbs"].get("original"), r["dimension_x"], r["dimension_y"],
                  page=r.get("url")) for r in data.get("data", [])]


async def _openverse(query, shape):
    params = {"q": query, "page_size": 20, "mature": "false", "size": "large"}
    aspect = {"phone": "tall", "desk": "wide", "square": "square"}.get(shape)
    if aspect:
        params["aspect_ratio"] = aspect
    data = await _json("https://api.openverse.org/v1/images/", params)
    return [_item("Openverse", r["url"], r.get("thumbnail"), r.get("width"), r.get("height"), r.get("title"),
                  r.get("creator"), r.get("foreign_landing_url")) for r in data.get("results", [])]


async def _commons(query, shape):
    data = await _json("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": 1280})
    if "error" in data:
        raise WallError("Wikimedia Is Busy")
    result = []
    for page in sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") in ("image/jpeg", "image/png") and info.get("width", 0) >= 1200:
            result.append(_item("Wikimedia", info["url"], info.get("thumburl"), info["width"], info["height"],
                                page["title"].removeprefix("File:").rsplit(".", 1)[0],
                                page=info.get("descriptionurl")))
    return result


async def _nasa(query, shape):
    data = await _json("https://images-api.nasa.gov/search", {"q": query, "media_type": "image", "page_size": 30})
    result = []
    for entry in data.get("collection", {}).get("items", []):
        links = {link.get("rel"): link for link in entry.get("links", []) if link.get("render") == "image"}
        best = links.get("canonical")
        if not best:
            continue
        meta = (entry.get("data") or [{}])[0]
        preview = next((l["href"] for l in entry["links"] if l["href"].endswith("~medium.jpg")), None)
        result.append(_item("NASA", best["href"], preview or (links.get("preview") or {}).get("href"),
                            best.get("width"), best.get("height"), meta.get("title"), meta.get("center"),
                            f"https://images.nasa.gov/details/{meta.get('nasa_id', '')}"))
    return result


async def _cleveland(query, shape):
    data = await _json("https://openaccess-api.clevelandart.org/api/artworks/",
                       {"q": query, "has_image": 1, "cc0": 1, "limit": 20, "fields": "title,url,images,creators"})
    result = []
    for art in data.get("data", []):
        images = art.get("images") or {}
        best, web = images.get("print") or images.get("web"), images.get("web") or {}
        if best:
            creator = (art.get("creators") or [{}])[0].get("name", "")
            result.append(_item("Cleveland Museum", best["url"], web.get("url"), best.get("width"),
                                best.get("height"), art.get("title"), creator, art.get("url")))
    return result


async def _unsplash(query, shape, key):
    params = {"query": query, "per_page": 30, "content_filter": "high", "client_id": key}
    orientation = {"phone": "portrait", "desk": "landscape", "square": "squarish"}.get(shape)
    if orientation:
        params["orientation"] = orientation
    data = await _json("https://api.unsplash.com/search/photos", params)
    return [_item("Unsplash", r["urls"]["full"], r["urls"].get("regular"), r.get("width"), r.get("height"),
                  r.get("alt_description"), r["user"].get("name"), r.get("links", {}).get("html"))
            for r in data.get("results", [])]


async def _pixabay(query, shape, key):
    data = await _json("https://pixabay.com/api/", {"key": key, "q": query[:100], "per_page": 30,
                                                    "image_type": "photo", "safesearch": "true"})
    result = []
    for r in data.get("hits", []):
        url = r.get("largeImageURL")
        if url:  # the free API serves at most 1280px, so report that size, not the original
            width, height = r.get("imageWidth", 0), r.get("imageHeight", 0)
            scale = min(1, 1280 / max(width, height, 1))
            result.append(_item("Pixabay", url, r.get("webformatURL"), width * scale, height * scale,
                                r.get("tags"), r.get("user"), r.get("pageURL")))
    return result


async def _bing():
    data = await _json("https://www.bing.com/HPImageArchive.aspx",
                       {"format": "js", "idx": 0, "n": 8, "mkt": "en-US"})
    return [_item("Bing Daily", f"https://www.bing.com{r['urlbase']}_UHD.jpg",
                  f"https://www.bing.com{r['urlbase']}_1920x1080.jpg", 3840, 2160, r.get("title"),
                  r.get("copyright"), r.get("copyrightlink")) for r in data.get("images", [])]


async def _picsum():
    data = await _json("https://picsum.photos/v2/list", {"page": random.randint(1, 30), "limit": 30})
    return [_item("Picsum", r["download_url"], f"https://picsum.photos/id/{r['id']}/1280/853",
                  r["width"], r["height"], author=r.get("author"), page=r.get("url")) for r in data]


async def _search(app, query, shape="any"):
    """Ask every source at once; a broken source only drops its own results."""
    jobs = [_wallhaven(query, shape), _openverse(query, shape), _commons(query, shape),
            _nasa(query, shape), _cleveland(query, shape)]
    if key := app.DB.get_key("UNSPLASH_APIKEY"):
        jobs.append(_unsplash(query, shape, key))
    if key := app.DB.get_key("PIXABAY_APIKEY"):
        jobs.append(_pixabay(query, shape, key))
    answers = await asyncio.gather(*jobs, return_exceptions=True)
    for answer in answers:
        if isinstance(answer, BaseException):
            # Only the type: request errors can carry API keys inside the URL.
            client.LOGS.warning("Wallpaper source failed: %s", type(answer).__name__)
    lists = [a for a in answers if isinstance(a, list)]
    seen, merged = set(), []
    for row in zip_longest(*lists):
        for item in row:
            if item and item["url"] not in seen:
                seen.add(item["url"])
                merged.append(item)
    if not merged:
        raise WallError("Nothing Found. Try Other Words.")
    return merged


async def _english(query):
    if not re.search(r"[\u0600-\u06ff]", query):
        return query
    try:
        translated, _ = await client.functions.tr_translate(query, "en")
        return translated.strip() or query
    except Exception:
        return query


def _matches(item, shape, quality):
    w, h = item["w"], item["h"]
    if (shape != "any" or quality) and not (w and h):
        return False
    if quality and max(w, h) < quality:
        return False
    if shape == "phone":
        return h > w * 1.2
    if shape == "desk":
        return w > h * 1.3
    if shape == "square":
        return 0.9 <= w / h <= 1.1
    return True


# ------------------------------------------------------------------ download
def _fetch(url, base):
    with httpclient.SESSION.get(url, stream=True, headers={"User-Agent": UA}, timeout=(10, 40)) as response:
        if response.status_code != 200:
            raise WallError(f"The Image Server Answered {response.status_code}.")
        kind = response.headers.get("Content-Type", "").split(";")[0]
        if not kind.startswith("image/"):
            raise WallError("That Link Is Not An Image.")
        ext = {"image/png": ".png", "image/webp": ".webp", "image/tiff": ".tif"}.get(kind, ".jpg")
        size = 0
        with open(base + ext, "wb") as output:
            for chunk in response.iter_content(256 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise WallError("This Image Is Larger Than 45 MB.")
                output.write(chunk)
    return base + ext


def _as_photo(path):
    """Fit Telegram's photo limits; the untouched original is sent with 'Original file'."""
    target = os.path.splitext(path)[0] + "_photo.jpg"
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((2560, 2560), Image.LANCZOS)
        image.save(target, "JPEG", quality=95)
    return target


def _caption(item):
    title = re.sub(r"[\[\]`*_]", " ", item["title"]).strip() or "Wallpaper"
    size = f" · `{item['w']}×{item['h']}`" if item["w"] else ""
    author = re.sub(r"[\[\]`*_]", " ", item["author"]).strip()
    lines = [f"**🖼 {title}**", f"{item['source']}{size}"]
    if author:
        lines.append(f"👤 {author}")
    lines.append(f"[Source Page]({item['page']})")
    return "\n".join(lines)


async def _send(app, chat, items, original=True, reply_to=None):
    """Download ``items`` and send them; returns how many were sent."""
    folder = os.path.join(app.PATH, "wall", secrets.token_hex(5))
    os.makedirs(folder, exist_ok=True)

    async def one(number, item):
        async with _DOWNLOADS:
            path = await asyncio.to_thread(_fetch, item["url"], os.path.join(folder, f"wall_{number}"))
            if not original:
                path = await asyncio.to_thread(_as_photo, path)
            return path, _caption(item)

    try:
        results = await asyncio.gather(*(one(n, i) for n, i in enumerate(items, 1)), return_exceptions=True)
        ready = [r for r in results if isinstance(r, tuple)]
        if not ready:
            error = results[0]
            raise error if isinstance(error, WallError) else WallError("The Download Failed. Try Another Photo.")
        if len(ready) == 1:
            await app.send_file(chat, ready[0][0], caption=ready[0][1], force_document=original, reply_to=reply_to)
        else:
            await app.send_file(chat, [p for p, _ in ready], caption=[c for _, c in ready],
                                force_document=original, reply_to=reply_to)
        return len(ready)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# ------------------------------------------------------------------ views
def _new_state(chat, title, items, shape="any"):
    token = secrets.token_hex(3)
    _STATE[token] = {"chat": chat, "title": title, "items": items, "pos": 0, "shape": shape,
                     "quality": 0, "source": "all"}
    while len(_STATE) > 100:
        _STATE.popitem(last=False)
    return token


def _visible(state):
    return [i for i in state["items"] if _matches(i, state["shape"], state["quality"])
            and state["source"] in ("all", i["source"])]


def _btn(o, label, *parts, style="primary"):
    return Button.inline(label, data=":".join(["TP", str(o), "WP", *map(str, parts)]), style=style)


def view(o, token):
    state = _STATE[token]
    items = _visible(state)
    filters_row = [
        _btn(o, SHAPE_NAMES[state["shape"]], "shape", token),
        _btn(o, QUALITY_NAMES[state["quality"]], "quality", token),
        _btn(o, "All Sources" if state["source"] == "all" else state["source"], "source", token),
    ]
    close = [_btn(o, "🎲 Shuffle", "shuffle", token), _btn(o, "Close", "close", token, style="danger")]
    if not items:
        return f"**{state['title']}**\n\nNo Photo Matches These Filters.", [filters_row, close]
    state["pos"] %= len(items)
    item = items[state["pos"]]
    # An invisible link makes Telegram show the picture with the text.
    text = f"[\u200b]({item['preview']})**{state['title']}**  `{state['pos'] + 1}/{len(items)}`\n\n{_caption(item)}"
    rows = [
        [_btn(o, "◀️", "prev", token), _btn(o, "▶️", "next", token)],
        [_btn(o, "🖼 Send Photo", "photo", token, style="success"), _btn(o, "📁 Original File", "file", token, style="success")],
        [_btn(o, "❤️ Save", "fav", token), _btn(o, "📦 Next 10 Files", "album", token)],
        filters_row,
        close,
    ]
    return text, rows


def _saved(app):
    value = app.DB.get_key("WALL_FAVS")
    return value if isinstance(value, list) else []


@client.Callback(data=r"^TP:(\d+):WP:([a-z]+):([0-9a-f]+)$")
async def wall_callback(event):
    owner, action = int(event.data_match.group(1)), str(event.data_match.group(2))
    token = str(event.data_match.group(3))
    if action == "close":
        _STATE.pop(token, None)
        return await event.edit("**֍ Wallpaper Finder Closed.**")
    state = _STATE.get(token)
    if not state:
        return await event.answer("This Search Expired. Run The Command Again.", alert=True)
    app, chat, items = event.user, state["chat"], _visible(state)
    if action in ("photo", "file", "album", "fav"):
        if not items:
            return await event.answer("No Photo Selected.")
        item = items[state["pos"] % len(items)]
        if action == "fav":
            entry = {k: item[k] for k in ("source", "url", "preview", "w", "h", "title", "author", "page")}
            app.DB.set_key("WALL_FAVS", [entry, *[e for e in _saved(app) if e["url"] != item["url"]]][:40])
            return await event.answer("Saved. See It With WallFav.")
        await event.answer("Downloading…")
        chosen = items[state["pos"]:state["pos"] + 10] if action == "album" else [item]
        try:
            await _send(app, chat, chosen, original=action != "photo")
        except WallError as error:
            await app.send_message(chat, f"**֍ ⚠️ Error:** {error}")
        except Exception as error:
            client.LOGS.warning("Wallpaper send failed", exc_info=True)
            await app.send_message(chat, f"**֍ ⚠️ Could Not Send The Photo: {type(error).__name__}**")
        return
    if action == "next":
        state["pos"] += 1
    elif action == "prev":
        state["pos"] -= 1
    elif action == "shuffle":
        random.shuffle(state["items"])
        state["pos"] = 0
    elif action == "shape":
        state.update(shape=SHAPES[(SHAPES.index(state["shape"]) + 1) % len(SHAPES)], pos=0)
    elif action == "quality":
        state.update(quality=QUALITIES[(QUALITIES.index(state["quality"]) + 1) % len(QUALITIES)], pos=0)
    elif action == "source":
        names = ["all", *dict.fromkeys(i["source"] for i in state["items"])]
        state.update(source=names[(names.index(state["source"]) + 1) % len(names)], pos=0)
    text, rows = view(owner, token)
    await event.answer()
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^WP:([0-9a-f]+)$")
async def wall_inline(event):
    token = str(event.pattern_match.group(1))
    if token not in _STATE:
        return await event.answer([event.builder.article("Expired", text="**֍ This Search Expired.**")], cache_time=0)
    text, rows = view(event.sender_id, token)
    await event.answer([event.builder.article("Wallpapers", text=text, buttons=rows)], cache_time=0)


# ------------------------------------------------------------------ commands
async def _run(event, work):
    await event.edit(client.STRINGS["wait"])
    try:
        await work()
    except WallError as error:
        await event.edit(f"**֍ ⚠️ Error:** {error}")
    except Exception as error:
        client.LOGS.warning("Wallpaper command failed", exc_info=True)
        await event.edit(f"**֍ ⚠️ Wallpaper Error: {type(error).__name__}**")


async def _open(event, title, items, shape="any"):
    token = _new_state(event.chat_id, title, items, shape)
    if not _visible(_STATE[token]):
        _STATE[token]["shape"] = "any"
    try:
        result = await event.client.inline_query(client.bot.me.username, f"WP:{token}")
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception:
        client.LOGS.warning("Wallpaper inline panel failed", exc_info=True)
        lines = [f"**{title}**", ""]
        lines += [f"• [{i['source']} {i['w']}×{i['h']}]({i['url']})" for i in items[:10]]
        await event.edit("\n".join(lines), link_preview=False)


async def _start(event, shape):
    async def work():
        query = event.pattern_match.group(1).strip()[:80]
        items = await _search(event.client, await _english(query), shape)
        await _open(event, re.sub(r"[\[\]`*_]", " ", query), items, shape)
    await _run(event, work)


@client.Command(command=r"Wall\s+(.+)")
async def wall(event):
    await _start(event, "any")


@client.Command(command=r"WallPhone\s+(.+)")
async def wall_phone(event):
    await _start(event, "phone")


@client.Command(command=r"WallDesk\s+(.+)")
async def wall_desk(event):
    await _start(event, "desk")


@client.Command(command=r"WallGet\s+(10|[1-9])\s+(.+)", limitCmd=60)
async def wall_get(event):
    async def work():
        count = int(event.pattern_match.group(1))
        query = await _english(event.pattern_match.group(2).strip()[:80])
        items = await _search(event.client, query)
        items = [i for i in items if _matches(i, "any", 1920)] or items
        await _send(event.client, event.chat_id, items[:count], reply_to=event.reply_to_message_id)
        await event.delete()
    await _run(event, work)


@client.Command(command=r"WallRandom(?:\s+(.+))?", limitCmd=30)
async def wall_random(event):
    async def work():
        query = (event.pattern_match.group(1) or "").strip()[:80]
        if query:
            items = await _search(event.client, await _english(query))
        else:
            items = await _picsum()
        items = [i for i in items if _matches(i, "any", 1920)] or items
        await _send(event.client, event.chat_id, [random.choice(items)], original=False,
                    reply_to=event.reply_to_message_id)
        await event.delete()
    await _run(event, work)


@client.Command(command=r"WallDaily")
async def wall_daily(event):
    async def work():
        await _open(event, "Photos Of The Day", await _bing())
    await _run(event, work)


@client.Command(command=r"WallFav(?:\s+(\d+))?")
async def wall_fav(event):
    number = event.pattern_match.group(1)
    saved = _saved(event.client)
    if number:
        async def work():
            if not 1 <= int(number) <= len(saved):
                raise WallError("No Saved Wallpaper With That Number.")
            await _send(event.client, event.chat_id, [saved[int(number) - 1]])
            await event.delete()
        return await _run(event, work)
    if not saved:
        return await event.edit("**֍ ❤️ No Saved Wallpapers Yet.**")
    lines = ["**❤️ Saved Wallpapers**", ""]
    lines += [f"{n}. [{e['source']} {e['w']}×{e['h']}]({e['page']})" for n, e in enumerate(saved[:25], 1)]
    lines.append(f"\nDownload With `{client.CMD}WallFav <number>`")
    await event.edit("\n".join(lines)[:4000], link_preview=False)
