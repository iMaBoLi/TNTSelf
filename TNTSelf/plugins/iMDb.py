from TNTSelf import client
from telethon import Button
from bs4 import BeautifulSoup
from urllib.parse import quote
import aiohttp
import asyncio
import json
import os
import re
import secrets
import time


__NAME__ = "iMDb"
__INFO__ = {
    "Help": "Search IMDb titles and view detailed movie or TV information, ratings, cast and posters.",
    "Help_fa": "جستجوی فیلم و سریال در IMDb همراه با امتیاز، داستان، عوامل، بازیگران و پوستر.",
    "Commands": {
        "{CMD}SiMDb <Query>": {
            "Help": "Search IMDb for movies and TV shows.",
            "Help_fa": "جستجوی فیلم‌ها و سریال‌ها در IMDb.",
            "Input": {"<Query>": "Movie or TV title"},
        },
        "{CMD}iMDb <Title ID>": {
            "Help": "Open detailed IMDb information using a title ID such as tt0133093.",
            "Help_fa": "نمایش اطلاعات کامل با شناسه عنوان IMDb مانند tt0133093.",
            "Input": {"<Title ID>": "IMDb title identifier"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notsearch": "**{STR} No IMDb results found for:** ( `{}` )",
    "searching": "🔎 **Searching IMDb...**",
    "searchs": "**__{STR} IMDb search results for__** ( `{}` )",
    "notfound": "No title details were found for this IMDb ID.",
    "invalidid": "Send a valid IMDb title ID, for example tt0133093.",
}
CACHE_TTL = 900
_CACHE = {}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def _cached(key):
    item = _CACHE.get(key)
    if item and time.time() - item[0] < CACHE_TTL:
        return item[1]
    return None


def _store(key, value):
    _CACHE[key] = (time.time(), value)
    if len(_CACHE) > 200:
        oldest = sorted(_CACHE, key=lambda item: _CACHE[item][0])[:50]
        for key in oldest:
            _CACHE.pop(key, None)


async def _json(session, url):
    async with session.get(url, headers=HEADERS) as response:
        if response.status != 200:
            return None
        return await response.json(content_type=None)


async def _search(session, query):
    key = "search:" + query.lower()
    cached = _cached(key)
    if cached is not None:
        return cached
    url = f"https://v3.sg.media-imdb.com/suggestion/x/{quote(query)}.json?includeVideos=1"
    data = await _json(session, url)
    results = []
    for item in (data or {}).get("d", []):
        title_id = item.get("id", "")
        if not title_id.startswith("tt") or item.get("qid") == "name":
            continue
        image = item.get("i") or {}
        results.append({
            "id": title_id,
            "title": item.get("l") or "Unknown title",
            "year": item.get("y") or "-",
            "kind": item.get("q") or item.get("qid") or "Title",
            "poster": image.get("imageUrl") or "",
        })
        if len(results) >= 10:
            break
    _store(key, results)
    return results


def _first_person(value):
    if isinstance(value, list):
        return ", ".join(str(item.get("name", "")) for item in value[:5] if isinstance(item, dict))
    if isinstance(value, dict):
        return value.get("name", "")
    return str(value or "")


def _duration(value):
    if not value:
        return "-"
    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(value))
    if not match:
        return str(value)
    hours, minutes, seconds = (int(x or 0) for x in match.groups())
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if seconds and not hours:
        parts.append(f"{seconds}s")
    return " ".join(parts) or "-"


async def _details(session, item):
    title_id = item["id"]
    cached = _cached("detail:" + title_id)
    if cached is not None:
        return cached
    detail = dict(item)
    try:
        async with session.get(f"https://www.imdb.com/title/{title_id}/", headers=HEADERS) as response:
            if response.status == 200:
                html = await response.text(errors="ignore")
                soup = BeautifulSoup(html, "html.parser")
                for node in soup.find_all("script", type="application/ld+json"):
                    try:
                        payload = json.loads(node.string or node.get_text())
                    except (json.JSONDecodeError, TypeError):
                        continue
                    candidates = payload if isinstance(payload, list) else [payload]
                    for obj in candidates:
                        if not isinstance(obj, dict) or not obj.get("@type"):
                            continue
                        types = obj.get("@type")
                        if isinstance(types, list):
                            types = " ".join(types)
                        if not any(kind in str(types) for kind in ("Movie", "TVSeries", "TVEpisode", "TVMovie", "CreativeWork")):
                            continue
                        rating = obj.get("aggregateRating") or {}
                        detail.update({
                            "title": obj.get("name") or detail["title"],
                            "plot": obj.get("description") or "",
                            "year": str(obj.get("datePublished") or detail["year"])[:4],
                            "genres": obj.get("genre") or [],
                            "runtime": _duration(obj.get("duration")),
                            "rating": rating.get("ratingValue") or "-",
                            "votes": rating.get("ratingCount") or rating.get("reviewCount") or "-",
                            "director": _first_person(obj.get("director")),
                            "cast": _first_person(obj.get("actor")),
                            "poster": obj.get("image") or detail["poster"],
                            "content_rating": obj.get("contentRating") or "-",
                        })
                        break
                    if detail.get("plot"):
                        break
    except Exception:
        pass
    if isinstance(detail.get("genres"), str):
        detail["genres"] = [detail["genres"]]
    _store("detail:" + title_id, detail)
    return detail


def _caption(item):
    genres = item.get("genres") or []
    if not isinstance(genres, list):
        genres = [str(genres)]
    genres = ", ".join(str(x) for x in genres[:6]) or "-"
    plot = re.sub(r"\s+", " ", str(item.get("plot") or "Plot unavailable.")).strip()
    if len(plot) > 500:
        plot = plot[:497] + "..."
    title = item.get("title", "Unknown title")
    return (
        f"🎬 **{title}** ({item.get('year', '-')})\n"
        f"⭐ **IMDb:** {item.get('rating', '-')} / 10  ·  **Votes:** {item.get('votes', '-')}\n"
        f"🎭 **Type:** {item.get('kind', 'Title')}  ·  **Runtime:** {item.get('runtime', '-')}\n"
        f"🏷 **Genres:** {genres}\n"
        f"🎬 **Director:** {item.get('director', '-') or '-'}\n"
        f"👥 **Cast:** {item.get('cast', '-') or '-'}\n"
        f"🔞 **Certificate:** {item.get('content_rating', '-')}\n\n"
        f"📝 **Overview:** {plot}\n\n"
        f"🔗 [Open on IMDb](https://www.imdb.com/title/{item['id']}/)"
    )


async def _send_title(event, item):
    caption = _caption(item)
    poster = item.get("poster") or ""
    if poster.startswith("https://") or poster.startswith("http://"):
        path = os.path.join(event.client.PATH, "IMDB-" + secrets.token_hex(6) + ".jpg")
        try:
            timeout = aiohttp.ClientTimeout(total=20, connect=10)
            async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
                async with session.get(poster) as response:
                    if response.status == 200 and response.content_type.startswith("image/"):
                        data = await response.content.read(6 * 1024 * 1024 + 1)
                        if len(data) <= 6 * 1024 * 1024:
                            with open(path, "wb") as output:
                                output.write(data)
            if os.path.exists(path):
                await event.client.send_file(event.chat_id, path, caption=caption[:1024])
                return
        except Exception:
            pass
        finally:
            if os.path.exists(path):
                os.remove(path)
    await event.client.send_message(event.chat_id, caption[:4000], link_preview=False)


@client.Command(command=r"SiMDb (.+)", limitCmd=10)
async def imdbsearch(event):
    query = event.pattern_match.group(1).strip()[:100]
    await event.edit(client.getstrings(STRINGS)["searching"])
    try:
        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
            results = await _search(session, query)
            if not results:
                return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
            semaphore = asyncio.Semaphore(4)

            async def fetch(item):
                async with semaphore:
                    return await _details(session, item)

            detailed = await asyncio.gather(*(fetch(item) for item in results))
        await event.delete()
        for item in detailed:
            await _send_title(event, item)
        await event.client.send_message(event.chat_id, client.getstrings(STRINGS)["searchs"].format(query))
    except Exception as exc:
        client.LOGS.warning("IMDb search failed: %s", type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))


@client.Command(command=r"iMDb (tt\d+)", limitCmd=10)
async def imdbdetail(event):
    title_id = event.pattern_match.group(1).strip()
    await event.edit(client.getstrings(STRINGS)["searching"])
    try:
        timeout = aiohttp.ClientTimeout(total=25, connect=10)
        async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
            item = await _details(session, {"id": title_id, "title": title_id, "year": "-", "kind": "Title", "poster": ""})
        if not item.get("plot") and item.get("title") == title_id:
            return await event.edit(client.getstrings(STRINGS)["notfound"])
        await event.delete()
        await _send_title(event, item)
    except Exception as exc:
        client.LOGS.warning("IMDb detail failed for %s: %s", title_id, type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["notfound"])
