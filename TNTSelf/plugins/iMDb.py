from TNTSelf import client
from bs4 import BeautifulSoup
from urllib.parse import quote
import aiohttp
import asyncio
import json
import re
import time


__NAME__ = "iMDb"
__INFO__ = {
    "Help": "Search IMDb titles and show detailed movie or TV information.",
    "Help_fa": "جستجوی فیلم و سریال در IMDb و نمایش اطلاعات کامل.",
    "Commands": {
        "{CMD}SiMDb <Query>": {
            "Help": "Search movies and TV shows.",
            "Help_fa": "جستجوی فیلم و سریال.",
            "Input": {"<Query>": "Movie or TV title"},
        },
        "{CMD}iMDb <Title ID>": {
            "Help": "Get full details by IMDb ID, e.g. tt0133093.",
            "Help_fa": "دریافت اطلاعات با شناسه IMDb مانند tt0133093.",
            "Input": {"<Title ID>": "IMDb title identifier"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notsearch": "🔎 No IMDb results found for: `{}`",
    "searching": "🔎 **Searching IMDb...**",
    "notfound": "No title details were found for this IMDb ID.",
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
    if len(_CACHE) > 250:
        for old in sorted(_CACHE, key=lambda k: _CACHE[k][0])[:60]:
            _CACHE.pop(old, None)


async def _json(session, url):
    async with session.get(url, headers=HEADERS) as response:
        if response.status != 200:
            return None
        return await response.json(content_type=None)


async def _search(session, query):
    key = "search:" + query.casefold()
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
        if len(results) >= 7:
            break
    _store(key, results)
    return results


def _people(value, limit=8):
    if isinstance(value, list):
        return ", ".join(
            str(x.get("name") or x.get("alternateName") or "")
            for x in value[:limit] if isinstance(x, dict)
        )
    if isinstance(value, dict):
        return str(value.get("name") or "")
    return str(value or "")


def _duration(value):
    if not value:
        return "-"
    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(value))
    if not match:
        return str(value)
    h, m, s = (int(x or 0) for x in match.groups())
    return " ".join(x for x in (f"{h}h" if h else "", f"{m}m" if m else "", f"{s}s" if s and not h else "") if x) or "-"


def _objects(payload):
    if isinstance(payload, list):
        for value in payload:
            yield from _objects(value)
    elif isinstance(payload, dict):
        graph = payload.get("@graph")
        if isinstance(graph, (list, dict)):
            yield from _objects(graph)
        if payload.get("@type") or payload.get("name"):
            yield payload
        for key in ("mainEntity", "subjectOf", "itemListElement"):
            if key in payload and isinstance(payload[key], (dict, list)):
                yield from _objects(payload[key])


def _meta(soup, *names):
    for name in names:
        node = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
        if node and node.get("content"):
            return node["content"].strip()
    return ""


async def _details(session, item):
    title_id = item["id"]
    cached = _cached("detail:" + title_id)
    if cached is not None:
        return cached
    detail = {
        "id": title_id, "title": item.get("title") or title_id,
        "year": item.get("year") or "-", "kind": item.get("kind") or "Title",
        "poster": item.get("poster") or "", "plot": "", "genres": [],
        "runtime": "-", "rating": "-", "votes": "-", "director": "",
        "cast": "", "writer": "", "creator": "", "content_rating": "",
        "country": "", "language": "", "date": "",
    }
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
                    for obj in _objects(payload):
                        types = obj.get("@type", [])
                        types = [types] if isinstance(types, str) else types
                        if not any(t in ("Movie", "TVSeries", "TVEpisode", "TVMovie", "TVMiniSeries", "CreativeWork") for t in types):
                            continue
                        rating = obj.get("aggregateRating") or {}
                        image = obj.get("image") or detail["poster"]
                        if isinstance(image, list):
                            image = image[0] if image else ""
                        if isinstance(image, dict):
                            image = image.get("url") or ""
                        genres = obj.get("genre") or []
                        detail.update({
                            "title": obj.get("name") or detail["title"],
                            "plot": obj.get("description") or detail["plot"],
                            "date": obj.get("datePublished") or "",
                            "year": str(obj.get("datePublished") or detail["year"])[:4],
                            "genres": genres if isinstance(genres, list) else [genres],
                            "runtime": _duration(obj.get("duration")),
                            "rating": rating.get("ratingValue") or detail["rating"],
                            "votes": rating.get("ratingCount") or rating.get("reviewCount") or detail["votes"],
                            "director": _people(obj.get("director")),
                            "cast": _people(obj.get("actor")),
                            "writer": _people(obj.get("creator") if isinstance(obj.get("creator"), list) else obj.get("author")),
                            "creator": _people(obj.get("creator")),
                            "poster": image or detail["poster"],
                            "content_rating": obj.get("contentRating") or "",
                            "country": _people(obj.get("countryOfOrigin")),
                            "language": _people(obj.get("inLanguage")),
                        })
                        break
                    if detail["plot"] and detail["rating"] != "-":
                        break
                # Metadata fallback: IMDb sometimes ships useful OG tags when JSON-LD is absent.
                detail["plot"] = detail["plot"] or _meta(soup, "og:description", "description")
                detail["poster"] = detail["poster"] or _meta(soup, "og:image")
                detail["title"] = detail["title"] if detail["title"] != title_id else (_meta(soup, "og:title") or title_id)
                if detail["title"].endswith(" - IMDb"):
                    detail["title"] = detail["title"][:-7].strip()
    except Exception as exc:
        client.LOGS.debug("IMDb detail fetch failed for %s: %s", title_id, type(exc).__name__)
    if isinstance(detail["genres"], str):
        detail["genres"] = [detail["genres"]]
    _store("detail:" + title_id, detail)
    return detail


def _format(item, index=None):
    genres = item.get("genres") or []
    if not isinstance(genres, list):
        genres = [genres]
    genres = ", ".join(str(x) for x in genres[:6]) or "-"
    plot = re.sub(r"\s+", " ", str(item.get("plot") or "Not available.")).strip()
    if len(plot) > 420:
        plot = plot[:417] + "..."
    prefix = f"**{index}. **" if index is not None else ""
    return (
        f"{prefix}🎬 **{item.get('title', 'Unknown')}** ({item.get('year', '-')})\n"
        f"🆔 **IMDb ID:** `{item['id']}`\n"
        f"⭐ **Rating:** {item.get('rating', '-')} / 10  ·  **Votes:** {item.get('votes', '-')}\n"
        f"🎭 **Type:** {item.get('kind', '-')}  ·  **Runtime:** {item.get('runtime', '-')}\n"
        f"🏷 **Genres:** {genres}\n"
        f"🎬 **Director:** {item.get('director') or '-'}\n"
        f"✍️ **Writer:** {item.get('writer') or '-'}\n"
        f"👥 **Cast:** {item.get('cast') or '-'}\n"
        f"🔞 **Certificate:** {item.get('content_rating') or '-'}\n"
        f"🌍 **Country:** {item.get('country') or '-'}  ·  **Language:** {item.get('language') or '-'}\n"
        f"📝 **Overview:** {plot}\n"
        f"🖼 [Poster]({item.get('poster')}) · [IMDb page](https://www.imdb.com/title/{item['id']}/)"
    )


@client.Command(command=r"SiMDb (.+)", limitCmd=10)
async def imdbsearch(event):
    query = event.pattern_match.group(1).strip()[:100]
    await event.edit(client.getstrings(STRINGS)["searching"])
    try:
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
            results = await _search(session, query)
            if not results:
                return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
            semaphore = asyncio.Semaphore(4)

            async def fetch(item):
                async with semaphore:
                    return await _details(session, item)

            detailed = await asyncio.gather(*(fetch(item) for item in results))
        blocks = [_format(item, i) for i, item in enumerate(detailed, 1)]
        message = f"🔎 **IMDb results for:** `{query}`\n\n" + "\n\n━━━━━━━━━━━━━━\n\n".join(blocks)
        if len(message) > 4000:
            message = message[:3980].rsplit("\n", 1)[0] + "\n\n…"
        await event.edit(message, link_preview=False)
    except Exception as exc:
        client.LOGS.warning("IMDb search failed: %s", type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))


@client.Command(command=r"iMDb (tt\d+)", limitCmd=10)
async def imdbdetail(event):
    title_id = event.pattern_match.group(1).strip()
    await event.edit(client.getstrings(STRINGS)["searching"])
    try:
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
            item = await _details(session, {"id": title_id, "title": title_id, "year": "-", "kind": "Title", "poster": ""})
        if item.get("title") == title_id and not item.get("plot") and not item.get("poster"):
            return await event.edit(client.getstrings(STRINGS)["notfound"])
        await event.edit(_format(item), link_preview=False)
    except Exception as exc:
        client.LOGS.warning("IMDb detail failed for %s: %s", title_id, type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["notfound"])
