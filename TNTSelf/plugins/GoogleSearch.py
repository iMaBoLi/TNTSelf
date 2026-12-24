import asyncio
from googlesearch import search as GSearch
from TNTSelf import client

__NAME__ = "Google Search"
__INFO__ = {"Help": "Search The Web And Return Clickable Results With Concise Descriptions.", "Commands": {"{CMD}SGoogle <Text>": {"Help": "Search Google For A Query."}}}
client.HELP.update({__NAME__: __INFO__})

def _search(query):
    return [{"title": x.title or x.url, "url": x.url, "description": x.description or ""}
            for x in GSearch(query, advanced=True, num_results=8, sleep_interval=1)]

def _clean(value):
    # Characters that would break Kurigram markdown links.
    return " ".join(str(value).replace("[", "(").replace("]", ")").replace("*", "").replace("_", " ").replace("`", "'").split())

@client.Command(command=r"SGoogle\s+(.+)", limitCmd=8)
async def google(event):
    query = event.pattern_match.group(1).strip()
    await event.edit(client.STRINGS["wait"])
    try:
        results = await asyncio.to_thread(_search, query)
        if not results:
            return await event.edit("**֍ No Results Found.**")
        lines = ["**֍ GOOGLE SEARCH**", ""]
        for index, item in enumerate(results, 1):
            url = item["url"].replace(")", "%29")
            lines.append(f"{index}. [{_clean(item['title'])[:100]}]({url})")
            if item["description"]:
                lines.append(_clean(item["description"])[:220])
            lines.append("")
        await event.edit("\n".join(lines)[:3900], link_preview=False)
    except Exception as exc:
        await event.edit("**֍ Search Failed:** " + _clean(exc)[:160])
