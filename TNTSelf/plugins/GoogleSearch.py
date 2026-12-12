import asyncio
from googlesearch import search as GSearch
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Google Search"
__INFO__ = {"Help": "Search the web and return concise, clickable results.", "Help_fa": "جستجوی وب و نمایش نتایج کوتاه و قابل کلیک.", "Commands": {"{CMD}SGoogle <Text>": {"Help": "Search Google for a query.", "Help_fa": "جستجوی عبارت در گوگل."}}}
client.HELP.update({__NAME__: __INFO__})

def _search(query):
    return [{"title": item.title or item.url, "url": item.url, "description": item.description or ""} for item in GSearch(query, advanced=True, num_results=8)]

@client.Command(command=r"SGoogle\s+(.+)", limitCmd=8)
async def google_search(event):
    query = event.pattern_match.group(1).strip()
    await event.edit(client.STRINGS["wait"])
    try:
        results = await asyncio.to_thread(_search, query)
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        if not results: return await event.edit("نتیجه‌ای پیدا نشد." if fa else "No results found.")
        lines = ["🔎 **نتایج جستجو**" if fa else "🔎 **WEB SEARCH RESULTS**", ""]
        for index, item in enumerate(results, 1):
            lines.append(f"{index}. [{item['title']}]({item['url']})")
            if item["description"]: lines.append(item["description"].replace("\n", " ")[:220])
            lines.append("")
        await event.edit("\n".join(lines)[:3900], link_preview=False)
    except Exception as exc:
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        await event.edit(("خطا در جستجو: " if fa else "Search failed: ") + str(exc)[:180])
