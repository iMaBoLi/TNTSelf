"""Echo: repeat the messages of chosen users, with per-user settings.

Storage stays compatible with the previous version: ECHO_USERS maps a user id to
the list of places, ECHO_SLEEP is the default delay. Per-user settings live in
ECHO_OPTS.
"""
import asyncio
import random
import time

from TNTSelf import client
from TNTSelf.theme import Raw
from TNTSelf.compat import Button

__NAME__ = "Echo"
__INFO__ = {
    "Help": "To Setting Echo Users And Send User Messages!",
    "Commands": {
        "{CMD}AddEcho": {
            "Help": "To Add User On Echo List",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}DelEcho": {
            "Help": "To Delete User From Echo List",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}SetEcho": {
            "Help": "To Open Echo Settings Of A User ( Mode, Repeat, Chance, Delay, Filter, Timer, Pause )",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}EchoList": {
            "Help": "To Getting Echo List"
        },
        "{CMD}CleanEchoList": {
            "Help": "To Clean Echo List"
        },
        "{CMD}EchoAll <On-Off>": {
            "Help": "To Pause Or Resume Every Echo"
        },
        "{CMD}SetEchoSleep <Seconds>": {
            "Help": "To Set Delay Before Echo Repeats A User Message",
            "Input": {
                "<Seconds>": "Delay In Seconds ( 0 For Instant )"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "where": "**{STR} Select Where This Echo User Should Be Saved:**",
    "wheredel": "**{STR} Select From Where This Echo User Should Be Deleted:**",
    "notin": "**{STR} The User** ( {} ) **Not In Echo List!**",
    "esleep": "**{STR} The Echo Sleep Was Set To** ( `{}` )",
    "empty": "**{STR} The Echo List Is Empty!**",
    "list": "**{STR} The Echo List:**\n\n",
    "aempty": "**{STR} The Echo List Is Already Empty!**",
    "clean": "**{STR} The Echo List Is Cleaned!**",
    "close": "**{STR} The Echo Panel Successfuly Closed!**",
    "all": "**{STR} All Echos Are Now** ( `{}` )",
    "panel": "**{STR} Echo Settings Of** ( `{}` )\n\n**{STR} Places:** ( `{}` )\n**{STR} Hits:** ( `{}` )\n**{STR} Time Left:** ( `{}` )",
}
WHERES = ["All", "Groups", "Pvs", "Here"]
DEFAULTS = {"mode": "Copy", "count": 1, "chance": 100, "sleep": "Default", "filter": "All",
            "paused": False, "until": 0, "hits": 0}
CHOICES = {
    "mode": ("Mode", ["Copy", "Reply", "Forward", "Reverse", "Mock", "Spaced", "React"]),
    "count": ("Repeat", [1, 2, 3, 5]),
    "chance": ("Chance %", [100, 75, 50, 25]),
    "sleep": ("Delay", ["Default", 0, 2, 5, 15, 60]),
    "filter": ("Only", ["All", "Text", "Media"]),
}
TIMERS = (0, 10, 60, 360, 1440)  # minutes, 0 = no limit
REACTIONS = ("👍", "❤", "🔥", "😁", "🤔", "👏")
MAX_PER_MINUTE = 20
_recent = {}


def users(db):
    # The database stores JSON, which turns integer keys into strings.
    raw = db.get_key("ECHO_USERS") or {}
    if isinstance(raw, list):  # older tools stored a plain list of ids
        raw = {key: ["All"] for key in raw}
    return {int(key): value for key, value in raw.items()}


def options(db, userid):
    saved = (db.get_key("ECHO_OPTS") or {}).get(str(userid)) or {}
    return {**DEFAULTS, **saved}


def save_options(db, userid, opts):
    data = db.get_key("ECHO_OPTS") or {}
    data[str(userid)] = opts
    db.set_key("ECHO_OPTS", data)


def remove_user(db, userid):
    echos = users(db)
    if echos.pop(userid, None) is not None:
        db.set_key("ECHO_USERS", echos)
    opts = db.get_key("ECHO_OPTS") or {}
    if opts.pop(str(userid), None) is not None:
        db.set_key("ECHO_OPTS", opts)


def time_left(opts):
    if not opts["until"]:
        return "No Limit"
    return client.functions.convert_time(max(0, int(opts["until"] - time.time())))


def transform(mode, text):
    if mode == "Reverse":
        return text[::-1]
    if mode == "Mock":
        return "".join(c.upper() if i % 2 else c.lower() for i, c in enumerate(text))
    if mode == "Spaced":
        return " ".join(text)
    return text


def allowed_rate(owner, chat_id):
    """Stop runaway loops, for example two accounts echoing each other."""
    now = time.monotonic()
    key = (owner, chat_id)
    stamps = [t for t in _recent.get(key, []) if now - t < 60]
    if len(stamps) >= MAX_PER_MINUTE:
        _recent[key] = stamps
        return False
    _recent[key] = stamps + [now]
    return True


async def open_inline(event, query):
    result = await event.client.inline_query(client.bot.me.username, query)
    if event.is_reply:
        await result[0].click(event.chat_id, reply_to=event.reply_message.id)
    else:
        await result[0].click(event.chat_id)
    await event.delete()


async def mention_of(app, userid):
    try:
        return client.functions.mention(await app.get_entity(userid))
    except Exception:
        return f"`{userid}`"


# ------------------------------------------------------------------ commands
@client.Command(command="AddEcho", userid=True)
async def addecho(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    await open_inline(event, f"addecho:{event.chat_id}:{event.userid}")


@client.Command(command="(DelEcho|SetEcho)", userid=True)
async def manageecho(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    if event.userid not in users(event.client.DB):
        mention = await mention_of(event.client, event.userid)
        return await event.edit(client.getstrings(STRINGS)["notin"].format(mention))
    action = "delecho" if event.pattern_match.group(1).lower() == "delecho" else "setecho"
    await open_inline(event, f"{action}:{event.userid}")


@client.Command(command="EchoList")
async def echolist(event):
    await event.edit(client.STRINGS["wait"])
    echos = users(event.client.DB)
    if not echos:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    text = client.getstrings(STRINGS)["list"]
    for row, (userid, wheres) in enumerate(echos.items(), 1):
        opts = options(event.client.DB, userid)
        flag = "⏸" if opts["paused"] else "▶️"
        text += (f"**{row}-** {flag} {await mention_of(event.client, userid)} "
                 f"( `{', '.join(map(str, wheres))}` ) `{opts['mode']}` x`{opts['count']}` - `{opts['hits']}`\n")
    await event.edit(text[:4000])


@client.Command(command="CleanEchoList")
async def cleanechos(event):
    await event.edit(client.STRINGS["wait"])
    if not users(event.client.DB):
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key("ECHO_USERS")
    event.client.DB.del_key("ECHO_OPTS")
    await event.edit(client.getstrings(STRINGS)["clean"])


@client.Command(command="EchoAll (On|Off)")
async def echoall(event):
    value = event.pattern_match.group(1).upper()
    event.client.DB.set_key("ECHO_MODE", value)
    await event.edit(client.getstrings(STRINGS)["all"].format(value))


@client.Command(command="SetEchoSleep (\\d+)")
async def setechosleep(event):
    sleep = min(int(event.pattern_match.group(1)), 3600)
    event.client.DB.set_key("ECHO_SLEEP", sleep)
    await event.edit(client.getstrings(STRINGS)["esleep"].format(client.functions.convert_time(sleep)))


@client.Command(onlysudo=False, allowedits=False)
async def echomessage(event):
    if event.is_ch or event.is_sudo or event.out or getattr(event, "service", None):
        return
    app, userid = event.client, event.sender_id
    wheres = users(app.DB).get(userid)
    if not wheres or app.DB.get_key("ECHO_MODE") == "OFF":
        return
    here = str(event.chat_id)
    if not ("All" in wheres or ("Groups" in wheres and event.is_group)
            or ("Pvs" in wheres and event.is_private) or here in wheres):
        return
    opts = options(app.DB, userid)
    if opts["until"] and time.time() >= opts["until"]:
        return remove_user(app.DB, userid)
    if opts["paused"] or random.uniform(0, 100) >= opts["chance"]:
        return
    is_media = bool(event.media and not event.web_page)
    if (opts["filter"] == "Text" and is_media) or (opts["filter"] == "Media" and not is_media):
        return
    delay = app.DB.get_key("ECHO_SLEEP") or 0 if opts["sleep"] == "Default" else opts["sleep"]
    await asyncio.sleep(int(delay))
    mode = opts["mode"]
    for _ in range(1 if mode == "React" else opts["count"]):
        if not allowed_rate(app.me.id, event.chat_id):
            break
        if mode == "React":
            await app.send_reaction(event.chat_id, event.id, random.choice(REACTIONS))
        elif mode == "Forward":
            await event.forward(event.chat_id)
        elif mode == "Reply":
            await app.send_copy(event.chat_id, event, reply_to=event.id)
        elif mode in ("Reverse", "Mock", "Spaced") and event.text:
            await event.respond(Raw(transform(mode, str(event.text))[:4096]))
        else:
            await app.send_copy(event.chat_id, event)
    fresh = options(app.DB, userid)
    fresh["hits"] += 1
    if userid in users(app.DB):
        save_options(app.DB, userid, fresh)


# ------------------------------------------------------------------ inline panels
# "TP:<owner>:" payloads are accepted from the owner only.
def button(owner, label, action, *args, **kwargs):
    return Button.inline(label, data=":".join(["TP", str(owner), "EC", action, *map(str, args)]), **kwargs)


def close_row(owner):
    return [button(owner, client.STRINGS["inline"]["Close"], "close", 0)]


def add_view(owner, userid, chatid, wheres):
    buttons = []
    for where in WHERES:
        value = str(chatid) if where == "Here" else where
        mark = "✅ " if value in wheres else ""
        buttons.append(button(owner, f"{mark}{where}", "add", userid, value, chatid))
    rows = [buttons, [button(owner, "⚙️ Settings", "view", userid)], close_row(owner)]
    return client.getstrings(STRINGS)["where"], rows


def del_view(owner, userid, wheres):
    rows = [[button(owner, f"• {w} •", "del", userid, w)] for w in wheres]
    rows.append([button(owner, "🗑 Everywhere", "drop", userid)])
    rows.append(close_row(owner))
    return client.getstrings(STRINGS)["wheredel"], rows


def settings_view(app, owner, userid):
    opts = options(app.DB, userid)
    text = client.getstrings(STRINGS)["panel"].format(
        userid, ", ".join(map(str, users(app.DB).get(userid, []))), opts["hits"], time_left(opts))
    rows = []
    for name, (title, values) in CHOICES.items():
        rows.append([Button.inline(f"— {title} —", data="Empty")])
        buttons = [button(owner, f"{'● ' if opts[name] == v else ''}{v}", "set", userid, name, i)
                   for i, v in enumerate(values)]
        rows += [buttons[i:i + 4] for i in range(0, len(buttons), 4)]
    rows.append([Button.inline("— Stop After —", data="Empty")])
    rows.append([button(owner, f"{m}m" if m else "∞", "timer", userid, m) for m in TIMERS])
    rows.append([button(owner, "▶️ Resume" if opts["paused"] else "⏸ Pause", "pause", userid),
                 button(owner, "🗑 Delete", "drop", userid)])
    rows.append(close_row(owner))
    return text, rows


@client.Inline(pattern="addecho\\:(.*)\\:(.*)")
async def inlineaddecho(event):
    chatid, userid = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    text, rows = add_view(event.sender_id, userid, chatid, users(event.user.DB).get(userid, []))
    await event.answer([event.builder.article("TNTSelf - Echo", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern="delecho\\:(.*)")
async def inlinedelecho(event):
    userid = int(event.pattern_match.group(1))
    text, rows = del_view(event.sender_id, userid, users(event.user.DB).get(userid, []))
    await event.answer([event.builder.article("TNTSelf - Del Echo", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern="setecho\\:(.*)")
async def inlinesetecho(event):
    text, rows = settings_view(event.user, event.sender_id, int(event.pattern_match.group(1)))
    await event.answer([event.builder.article("TNTSelf - Echo Settings", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^TP:(\d+):EC:([a-z]+):(.+)$")
async def echocallback(event):
    owner = int(event.data_match.group(1))
    action = event.data_match.group(2).decode("utf-8")
    args = event.data_match.group(3).decode("utf-8").split(":")
    db = event.user.DB
    if action == "close":
        return await event.edit(client.getstrings(STRINGS)["close"])
    userid = int(args[0])
    echos = users(db)
    if action == "add":
        where, chatid = args[1], int(args[2])
        wheres = echos.get(userid, [])
        wheres = [w for w in wheres if w != where] if where in wheres else wheres + [where]
        if wheres:
            echos[userid] = wheres
            db.set_key("ECHO_USERS", echos)
        else:
            remove_user(db, userid)
        text, rows = add_view(owner, userid, chatid, wheres)
    elif userid not in echos:
        mention = await mention_of(event.user, userid)
        return await event.edit(client.getstrings(STRINGS)["notin"].format(mention))
    elif action in ("del", "drop"):
        wheres = [] if action == "drop" else [w for w in echos[userid] if w != args[1]]
        if wheres:
            echos[userid] = wheres
            db.set_key("ECHO_USERS", echos)
            text, rows = del_view(owner, userid, wheres)
        else:
            remove_user(db, userid)
            text, rows = client.getstrings(STRINGS)["close"], None
    else:
        opts = options(db, userid)
        if action == "set":
            opts[args[1]] = CHOICES[args[1]][1][int(args[2])]
        elif action == "timer":
            minutes = int(args[1])
            opts["until"] = int(time.time() + minutes * 60) if minutes else 0
        elif action == "pause":
            opts["paused"] = not opts["paused"]
        save_options(db, userid, opts)
        text, rows = settings_view(event.user, owner, userid)
    await event.edit(text=text, buttons=rows)
