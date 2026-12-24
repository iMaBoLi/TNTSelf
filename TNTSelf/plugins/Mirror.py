"""Send the posts of source channels to your own channel, with filters and translation."""
import asyncio
import re

from pyrogram import enums

from TNTSelf import client
from TNTSelf.functions.translate import tr_translate
from TNTSelf.theme import untouched

__NAME__ = "Mirror"
__INFO__ = {
    "Help": "To Setting Mirror Channels Posts!",
    "Commands": {
        "{CMD}MirrorAdd <Source> [Target]": {"Help": "To Add Channel On Mirror List", "Input": {"<Source>": "Username, Link Or ID", "[Target]": "Target Chat (Default: This Chat)"}},
        "{CMD}MirrorList": {"Help": "To Getting Mirror List"},
        "{CMD}MirrorDel <Number-All>": {"Help": "To Delete Route From Mirror List"},
        "{CMD}MirrorOn <Number>": {"Help": "To Turn On Mirror Route"},
        "{CMD}MirrorOff <Number>": {"Help": "To Turn Off Mirror Route"},
        "{CMD}MirrorInclude <Number> <A|B-Clear>": {"Help": "To Set Include Words (Only Posts With These Words)"},
        "{CMD}MirrorExclude <Number> <A|B-Clear>": {"Help": "To Set Exclude Words (Skip Posts With These Words)"},
        "{CMD}MirrorTranslate <Number> <Lang-Off>": {"Help": "To Set Translate Language (fa, en, ...)"},
        "{CMD}MirrorMode <Number> <Copy-Forward>": {"Help": "To Set Mirror Send Mode"},
        "{CMD}MirrorMedia <Number> <All-Text-Media>": {"Help": "To Set Mirror Posts Type"},
        "{CMD}MirrorReplace <Number> <Old => New-Clear>": {"Help": "To Set Replace Text On Posts"},
        "{CMD}MirrorNoLinks <Number> <On-Off>": {"Help": "To Turn On-Off Remove Links And Usernames"},
        "{CMD}MirrorFooter <Number> <Text-Off>": {"Help": "To Set Footer Text For Posts"},
        "{CMD}MirrorLast <Number> <Count>": {"Help": "To Mirror The Latest Old Posts", "Input": {"<Count>": "Posts Count ( 1-30 )"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "power": "**{STR} The Mirror Route** ( `{}` ) **Has Been {}!**",
    "notchat": "**{STR} The Chat Was Not Found. Join It First!**",
    "loop": "**{STR} This Mirror Route Would Make A Loop!**",
    "already": "**{STR} This Route Is Alredy In Mirror List!**",
    "limit": "**{STR} The Mirror List Limit Is** ( `{}` ) **Routes!**",
    "add": "**{STR} The Route** ( `{}` ) **Is Added To Mirror List:** ( `{} → {}` )",
    "empty": "**{STR} The Mirror List Is Empty!**",
    "list": "**{STR} The Mirror List:**",
    "notin": "**{STR} The Route Not In Mirror List!**",
    "del": "**{STR} The Route Is Deleted From Mirror List!**",
    "clean": "**{STR} The Mirror List Is Cleaned!**",
    "set": "**{STR} The Mirror Route** ( `{}` ) **{} Was Set To** ( `{}` )",
    "notvalid": "**{STR} The Value Is Not Valid!**",
    "replace": "**{STR} The Replace Text Must Be Like** ( `Old => New` )",
    "last": "**{STR} The Latest Posts Are Mirrored:** ( `{}` )",
}

KEY = "MIRROR"
ARABIC = str.maketrans("يك", "یک")
ALBUMS = set()  # (account, source, media group) being collected
TASKS = set()


def load(app):
    return app.DB.get_key(KEY) or []


def save(app, routes):
    app.DB.set_key(KEY, routes)


def normal(text):
    return str(text or "").translate(ARABIC).lower()


def body_of(message):
    return str(message.text or message.caption or "")


def wanted(route, messages):
    text = normal("\n".join(body_of(m) for m in messages))
    media = any(m.media and not m.web_page for m in messages)
    if (route["media"] == "Text" and media) or (route["media"] == "Media" and not media):
        return False
    if route["include"] and not any(normal(word) in text for word in route["include"]):
        return False
    return not any(normal(word) in text for word in route["exclude"])


def changes_text(route):
    return bool(route["translate"] or route["footer"] or route["replace"] or route["nolinks"])


async def rewrite(route, text):
    for old, new in route["replace"]:
        text = text.replace(old, new)
    if route["nolinks"]:
        text = re.sub(r"(?:https?://|t\.me/|www\.)\S+|(?<!\w)@\w{4,}", "", text)
        text = re.sub(r"[ \t]+\n", "\n", text).strip()
    if route["translate"] and text:
        try:
            text, _ = await tr_translate(text, route["translate"])
        except Exception as exc:
            client.LOGS.warning("Mirror translation failed: %s", exc)
    if route["footer"]:
        text = f"{text}\n\n{route['footer']}".strip()
    return text


async def send(app, route, messages):
    """Mirror one post, or one album, to the target of the route."""
    source, target, first = route["source"], route["target"], messages[0]
    with untouched():
        if route["mode"] == "Forward":
            return await app.forward_messages(target, source, [m.id for m in messages])
        if len(messages) > 1:
            options = {}
            if changes_text(route):
                captions = [body_of(m) for m in messages]
                index = next((i for i, caption in enumerate(captions) if caption), 0)
                captions[index] = (await rewrite(route, captions[index]))[:1024]
                options["captions"] = captions
            return await app.copy_media_group(target, source, first.id, **options)
        if not changes_text(route):
            return await app.copy_message(target, source, first.id)
        text = await rewrite(route, body_of(first))
        if first.media and not first.web_page:
            return await app.copy_message(target, source, first.id, caption=text[:1024],
                                          parse_mode=enums.ParseMode.DISABLED)
        if text:
            return await app.send_message(target, text[:4096], parse_mode=enums.ParseMode.DISABLED)


async def mirror(app, source, messages):
    routes = load(app)
    changed = False
    for route in routes:
        if route["source"] != source or not route["on"] or not wanted(route, messages):
            continue
        try:
            await send(app, route, messages)
            route["count"] += 1
            route["error"] = None
        except Exception as exc:
            client.LOGS.warning("Mirror from %s failed: %s", source, exc)
            route["error"] = str(exc)[:150]
        changed = True
    if changed:
        # Settings may have changed while sending: only store the counters.
        current = load(app)
        results = {(r["source"], r["target"]): r for r in routes}
        for route in current:
            done = results.get((route["source"], route["target"]))
            if done:
                route["count"], route["error"] = done["count"], done["error"]
        save(app, current)


@client.Command(onlysudo=False, allowedits=False)
async def mirror_posts(event):
    app, source = event.client, event.chat_id
    if event.service or not any(r["source"] == source and r["on"] for r in load(app)):
        return
    if not event.media_group_id:
        return await mirror(app, source, [event])
    key = (app.me.id, source, event.media_group_id)
    if key in ALBUMS:
        return
    ALBUMS.add(key)

    async def album():
        try:
            await asyncio.sleep(3)  # let every part of the album arrive
            await mirror(app, source, await app.get_media_group(source, event.id))
        except Exception as exc:
            client.LOGS.warning("Mirror album failed: %s", exc)
        finally:
            ALBUMS.discard(key)

    task = asyncio.get_running_loop().create_task(album())
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)


async def find_chat(app, value):
    value = re.sub(r"^(?:https?://)?t\.me/", "@", value.strip()).rstrip("/")
    return await app.get_chat(int(value) if value.lstrip("-").isdigit() else value)


def loops(routes, source, target):
    """True when posts of ``target`` would end up in ``source`` again."""
    seen, queue = set(), [target]
    while queue:
        chat = queue.pop()
        if chat == source:
            return True
        if chat not in seen:
            seen.add(chat)
            queue += [r["target"] for r in routes if r["source"] == chat]
    return False


@client.Command(command=r"MirrorAdd\s+(\S+)(?:\s+(\S+))?")
async def mirror_add(event):
    app = event.client
    try:
        source = await find_chat(app, event.pattern_match.group(1))
        target_value = event.pattern_match.group(2)
        target = await find_chat(app, target_value) if target_value else await app.get_chat(event.chat_id)
    except Exception:
        return await event.edit(client.getstrings(STRINGS)["notchat"])
    routes = load(app)
    if loops(routes, source.id, target.id):
        return await event.edit(client.getstrings(STRINGS)["loop"])
    if any(r["source"] == source.id and r["target"] == target.id for r in routes):
        return await event.edit(client.getstrings(STRINGS)["already"])
    if len(routes) >= 30:
        return await event.edit(client.getstrings(STRINGS)["limit"].format(30))
    routes.append({"source": source.id, "from": source.title or source.first_name, "target": target.id,
                   "to": target.title or target.first_name or "Saved Messages", "on": True, "include": [],
                   "exclude": [], "translate": None, "mode": "Copy", "media": "All", "replace": [],
                   "nolinks": False, "footer": "", "count": 0, "error": None})
    save(app, routes)
    await event.edit(client.getstrings(STRINGS)["add"].format(len(routes), routes[-1]["from"], routes[-1]["to"]))


@client.Command(command="MirrorList")
async def mirror_list(event):
    routes = load(event.client)
    if not routes:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    lines = [client.getstrings(STRINGS)["list"], ""]
    for number, r in enumerate(routes, 1):
        extras = [r["mode"], r["media"]]
        extras += [f"Include: {', '.join(r['include'])}"] if r["include"] else []
        extras += [f"Exclude: {', '.join(r['exclude'])}"] if r["exclude"] else []
        extras += [f"Translate: {r['translate']}"] if r["translate"] else []
        extras += [f"Replaces: {len(r['replace'])}"] if r["replace"] else []
        extras += ["No Links"] if r["nolinks"] else []
        extras += ["Footer"] if r["footer"] else []
        lines += [f"`#{number}` {'🟢' if r['on'] else '🔴'} **{r['from']} → {r['to']}**",
                  f"▪️ `{' | '.join(extras)}` - `{r['count']}` **Posts**"]
        if r["error"]:
            lines.append(f"⚠️ `{r['error']}`")
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"MirrorDel\s+(\d+|All)")
async def mirror_del(event):
    routes, target = load(event.client), event.pattern_match.group(1)
    if target.lower() == "all":
        routes = []
        save(event.client, routes)
        return await event.edit(client.getstrings(STRINGS)["clean"])
    elif 1 <= int(target) <= len(routes):
        routes.pop(int(target) - 1)
    else:
        return await event.edit(client.getstrings(STRINGS)["notin"])
    save(event.client, routes)
    await event.edit(client.getstrings(STRINGS)["del"])


async def change(event, number, field, value, shown):
    routes = load(event.client)
    number = int(number)
    if not 1 <= number <= len(routes):
        return await event.edit(client.getstrings(STRINGS)["notin"])
    routes[number - 1][field] = value(routes[number - 1][field]) if callable(value) else value
    save(event.client, routes)
    if field == "on":
        return await event.edit(client.getstrings(STRINGS)["power"].format(number, shown))
    await event.edit(client.getstrings(STRINGS)["set"].format(number, field.title(), shown))


@client.Command(command=r"Mirror(On|Off)\s+(\d+)")
async def mirror_power(event):
    value = event.pattern_match.group(1).lower() == "on"
    await change(event, event.pattern_match.group(2), "on", value, client.STRINGS["On"] if value else client.STRINGS["Off"])


@client.Command(command=r"Mirror(Include|Exclude)\s+(\d+)\s+(.+)")
async def mirror_words(event):
    field, number, raw = event.pattern_match.groups()
    words = [] if raw.lower() == "clear" else [w.strip() for w in raw.split("|") if w.strip()]
    await change(event, number, field.lower(), words, ", ".join(words) or "None")


@client.Command(command=r"MirrorTranslate\s+(\d+)\s+([A-Za-z-]+)")
async def mirror_translate(event):
    number, lang = event.pattern_match.groups()
    value = None if lang.lower() == "off" else lang.lower()
    await change(event, number, "translate", value, value or "Off")


@client.Command(command=r"Mirror(Mode|Media)\s+(\d+)\s+(Copy|Forward|All|Text|Media)")
async def mirror_kind(event):
    field, number, value = [part.title() for part in event.pattern_match.groups()]
    if value not in (("Copy", "Forward") if field == "Mode" else ("All", "Text", "Media")):
        return await event.edit(client.getstrings(STRINGS)["notvalid"])
    await change(event, number, field.lower(), value, value)


@client.Command(command=r"MirrorReplace\s+(\d+)\s+([\s\S]+)")
async def mirror_replace(event):
    number, raw = event.pattern_match.groups()
    if raw.strip().lower() == "clear":
        return await change(event, number, "replace", [], "Cleared")
    old, sep, new = raw.partition("=>")
    if not sep or not old.strip():
        return await event.edit(client.getstrings(STRINGS)["replace"])
    pair = [old.strip(), new.strip()]
    await change(event, number, "replace", lambda pairs: pairs + [pair], f"{pair[0]} => {pair[1]}")


@client.Command(command=r"MirrorNoLinks\s+(\d+)\s+(On|Off)")
async def mirror_nolinks(event):
    number, value = event.pattern_match.groups()
    await change(event, number, "nolinks", value.lower() == "on", value.title())


@client.Command(command=r"MirrorFooter\s+(\d+)\s+([\s\S]+)")
async def mirror_footer(event):
    number, text = event.pattern_match.groups()
    value = "" if text.strip().lower() == "off" else text.strip()[:500]
    await change(event, number, "footer", value, value or "Off")


@client.Command(command=r"MirrorLast\s+(\d+)\s+(\d+)", allowedits=False)
async def mirror_last(event):
    app, routes = event.client, load(event.client)
    number, count = int(event.pattern_match.group(1)), max(1, min(int(event.pattern_match.group(2)), 30))
    if not 1 <= number <= len(routes):
        return await event.edit(client.getstrings(STRINGS)["notin"])
    route = routes[number - 1]
    posts = {}
    async for message in app.get_chat_history(route["source"], limit=count * 10):
        if message.service:
            continue
        key = message.media_group_id or message.id
        if key not in posts and len(posts) >= count:
            break
        posts.setdefault(key, []).insert(0, message)
    sent = 0
    for messages in reversed(list(posts.values())):
        if not wanted(route, messages):
            continue
        try:
            await send(app, route, messages)
            sent += 1
        except Exception as exc:
            client.LOGS.warning("Mirror backfill failed: %s", exc)
        await asyncio.sleep(2)
    await event.edit(client.getstrings(STRINGS)["last"].format(sent))
