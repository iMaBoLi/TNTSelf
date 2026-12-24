import asyncio
from google_play_scraper import app as play_app, search as play_search, exceptions
from pyrogram.types import InputMediaPhoto
from TNTSelf import client

__NAME__ = "Google Play"
__INFO__ = {"Help": "Search Play Store Apps And Inspect App Metadata, Ratings, Installs And Screenshots.", "Commands": {"{CMD}GPSearch <Name>": {"Help": "Search Google Play."}, "{CMD}GPInfo <App-ID>": {"Help": "Show App Details And Screenshots."}}}
client.HELP.update({__NAME__: __INFO__})

def _clean(value):
    return " ".join(str(value).replace("*", "").replace("_", " ").replace("`", "'").replace("[", "(").replace("]", ")").split())

@client.Command(command=r"GPSearch\s+(.+)")
async def searchapps(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1).strip()
    try:
        items = await asyncio.to_thread(play_search, query, n_hits=10)
        if not items:
            return await event.edit("**֍ No Apps Found.**")
        lines = [f"**֍ Google Play · {_clean(query)}**", ""]
        for index, item in enumerate(items, 1):
            lines.append(f"{index}. **{_clean(item.get('title', '—'))}**\n`{item.get('appId', '')}` · ⭐ {item.get('score') or '—'} · {item.get('installs', '—')} Installs")
        await event.edit("\n".join(lines)[:4000])
    except Exception as exc:
        await event.edit("**֍ Search Failed:** " + _clean(exc)[:160])

@client.Command(command=r"GPInfo\s+([A-Za-z0-9_.]+)")
async def appinfo(event):
    await event.edit(client.STRINGS["wait"])
    appid = event.pattern_match.group(1)
    try:
        data = await asyncio.to_thread(play_app, appid)
        free = "Free" if data.get("free") else f"{data.get('price', '—')} {data.get('currency', '')}"
        url = data.get("url") or "https://play.google.com/store/apps/details?id=" + appid
        head = (f"**֍ {_clean(data.get('title', '—'))}**\n`{appid}`\n\n"
                f"**֍ Rating:** {data.get('score') or '—'} · {data.get('ratings') or 0:,} Ratings · {data.get('reviews') or 0:,} Reviews\n"
                f"**֍ Installs:** {data.get('installs', '—')} · {free}\n"
                f"**֍ Genre:** {_clean(data.get('genre', '—'))} · {_clean(data.get('developer', '—'))}\n\n")
        tail = f"\n\n[App Page]({url})"
        # Telegram caption limit is 1024 characters.
        room = max(0, 1024 - len(head) - len(tail) - 1)
        desc = _clean(data.get("description") or "")
        desc = (desc[:room - 1] + "…") if len(desc) > room else desc
        caption = head + desc + tail
        if data.get("icon"):
            await event.client.send_photo(event.chat_id, data["icon"], caption=caption)
        else:
            await event.edit(caption[:4000])
        shots = (data.get("screenshots") or [])[:8]
        if len(shots) > 1:
            await event.client.send_media_group(event.chat_id, [InputMediaPhoto(x) for x in shots])
        elif shots:
            await event.client.send_photo(event.chat_id, shots[0])
        await event.delete()
    except exceptions.NotFoundError:
        await event.edit("**֍ No App Found With This ID.**")
    except Exception as exc:
        await event.edit("**֍ Could Not Fetch The App Details:** " + _clean(exc)[:180])
