from TNTSelf import client
import asyncio
import wikipedia

__NAME__ = "Wikipedia"
__INFO__ = {
    "Help": "To Search A Note On Wikipedia!",
    "Commands": {
        "{CMD}SWiki <Text>": {
            "Help": "To Search On Wikipedia",
            "Input": {"<Text>": "Text For Search"},
            "Note": "Start the text with a language code to search another edition, for example `fr:Paris`."
        },
        "{CMD}RWiki <Lang>": {
            "Help": "To Get A Random Article",
            "Input": {"<Lang>": "Optional language code (default en)"}
        },
        "{CMD}WikiOther <Text>": {
            "Help": "To List Other Matching Articles",
            "Input": {"<Text>": "Text For Search"}
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} The Wikipedia For** ( `{}` ) **Is Not Found!**",
    "info": "**{STR} Query:** ( `{}` )\n\n**{STR} Title:** ( `{}` )\n\n`{}`\n\n**[{STR} Read More]({})**",
    "random": "**{STR} Random Article:** ( `{}` )\n\n`{}`\n\n**[{STR} Read More]({})**",
    "disamb": "**{STR} The Query** ( `{}` ) **Is Ambiguous. Did You Mean:**\n\n{}",
    "other": "**{STR} Matches For** ( `{}` )**:**\n\n{}",
    "error": "**{STR} Wikipedia Error:** `{}`",
}

SUMMARY_LIMIT = 1500


def _safe(value):
    return str(value).replace("`", "'")


def split_lang(text):
    """`fr:Paris` -> ("fr", "Paris"); plain text uses English."""
    head, sep, tail = text.partition(":")
    if sep and 2 <= len(head) <= 3 and head.isalpha() and tail.strip():
        return head.lower(), tail.strip()
    return "en", text.strip()


def _lookup(query, lang):
    wikipedia.set_lang(lang)
    results = wikipedia.search(query, results=8)
    if not results:
        return "none", None
    ambiguous = []
    for title in results[:5]:
        try:
            page = wikipedia.page(title, auto_suggest=False)
            summary = page.summary
            if len(summary) > SUMMARY_LIMIT:
                summary = summary[:SUMMARY_LIMIT].rsplit(" ", 1)[0] + " ..."
            return "ok", (page.title, summary, page.url)
        except wikipedia.exceptions.DisambiguationError as exc:
            ambiguous = ambiguous or exc.options[:8]
        except wikipedia.exceptions.PageError:
            continue
    return ("disamb", ambiguous) if ambiguous else ("none", None)


def _random(lang):
    wikipedia.set_lang(lang)
    for _ in range(5):
        try:
            page = wikipedia.page(wikipedia.random(1), auto_suggest=False)
            return page.title, page.summary[:SUMMARY_LIMIT], page.url
        except (wikipedia.exceptions.PageError, wikipedia.exceptions.DisambiguationError):
            continue
    return None


@client.Command(command="SWiki (.+)")
async def wikisearch(event):
    await event.edit(client.STRINGS["wait"])
    lang, query = split_lang(event.pattern_match.group(1).strip())
    try:
        status, data = await asyncio.to_thread(_lookup, query, lang)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if status == "ok":
        title, summary, url = data
        return await event.edit(client.getstrings(STRINGS)["info"].format(_safe(query), _safe(title), _safe(summary), url))
    if status == "disamb":
        options = "\n".join(f"• `{_safe(option)}`" for option in data)
        return await event.edit(client.getstrings(STRINGS)["disamb"].format(_safe(query), options))
    await event.edit(client.getstrings(STRINGS)["not"].format(_safe(query)))


@client.Command(command="RWiki ?([a-zA-Z]{2,3})?")
async def wikirandom(event):
    await event.edit(client.STRINGS["wait"])
    lang = (event.pattern_match.group(1) or "en").lower()
    try:
        data = await asyncio.to_thread(_random, lang)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not data:
        return await event.edit(client.getstrings(STRINGS)["not"].format("random"))
    await event.edit(client.getstrings(STRINGS)["random"].format(_safe(data[0]), _safe(data[1]), data[2]))


@client.Command(command="WikiOther (.+)")
async def wikiother(event):
    await event.edit(client.STRINGS["wait"])
    lang, query = split_lang(event.pattern_match.group(1).strip())

    def search():
        wikipedia.set_lang(lang)
        return wikipedia.search(query, results=10)

    try:
        results = await asyncio.to_thread(search)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not results:
        return await event.edit(client.getstrings(STRINGS)["not"].format(_safe(query)))
    rows = "\n".join(f"**{i}.** `{_safe(title)}`" for i, title in enumerate(results, 1))
    await event.edit(client.getstrings(STRINGS)["other"].format(_safe(query), rows))
