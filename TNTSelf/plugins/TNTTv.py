"""Live TV channels in voice chats, played by the Voice Chat player."""

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import iptv
from TNTSelf.plugins import VoiceChat as vc

__NAME__ = "TNT TV"
__INFO__ = {
    "Help": "To Watch Live Iranian And World TV Channels In Voice Chats For Free!",
    "Commands": {
        "{CMD}TV": {"Help": "To Get The TV Panel"},
        "{CMD}TV <name>": {"Help": "To Play A Channel By Name", "Input": {"<name>": "Channel Name"}},
        "{CMD}TVSearch <name>": {"Help": "To Search The Channels"},
        "{CMD}TVPick <number>": {"Help": "To Play A Search Result"},
        "{CMD}TVSource": {"Help": "To Switch To The Next Source Of The Current Channel"},
        "{CMD}TVQuality <360/480/720/1080>": {"Help": "To Set The TV Quality ( Default 720 )"},
        "{CMD}TVAdd <name> <link>": {"Help": "To Add Your Own Channel By A Live Link"},
        "{CMD}TVDel <name>": {"Help": "To Delete Your Own Channel"},
        "{CMD}TVMy": {"Help": "To List Your Own Channels"},
        "{CMD}TVTime <hh:mm> <name>": {"Help": "To Play A Channel Every Day At A Time ( Tehran )"},
        "{CMD}TVTimeList": {"Help": "To See The Schedule Of This Chat"},
        "{CMD}TVTimeDel <number>": {"Help": "To Delete A Schedule"},
        "{CMD}TVUpdate": {"Help": "To Update The Channel List"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "home": "**{STR} TNT TV**\n\n**{STR} Channels :** ( `{}` )\n**{STR} Iranian And Persian :** ( `{}` )\n**{STR} Countries :** ( `{}` )\n\n**{STR} Search With** `.TVSearch <name>`",
    "list": "**{STR} {} :** ( `{}` )\n\n**{STR} Choose A Channel:**",
    "choose": "**{STR} {} :**",
    "results": "**{STR} Search Results :**\n\n{}\n\n**{STR} Use** `.TVPick <number>`",
    "notfound": "**{STR} The Channel Is Not Found!**",
    "tuning": "**{STR} Connecting To** ( `{}` ) **. . .**",
    "notplaying": "**{STR} No TV Channel Is Playing!**",
    "onesource": "**{STR} This Channel Has No Other Source!**",
    "quality": "**{STR} The TV Quality Was Set To** ( `{}p` )",
    "busy": "**{STR} The Server Is Too Busy For** ( `{}p` ) **, Try A Lower Quality!**",
    "added": "**{STR} The Channel** ( `{}` ) **Has Been Added!**",
    "badlink": "**{STR} The Link Is Not Valid!**",
    "deleted": "**{STR} The Channel** ( `{}` ) **Has Been Deleted!**",
    "myempty": "**{STR} Your Channel List Is Empty!**",
    "mylist": "**{STR} Your Channels :**\n\n{}",
    "badtime": "**{STR} The Time Is Not Valid!**",
    "timeset": "**{STR} The Channel** ( `{}` ) **Will Be Played Every Day At** ( `{}` )",
    "timeempty": "**{STR} There Is No Schedule In This Chat!**",
    "timelist": "**{STR} The TV Schedule :**\n\n{}",
    "timedel": "**{STR} The Schedule Of** ( `{}` ) **Has Been Deleted!**",
    "updated": "**{STR} The Channel List Has Been Updated!** ( `{}` )",
    "error": "**{STR} Error :** `{}`",
}

MY_KEY = "TV_CHANNELS"
QUALITY_KEY = "TV_QUALITY"
SCHEDULE_KEY = "TV_SCHEDULE"
PAGE = 10
GRID_PAGE = 24
RESULTS = {}  # (user_id, chat_id) -> channels


def tr(key, *args):
    return client.getstrings(STRINGS)[key].format(*args)


def tv_quality(app):
    value = str(app.DB.get_key(QUALITY_KEY) or "720")
    return value if value in vc.QUALITIES else "720"


def my_channels(app):
    return {iptv.token_of("my:" + name): {"id": "my:" + name, "name": name, "sources": [[url, {}]]}
            for name, url in (app.DB.get_key(MY_KEY) or {}).items()}


async def find(app, query):
    """Own channels first, then the public catalog."""
    wanted = iptv.normalize(query)
    own = [channel for channel in my_channels(app).values() if wanted and wanted in iptv.normalize(channel["name"])]
    try:
        data = await iptv.catalog()
    except Exception:
        if own:
            return own
        raise
    return own + [data["channels"][token] for token in iptv.search(data["channels"], query)]


def tv_item(app, channel):
    return vc.make_item("tv", channel["id"], channel["name"], 0, True,
                        sources=channel["sources"], quality=tv_quality(app))


async def play_item(app, chat_id, item, status=None):
    """Switch to a channel right now and keep the rest of the queue."""
    session = vc.session_of(app, chat_id, create=True)
    session.queue.insert(0, item)
    await vc.advance(session, force=True, status=status)


def playing(app, chat_id):
    session = vc.session_of(app, chat_id)
    if session and session.current and session.current["kind"] == "tv":
        return session
    return None


async def next_source(session):
    """Move the current source to the end and play the rest. False if there is only one."""
    item = session.current
    sources = item["sources"]
    if len(sources) < 2:
        return False
    used = next((index for index, source in enumerate(sources) if source[0] == item.get("_path")), 0)
    fresh = vc.saved(item)
    fresh["sources"] = sources[used + 1:] + sources[:used + 1]
    await play_item(session.app, session.chat_id, fresh)
    return True


# ------------------------------------------------------------------ panel
def button(user_id, chat_id, label, view, arg="-", page=0):
    return Button.inline(label, data=f"TP:{user_id}:TV:{view}:{chat_id}:{arg}:{page}")


def pages(user_id, chat_id, view, arg, page, total, size):
    row = []
    if page > 0:
        row.append(button(user_id, chat_id, "◀️", view, arg, page - 1))
    if (page + 1) * size < total:
        row.append(button(user_id, chat_id, "▶️", view, arg, page + 1))
    return row


async def render(app, user_id, chat_id, view="home", arg="-", page=0):
    def make(label, view, arg="-", page=0):
        return button(user_id, chat_id, label, view, arg, page)

    data = await iptv.catalog()
    channels = data["channels"]
    home = [make("🏠 Home", "home"), make("⏭ Source", "src"), make("⏹ Stop", "stop")]
    if view in ("countries", "cats"):
        field = "country" if view == "countries" else "cats"
        names = data["countries"] if view == "countries" else data["categories"]
        present = set()
        for channel in channels.values():
            value = channel[field]
            present.update(value if field == "cats" else [value])
        codes = sorted((code for code in present if code in names), key=lambda code: names[code].split(" ", 1)[-1])
        prefix = "c" if view == "countries" else "g"
        shown = codes[page * GRID_PAGE:(page + 1) * GRID_PAGE]
        rows = [[make(names[code], "list", f"{prefix}.{code}") for code in shown[index:index + 3]]
                for index in range(0, len(shown), 3)]
        nav = pages(user_id, chat_id, view, "-", page, len(codes), GRID_PAGE)
        title = "Countries" if view == "countries" else "Categories"
        return tr("choose", title), rows + ([nav] if nav else []) + [home]
    if view == "list":
        kind, _, code = arg.partition(".")
        if kind == "fa":
            title, items = "Iranian And Persian", [(t, c) for t, c in channels.items() if c["fa"]]
        elif kind == "my":
            title, items = "My Channels", list(my_channels(app).items())
        elif kind == "c":
            title = data["countries"].get(code, code)
            items = [(t, c) for t, c in channels.items() if c["country"] == code]
        else:
            title = data["categories"].get(code, code)
            items = [(t, c) for t, c in channels.items() if code in c["cats"]]
        shown = items[page * PAGE:(page + 1) * PAGE]
        rows = [[make(channel["name"], "play", token) for token, channel in shown[index:index + 2]]
                for index in range(0, len(shown), 2)]
        nav = pages(user_id, chat_id, view, arg, page, len(items), PAGE)
        return tr("list", title, len(items)), rows + ([nav] if nav else []) + [home]
    text = tr("home", len(channels), sum(1 for c in channels.values() if c["fa"]),
              len({c["country"] for c in channels.values() if c["country"]}))
    rows = [
        [make("🇮🇷 Iranian And Persian", "list", "fa")],
        [make("🌍 Countries", "countries"), make("🎬 Categories", "cats")],
        [make("⭐ My Channels", "list", "my")],
        [make("⏭ Source", "src"), make("⏹ Stop", "stop")],
    ]
    return text, rows


# ------------------------------------------------------------------ commands
@client.Command(command=r"TV(?:\s+([\s\S]+))?")
async def tv(event):
    if await vc.need_group(event):
        return
    query = (event.pattern_match.group(1) or "").strip()
    await event.edit(client.STRINGS["wait"])
    try:
        if not query:
            await iptv.catalog()
            result = await event.client.inline_query(client.bot.me.username, f"tvpanel {event.chat_id}")
            await result[0].click(event.chat_id)
            return await event.delete()
        found = await find(event.client, query)
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    if not found:
        return await event.edit(tr("notfound"))
    status = await event.edit(tr("tuning", found[0]["name"]))
    await play_item(event.client, event.chat_id, tv_item(event.client, found[0]), status=status)


@client.Command(command=r"TVSearch\s+([\s\S]+)")
async def tv_search(event):
    await event.edit(client.STRINGS["wait"])
    try:
        found = (await find(event.client, event.pattern_match.group(1).strip()))[:20]
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    if not found:
        return await event.edit(tr("notfound"))
    RESULTS[(event.client.me.id, event.chat_id)] = found
    lines = [f"**{number} -** `{channel['name']}` ( `{channel.get('country') or 'My'}` )"
             for number, channel in enumerate(found, 1)]
    await event.edit(tr("results", "\n".join(lines)))


@client.Command(command=r"TVPick\s+(\d+)")
async def tv_pick(event):
    if await vc.need_group(event):
        return
    found = RESULTS.get((event.client.me.id, event.chat_id)) or []
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(found):
        return await event.edit(vc.tr("badnumber"))
    channel = found[number - 1]
    status = await event.edit(tr("tuning", channel["name"]))
    await play_item(event.client, event.chat_id, tv_item(event.client, channel), status=status)


@client.Command(command=r"TVSource")
async def tv_source(event):
    session = playing(event.client, event.chat_id)
    if not session:
        return await event.edit(tr("notplaying"))
    status = await event.edit(tr("tuning", session.current["title"]))
    if not await next_source(session):
        return await status.edit(tr("onesource"))
    await status.delete()


@client.Command(command=r"TVQuality(?:\s+(360|480|720|1080))?")
async def tv_set_quality(event):
    value = event.pattern_match.group(1)
    if value:
        session = playing(event.client, event.chat_id)
        if session and session.current.get("quality") != value:
            item, old = session.current, session.current.get("quality")
            item["quality"] = value
            try:
                await vc.restart(session, 0)
            except asyncio.TimeoutError:
                item["quality"] = old
                return await event.edit(tr("busy", value))
        event.client.DB.set_key(QUALITY_KEY, value)
    await event.edit(tr("quality", tv_quality(event.client)))


@client.Command(command=r"TVAdd\s+([\s\S]+?)\s+(\S+)")
async def tv_add(event):
    name, url = vc.clean(event.pattern_match.group(1)), event.pattern_match.group(2)
    if not iptv.valid_url(url):
        return await event.edit(tr("badlink"))
    channels = event.client.DB.get_key(MY_KEY) or {}
    channels[name] = url
    event.client.DB.set_key(MY_KEY, channels)
    await event.edit(tr("added", name))


@client.Command(command=r"TVDel\s+([\s\S]+)")
async def tv_delete(event):
    channels = event.client.DB.get_key(MY_KEY) or {}
    wanted = iptv.normalize(event.pattern_match.group(1))
    name = next((name for name in channels if iptv.normalize(name) == wanted), None)
    if name is None:
        return await event.edit(tr("notfound"))
    channels.pop(name)
    event.client.DB.set_key(MY_KEY, channels)
    await event.edit(tr("deleted", name))


@client.Command(command=r"TVMy")
async def tv_my(event):
    channels = event.client.DB.get_key(MY_KEY) or {}
    if not channels:
        return await event.edit(tr("myempty"))
    await event.edit(tr("mylist", "\n".join(f"**{client.STR} -** `{name}`" for name in channels)))


@client.Command(command=r"TVUpdate")
async def tv_update(event):
    await event.edit(client.STRINGS["wait"])
    try:
        data = await iptv.catalog(refresh=True)
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    await event.edit(tr("updated", len(data["channels"])))


# ------------------------------------------------------------------ daily schedule
@client.Command(command=r"TVTime\s+(\d{1,2}):(\d{2})\s+([\s\S]+)")
async def tv_time(event):
    if await vc.need_group(event):
        return
    hour, minute = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if hour > 23 or minute > 59:
        return await event.edit(tr("badtime"))
    await event.edit(client.STRINGS["wait"])
    try:
        found = await find(event.client, event.pattern_match.group(3).strip())
    except Exception as error:
        return await event.edit(tr("error", str(error)[:300]))
    if not found:
        return await event.edit(tr("notfound"))
    at, name = f"{hour:02d}:{minute:02d}", found[0]["name"]
    entries = [entry for entry in event.client.DB.get_key(SCHEDULE_KEY) or []
               if (entry["chat"], entry["time"]) != (event.chat_id, at)]
    entries.append({"chat": event.chat_id, "time": at, "name": name, "ref": found[0]["id"]})
    event.client.DB.set_key(SCHEDULE_KEY, entries)
    await event.edit(tr("timeset", name, at))


def chat_schedule(app, chat_id):
    return sorted((entry for entry in app.DB.get_key(SCHEDULE_KEY) or [] if entry["chat"] == chat_id),
                  key=lambda entry: entry["time"])


@client.Command(command=r"TVTimeList")
async def tv_time_list(event):
    entries = chat_schedule(event.client, event.chat_id)
    if not entries:
        return await event.edit(tr("timeempty"))
    lines = [f"**{number} -** `{entry['time']}` ( `{entry['name']}` )" for number, entry in enumerate(entries, 1)]
    await event.edit(tr("timelist", "\n".join(lines)))


@client.Command(command=r"TVTimeDel\s+(\d+)")
async def tv_time_delete(event):
    entries = chat_schedule(event.client, event.chat_id)
    number = int(event.pattern_match.group(1))
    if not 1 <= number <= len(entries):
        return await event.edit(vc.tr("badnumber"))
    removed = entries[number - 1]
    event.client.DB.set_key(SCHEDULE_KEY, [e for e in event.client.DB.get_key(SCHEDULE_KEY) or [] if e != removed])
    await event.edit(tr("timedel", removed["name"]))


async def schedule_tick():
    now = datetime.now(ZoneInfo("Asia/Tehran")).strftime("%H:%M")
    for app in list(client.clients.values()):
        try:
            if app.DB.get_key("SELFALL") == "OFF":
                continue
            for entry in app.DB.get_key(SCHEDULE_KEY) or []:
                if entry["time"] != now:
                    continue
                # The name narrows the search, the id picks the exact channel.
                found = await find(app, entry["name"])
                channel = next((c for c in found if c["id"] == entry["ref"]), None)
                if channel:
                    await play_item(app, entry["chat"], tv_item(app, channel))
        except Exception as error:
            client.LOGS.warning("TV schedule failed: %s", error)


client.scheduler.add_job(schedule_tick, "cron", second=5, id="tv_schedule_tick", replace_existing=True, max_instances=5)


# ------------------------------------------------------------------ inline panel
@client.Inline(pattern=r"^tvpanel (-?\d+)$")
async def tv_inline(event):
    chat_id = int(event.pattern_match.group(1))
    text, rows = await render(event.user, event.sender_id, chat_id)
    await event.answer([event.builder.article("TNT TV", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^TP:(\d+):TV:(\w+):(-?\d+):([\w.\-]+):(\d+)$")
async def tv_callback(event):
    view, chat_id = str(event.data_match.group(2)), int(event.data_match.group(3))
    arg, page = str(event.data_match.group(4)), int(event.data_match.group(5))
    app = event.user
    if view == "stop":
        session = vc.session_of(app, chat_id)
        if session:
            await vc.destroy(session)
        return await event.answer("Stopped!")
    if view == "src":
        session = playing(app, chat_id)
        if not session:
            return await event.answer("No TV Channel Is Playing!", show_alert=True)
        await event.answer("Please Wait . . .")
        await next_source(session)
        return
    if view == "play":
        channel = my_channels(app).get(arg) or (await iptv.catalog())["channels"].get(arg)
        if not channel:
            return await event.answer("The Channel Is Not Found!", show_alert=True)
        await event.answer(f"Connecting To {channel['name']} . . .")
        return await play_item(app, chat_id, tv_item(app, channel))
    text, rows = await render(app, event.sender_id, chat_id, view, arg, page)
    await event.edit(text, buttons=rows)
