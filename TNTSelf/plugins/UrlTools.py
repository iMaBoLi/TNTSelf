import asyncio
import re
from urllib.parse import urlparse

import requests
from TNTSelf.functions import httpclient

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Url Tools"
__INFO__ = {
    "Help": "To Shorten Long Links, Open Short Links To See Where They Go And Clean Tracking Parts From A Link!",
    "Commands": {
        "{CMD}Short <Link> [Alias]": {
            "Help": "To Make A Short Link With is.gd",
            "Input": {"<Link>": "Long Link", "[Alias]": "Custom Short Name ( Optional, 5-30 Letters Or Digits )"},
            "Reply": ["Text"]
        },
        "{CMD}Unshort <Link>": {
            "Help": "To Follow A Short Link And Show Every Redirect And The Final Address",
            "Input": {"<Link>": "Short Link"},
            "Reply": ["Text"]
        },
        "{CMD}CleanUrl <Link>": {
            "Help": "To Remove Tracking Parts ( Utm_, Fbclid, Gclid, Igshid ... ) From A Link",
            "Input": {"<Link>": "Link With Tracking Parts"},
            "Reply": ["Text"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TNTSelf/1.15"}
URL = re.compile(r"https?://[^\s]+", re.I)
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|dclid|msclkid|igshid|igsh|mc_cid|mc_eid|yclid|ref_src|ref_url|si|feature|spm|_hsenc|_hsmi|s|t)$", re.I)


def link_of(event, raw):
    if raw:
        raw = raw.strip()
        if not raw.lower().startswith(("http://", "https://")):
            raw = "https://" + raw
        return raw
    if event.reply_message:
        match = URL.search(event.reply_message.text or event.reply_message.caption or "")
        if match:
            return match.group(0)
    return None


def shorten(link, alias):
    params = {"format": "json", "url": link}
    if alias:
        params["shorturl"] = alias
    data = httpclient.get("https://is.gd/create.php", params=params, headers=HEADERS, timeout=(8, 15)).json()
    if "shorturl" not in data:
        raise ValueError(data.get("errormessage", "failed"))
    return data["shorturl"]


def trace(link):
    hops = []
    current = link
    for _ in range(12):
        response = httpclient.get(current, headers=HEADERS, allow_redirects=False, stream=True, timeout=(8, 12))
        status = response.status_code
        response.close()
        hops.append((status, current))
        location = response.headers.get("Location")
        if status not in (301, 302, 303, 307, 308) or not location:
            break
        current = requests.compat.urljoin(current, location)
    return hops


def strip_tracking(link):
    parsed = urlparse(link)
    kept = [p for p in parsed.query.split("&") if p and not TRACKING.match(p.split("=")[0])]
    return parsed._replace(query="&".join(kept)).geturl()


@client.Command(command=r"Short(?: (\S+))?(?: ([A-Za-z0-9_]{5,30}))?", limitCmd=20)
async def short(event):
    link = link_of(event, event.pattern_match.group(1))
    if not link:
        return await event.edit(hbold("❌ Write A Link Or Reply To A Message That Has One."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        result = await asyncio.to_thread(shorten, link, event.pattern_match.group(2))
        await event.edit(hbold(f"🔗 SHORT LINK\n\n{result}\n\n֍ Original: {link}"[:4000]), parse_mode="html", link_preview=False)
    except Exception as exc:
        await event.edit(hbold("֍ Could Not Shorten The Link: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"Unshort(?: (\S+))?", limitCmd=20)
async def unshort(event):
    link = link_of(event, event.pattern_match.group(1))
    if not link:
        return await event.edit(hbold("❌ Write A Link Or Reply To A Message That Has One."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        hops = await asyncio.to_thread(trace, link)
        lines = ["🔎 LINK TRACE", ""]
        for index, (status, url) in enumerate(hops, 1):
            lines.append(f"{index}. [{status}] {url}")
        lines += ["", f"֍ Final: {hops[-1][1]}", f"֍ Redirects: {len(hops) - 1}"]
        await event.edit(hbold("\n".join(lines)[:4000]), parse_mode="html", link_preview=False)
    except Exception as exc:
        await event.edit(hbold("֍ Could Not Open The Link: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"CleanUrl(?: (\S+))?")
async def cleanurl(event):
    link = link_of(event, event.pattern_match.group(1))
    if not link:
        return await event.edit(hbold("❌ Write A Link Or Reply To A Message That Has One."), parse_mode="html")
    cleaned = strip_tracking(link)
    note = "Nothing To Remove." if cleaned == link else f"Removed {len(link) - len(cleaned)} Characters."
    await event.edit(hbold(f"🧼 CLEAN LINK\n\n{cleaned}\n\n{note}"), parse_mode="html", link_preview=False)
