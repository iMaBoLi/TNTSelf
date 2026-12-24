"""Send the new posts of RSS / Atom feeds to the chosen chats."""
import asyncio
import html
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from pyrogram import enums

from TNTSelf import client
from TNTSelf.functions import httpclient
from TNTSelf.theme import untouched

__NAME__ = "Feed"
__INFO__ = {
    "Help": "To Get New Posts Of Sites With RSS Feed!",
    "Commands": {
        "{CMD}AddFeed <Url> [Target]": {"Help": "To Add Site On Feed List", "Input": {"<Url>": "Feed Or Site Link", "[Target]": "Target Chat (Default: This Chat)"}},
        "{CMD}DelFeed <Number>": {"Help": "To Delete Site From Feed List"},
        "{CMD}FeedList": {"Help": "To Getting Feed List"},
        "{CMD}CleanFeedList": {"Help": "To Clean Feed List"},
        "{CMD}Feed <On-Off>": {"Help": "To Turn On-Off Feed"},
        "{CMD}SetFeedSleep <Time>": {"Help": "To Set Time Between Two Checks", "Input": {"<Time>": "Sleep Time ( 5-1440 )Minutes"}},
        "{CMD}FeedLast <Number>": {"Help": "To Send The Latest Post Of Feed Now"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfeed": "**{STR} The RSS Feed Is Not Found In This Link!**",
    "notchat": "**{STR} The Chat Was Not Found. Join It First!**",
    "already": "**{STR} This Site Is Alredy In Feed List!**",
    "limit": "**{STR} The Feed List Limit Is** ( `{}` )",
    "add": "**{STR} The Site** ( `{}` ) **Is Added To Feed List!**",
    "notin": "**{STR} The Site Not In Feed List!**",
    "del": "**{STR} The Site** ( `{}` ) **Is Deleted From Feed List!**",
    "empty": "**{STR} The Feed List Is Empty!**",
    "list": "**{STR} The Feed List:**",
    "clean": "**{STR} The Feed List Is Cleaned!**",
    "change": "**{STR} The Feed Has Been {}!**",
    "sleep": "**{STR} The Feed Sleep Was Set To** ( `{}` ) **Minutes!**",
    "sent": "**{STR} The Latest Post Is Sended!**",
    "error": "**{STR} The Post Is Not Sended!**\n**{STR} Error:** ( `{}` )",
}

KEY = "FEEDS"
MAX_FEEDS = 20
MAX_BYTES = 5 * 1024 * 1024
PER_CHECK = 5   # posts of one feed per check, older ones are skipped
SEEN_SIZE = 300


def load(app):
    return {"on": True, "sleep": 15, "checked": 0, "items": [], **(app.DB.get_key(KEY) or {})}


def save(app, data):
    app.DB.set_key(KEY, data)


def local(element):
    return element.tag.rsplit("}", 1)[-1].lower()


def child_text(element, *names):
    for name in names:
        for child in element:
            if local(child) == name:
                text = "".join(child.itertext()).strip()
                if text:
                    return text
    return ""


def plain(text, limit):
    text = " ".join(BeautifulSoup(text, "html.parser").get_text(" ").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def link_of(item):
    for child in item:
        if local(child) != "link":
            continue
        if child.get("href") and child.get("rel", "alternate") == "alternate":
            return child.get("href")
        if child.text and child.text.strip():
            return child.text.strip()
    guid = child_text(item, "guid", "id")
    return guid if guid.startswith("http") else ""


def download(url):
    with httpclient.get(url, stream=True, headers={"User-Agent": httpclient.USER_AGENT}) as response:
        response.raise_for_status()
        content = b""
        for chunk in response.iter_content(65536):
            content += chunk
            if len(content) > MAX_BYTES:
                raise ValueError("The Feed Is Too Large")
        return response.url, content


def fetch(url, discover=True):
    """(feed url, feed title, entries) of a feed link, or of a site that names its feed."""
    final, content = download(url)
    try:
        root = ET.fromstring(content.strip())
    except ET.ParseError:
        root = None
    if root is None or local(root) not in ("rss", "feed", "rdf"):
        link = None
        if discover:
            link = BeautifulSoup(content, "html.parser").find(
                "link", type=re.compile(r"application/(rss|atom)\+xml", re.I), href=True)
        if not link:
            raise ValueError("Not A Feed")
        return fetch(urljoin(final, link["href"]), discover=False)
    head = root if local(root) == "feed" else next((c for c in root if local(c) == "channel"), root)
    entries = []
    for item in root.iter():
        if local(item) not in ("item", "entry"):
            continue
        link = link_of(item)
        link = urljoin(final, link) if link else ""
        title = plain(child_text(item, "title"), 200)
        ident = child_text(item, "guid", "id") or link or title
        if ident:
            entries.append({"id": ident[:300], "title": title or "-", "link": link,
                            "summary": plain(child_text(item, "description", "summary", "content"), 400)})
    return final, plain(child_text(head, "title"), 80) or url, entries


async def send(app, feed, entry):
    lines = ["<b>֍ New Post!</b>", "",
             f"<b>֍ Feed:</b> {html.escape(feed['title'])}",
             f"<b>֍ Title:</b> {html.escape(entry['title'])}"]
    if entry["summary"]:
        lines += ["", f"<blockquote>{html.escape(entry['summary'])}</blockquote>"]
    if entry["link"]:
        lines.append(f'<a href="{html.escape(entry["link"])}"><b>֍ Get Full Content</b></a>')
    with untouched():
        await app.send_message(feed["target"], "\n".join(lines), parse_mode=enums.ParseMode.HTML)


async def check(app):
    data = load(app)
    if not data["on"] or not data["items"] or time.time() - data["checked"] < data["sleep"] * 60:
        return
    data["checked"] = time.time()
    save(app, data)
    results = await asyncio.gather(*(asyncio.to_thread(fetch, feed["url"]) for feed in data["items"]),
                                   return_exceptions=True)
    for feed, result in zip(data["items"], results):
        if isinstance(result, BaseException):
            update = {"error": str(result)[:150]}
        else:
            entries, seen = result[2], set(feed["seen"])
            new = [entry for entry in entries if entry["id"] not in seen][:PER_CHECK]
            unsent, error, count = {entry["id"] for entry in new}, None, feed["count"]
            for entry in reversed(new):  # feeds list the newest first
                try:
                    await send(app, feed, entry)
                except Exception as exc:
                    error = str(exc)[:150]
                    break
                unsent.discard(entry["id"])
                count += 1
                await asyncio.sleep(2)
            ids = [entry["id"] for entry in entries if entry["id"] not in unsent]
            update = {"seen": list(dict.fromkeys(ids + feed["seen"]))[:max(SEEN_SIZE, len(ids))],
                      "count": count, "error": error}
        # The list may have changed while working: only store this feed's state.
        current = load(app)
        for item in current["items"]:
            if (item["url"], item["target"]) == (feed["url"], feed["target"]):
                item.update(update)
        save(app, current)


async def check_feeds():
    apps = list(client.clients.values())
    for app, result in zip(apps, await asyncio.gather(*(check(app) for app in apps), return_exceptions=True)):
        if isinstance(result, BaseException):
            client.LOGS.warning("Feed job of %s failed: %s", app.me.id, result)


client.scheduler.add_job(check_feeds, "interval", seconds=60, id="feeds", replace_existing=True)


@client.Command(command=r"AddFeed\s+(\S+)(?:\s+(\S+))?", allowedits=False)
async def feed_add(event):
    app = event.client
    url, value = event.pattern_match.groups()
    if not re.match(r"(?i)https?://", url):
        url = "https://" + url
    try:
        target = event.chat_id
        if value:
            target = re.sub(r"^(?:https?://)?t\.me/", "@", value).rstrip("/")
            target = int(target) if target.lstrip("-").isdigit() else target
        chat = await app.get_chat(target)
    except Exception:
        return await event.edit(client.getstrings(STRINGS)["notchat"])
    try:
        url, title, entries = await asyncio.to_thread(fetch, url)
    except Exception as exc:
        client.LOGS.info("Feed %s is not readable: %s", url, exc)
        return await event.edit(client.getstrings(STRINGS)["notfeed"])
    data = load(app)
    if any(f["url"] == url and f["target"] == chat.id for f in data["items"]):
        return await event.edit(client.getstrings(STRINGS)["already"])
    if len(data["items"]) >= MAX_FEEDS:
        return await event.edit(client.getstrings(STRINGS)["limit"].format(MAX_FEEDS))
    # Posts that are already there count as seen: only new ones are sent.
    data["items"].append({"url": url, "title": title, "target": chat.id,
                          "to": chat.title or chat.first_name or "Saved Messages",
                          "seen": [entry["id"] for entry in entries], "count": 0, "error": None})
    save(app, data)
    await event.edit(client.getstrings(STRINGS)["add"].format(title))


@client.Command(command=r"DelFeed\s+(\d+)")
async def feed_del(event):
    data, number = load(event.client), int(event.pattern_match.group(1))
    if not 1 <= number <= len(data["items"]):
        return await event.edit(client.getstrings(STRINGS)["notin"])
    feed = data["items"].pop(number - 1)
    save(event.client, data)
    await event.edit(client.getstrings(STRINGS)["del"].format(feed["title"]))


@client.Command(command="FeedList")
async def feed_list(event):
    data = load(event.client)
    if not data["items"]:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    lines = [client.getstrings(STRINGS)["list"], ""]
    for number, feed in enumerate(data["items"], 1):
        lines += [f"`#{number}` **{feed['title']} → {feed['to']}**",
                  f"▪️ `{feed['url']}` - `{feed['count']}` **Posts**"]
        if feed["error"]:
            lines.append(f"⚠️ `{feed['error']}`")
    state = client.STRINGS["On"] if data["on"] else client.STRINGS["Off"]
    lines += ["", f"**{client.STR} Feed:** ( `{state}` )", f"**{client.STR} Check Every:** ( `{data['sleep']}m` )"]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command="CleanFeedList")
async def feed_clean(event):
    save(event.client, {**load(event.client), "items": []})
    await event.edit(client.getstrings(STRINGS)["clean"])


@client.Command(command=r"Feed\s+(On|Off)")
async def feed_power(event):
    value = event.pattern_match.group(1).lower() == "on"
    save(event.client, {**load(event.client), "on": value})
    await event.edit(client.getstrings(STRINGS)["change"].format(client.STRINGS["On"] if value else client.STRINGS["Off"]))


@client.Command(command=r"SetFeedSleep\s+(\d+)")
async def feed_sleep(event):
    value = max(5, min(int(event.pattern_match.group(1)), 1440))
    save(event.client, {**load(event.client), "sleep": value})
    await event.edit(client.getstrings(STRINGS)["sleep"].format(value))


@client.Command(command=r"FeedLast\s+(\d+)", allowedits=False)
async def feed_last(event):
    data, number = load(event.client), int(event.pattern_match.group(1))
    if not 1 <= number <= len(data["items"]):
        return await event.edit(client.getstrings(STRINGS)["notin"])
    feed = data["items"][number - 1]
    try:
        entries = (await asyncio.to_thread(fetch, feed["url"]))[2]
        if not entries:
            return await event.edit(client.getstrings(STRINGS)["notfeed"])
        await send(event.client, feed, entries[0])
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:150]))
    await event.edit(client.getstrings(STRINGS)["sent"])
