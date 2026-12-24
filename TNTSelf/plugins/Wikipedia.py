from TNTSelf import client
import asyncio
import aiohttp
import html

__NAME__ = "Wikipedia"
__INFO__ = {
    "Help": "Search And Read Wikipedia Articles In Any Language.",
    "Commands": {
        "{CMD}Wiki <Query>": {
            "Help": "Search Wikipedia And Show A Summary With Image.",
            "Input": {"<Query>": "Article Title Or Search Terms"},
            "Note": "Prefix With A Language Code, e.g. `fr:Paris` Or `de:Berlin`.",
        },
        "{CMD}WikiSearch <Query>": {
            "Help": "List Matching Article Titles.",
        },
        "{CMD}WikiRandom [Lang]": {
            "Help": "Get A Random Article.",
            "Input": {"[Lang]": "Language Code (Default En)"},
        },
        "{CMD}WikiLangs": {
            "Help": "List Supported Language Codes.",
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} No Article Found For** ( `{}` ).",
    "info": "**{STR} {}**\n\n{}\n\n**[{STR} Read More]({})**",
    "random": "**{STR} Random Article:** ( `{}` )\n\n{}\n\n**[{STR} Read More]({})**",
    "search": "**{STR} Matches For** ( `{}` )**:**\n\n{}",
    "error": "**{STR} Wikipedia Error:** `{}`",
    "langs": "**{STR} Common Language Codes:**\n\n{}",
}

SUMMARY_LIMIT = 1800
LANGS = {
    "en": "English", "fa": "Persian", "fr": "French", "de": "German", "es": "Spanish",
    "it": "Italian", "ru": "Russian", "ar": "Arabic", "tr": "Turkish", "ja": "Japanese",
    "zh": "Chinese", "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "sv": "Swedish",
}

API = "https://{lang}.wikipedia.org/api/rest_v1"


def split_lang(text):
    head, sep, tail = text.partition(":")
    if sep and 2 <= len(head) <= 3 and head.isalpha() and tail.strip():
        return head.lower(), tail.strip()
    return "en", text.strip()


def _safe(value):
    return str(value).replace("`", "'")


async def _fetch_summary(lang, title):
    url = f"{API.format(lang=lang)}/page/summary/{title}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers={"User-Agent": "TNTSelf"}) as r:
            if r.status == 404:
                return None
            if r.status >= 400:
                raise Exception(f"HTTP {r.status}")
            return await r.json()


async def _search(lang, query):
    url = f"https://{lang}.wikipedia.org/w/api.php"
    params = {"action": "opensearch", "search": query, "limit": 10, "namespace": 0, "format": "json"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params, headers={"User-Agent": "TNTSelf"}) as r:
            if r.status >= 400:
                return []
            data = await r.json()
            return data[1] if isinstance(data, list) and len(data) > 1 else []


async def _random(lang):
    url = f"{API.format(lang=lang)}/page/random/summary"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers={"User-Agent": "TNTSelf"}) as r:
            if r.status >= 400:
                return None
            return await r.json()


def _clean(text):
    text = html.unescape(text or "")
    if len(text) > SUMMARY_LIMIT:
        text = text[:SUMMARY_LIMIT].rsplit(" ", 1)[0] + " ..."
    return text


@client.Command(command="Wiki (.+)")
async def wiki(event):
    await event.edit(client.STRINGS["wait"])
    lang, query = split_lang(event.pattern_match.group(1).strip())
    try:
        data = await _fetch_summary(lang, query)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not data or data.get("type") == "disambiguation":
        # try search first result
        try:
            results = await _search(lang, query)
        except Exception:
            results = []
        if results:
            try:
                data = await _fetch_summary(lang, results[0])
            except Exception:
                data = None
        if not data:
            return await event.edit(client.getstrings(STRINGS)["not"].format(_safe(query)))
    title = data.get("title", query)
    extract = _clean(data.get("extract", ""))
    url = (data.get("content_urls") or {}).get("desktop", {}).get("page", f"https://{lang}.wikipedia.org/wiki/{title}")
    thumb = (data.get("thumbnail") or {}).get("source")
    text = client.getstrings(STRINGS)["info"].format(_safe(title), extract, _safe(title), url)
    if thumb:
        text = f"{text}\n\n![thumb]({thumb})"
    await event.edit(text)


@client.Command(command="WikiSearch (.+)")
async def wikisearch(event):
    await event.edit(client.STRINGS["wait"])
    lang, query = split_lang(event.pattern_match.group(1).strip())
    try:
        results = await _search(lang, query)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not results:
        return await event.edit(client.getstrings(STRINGS)["not"].format(_safe(query)))
    rows = "\n".join(f"**{i}.** `{_safe(t)}`" for i, t in enumerate(results, 1))
    await event.edit(client.getstrings(STRINGS)["search"].format(_safe(query), rows))


@client.Command(command="WikiRandom ?([a-zA-Z]{2,3})?")
async def wikirandom(event):
    await event.edit(client.STRINGS["wait"])
    lang = (event.pattern_match.group(1) or "en").lower()
    try:
        data = await _random(lang)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not data:
        return await event.edit(client.getstrings(STRINGS)["not"].format("random"))
    title = data.get("title", "random")
    extract = _clean(data.get("extract", ""))
    url = (data.get("content_urls") or {}).get("desktop", {}).get("page", "")
    await event.edit(client.getstrings(STRINGS)["random"].format(_safe(title), extract, _safe(title), url))


@client.Command(command="WikiLangs")
async def wikilangs(event):
    await event.edit(client.STRINGS["wait"])
    rows = "\n".join(f"`{code}` - {name}" for code, name in LANGS.items())
    await event.edit(client.getstrings(STRINGS)["langs"].format(rows))
