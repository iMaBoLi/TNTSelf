"""Engine behind Name Time and Bio Time (clock-style profile rotators) plus its control commands."""
import random
import time
from zoneinfo import ZoneInfo

from telethon import errors, functions

from TNTSelf import client
from .Variebels import add_items, now_in

__NAME__ = "Manage Time"
__INFO__ = {
    "Help": "Control center for the Name Time and Bio Time rotators: intervals, order, quiet hours, time zone, fonts, previews and restore.",
    "Commands": {
        "{CMD}TimeStatus": {"Help": "Show the state of the name and bio rotators."},
        "{CMD}TimeInterval <Name-Bio> <Minutes>": {
            "Help": "Set how often the name or bio changes (1-1440 minutes).",
            "Input": {"<Name-Bio>": "Which rotator", "<Minutes>": "Interval in minutes"},
        },
        "{CMD}TimeOrder <Name-Bio> <Random-Order>": {
            "Help": "Pick items randomly or one after another.",
            "Input": {"<Name-Bio>": "Which rotator", "<Random-Order>": "Selection order"},
        },
        "{CMD}TimeQuiet <HH-HH>": {
            "Help": "Pause both rotators during quiet hours (24h clock, wraps past midnight). Use Off to disable.",
            "Input": {"<HH-HH>": "Start and end hour, for example 23-7"},
        },
        "{CMD}TimeZone <Zone>": {
            "Help": "Use a custom IANA time zone for the rotators. Use Off to follow your default region.",
            "Input": {"<Zone>": "For example Asia/Tehran or Europe/Berlin"},
        },
        "{CMD}TimeFont <Font>": {
            "Help": "Set the digit font used by clocks. Without a value, a preview of every font is shown.",
            "Input": {"<Font>": "Font number, Random or Random2"},
        },
        "{CMD}TimePreview <Name-Bio>": {
            "Help": "Render the next candidate without applying it.",
            "Input": {"<Name-Bio>": "Which rotator"},
        },
        "{CMD}TimeNow <Name-Bio>": {
            "Help": "Apply the next item immediately.",
            "Input": {"<Name-Bio>": "Which rotator"},
        },
        "{CMD}TimeRestore <Name-Bio-All>": {
            "Help": "Restore the name and bio saved before the rotators started and turn the rotator off.",
            "Input": {"<Name-Bio-All>": "What to restore"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "status": "**{STR} Time Manager**\n\n{name}\n\n{bio}\n\n**Time zone:** `{tz}`\n**Quiet hours:** `{quiet}`\n**Font:** `{font}`",
    "kind": "**{icon} {title}** — {mode}\n• Items: `{items}`\n• Every: `{interval}` min · Order: `{order}`\n• Updates: `{count}` · Last: {last}\n• Next: {next}{extra}",
    "interval": "**{STR} The {} Interval Is Now** `{}` **Minute(s)!**",
    "badinterval": "**{STR} Send a number of minutes between 1 and 1440!**",
    "order": "**{STR} The {} Order Is Now** `{}`**!**",
    "quiet": "**{STR} Quiet Hours:** `{}`",
    "quietoff": "**{STR} Quiet Hours Are Disabled!**",
    "badquiet": "**{STR} Use** `HH-HH` **with hours from 0 to 23, for example** `23-7`**.**",
    "tz": "**{STR} Time Zone:** `{}`",
    "tzoff": "**{STR} Using Your Default Region Again!**",
    "badtz": "**{STR} Unknown Time Zone** ( `{}` )**. Use names like** `Asia/Tehran`**.**",
    "font": "**{STR} Time Font Set To** `{}`\n\n{}",
    "badfont": "**{STR} Unknown Font!** Use a number from the list, Random or Random2.",
    "fonts": "**{STR} Time Fonts**\n\n{}\n\n`Random` `Random2` are also available.",
    "preview": "**{STR} Next {} Preview** ( `{}` chars )\n\n{}",
    "previewempty": "**{STR} The {} List Is Empty!**",
    "toolong": "**{STR} Warning:** the result is longer than Telegram allows and will be cut.",
    "now": "**{STR} The {} Was Updated:**\n\n{}",
    "nonow": "**{STR} The {} Was Not Updated:** `{}`",
    "restored": "**{STR} Restored And Turned Off:** {}",
    "norestore": "{} had nothing to restore.",
    "never": "never",
    "soon": "next minute",
}

KINDS = {
    "name": {"title": "Name", "icon": "👤", "list": "NAME_LIST", "mode": "NAME_MODE", "default": 1},
    "bio": {"title": "Bio", "icon": "💬", "list": "BIO_LIST", "mode": "BIO_MODE", "default": 5},
}
CFG_KEY = "TIMEMANAGE"
MAX_ITEMS = 50
NAME_LIMIT = 64
BIO_LIMIT = 70
BIO_LIMIT_PREMIUM = 140


# ---------------------------------------------------------------- config helpers
def _blank(kind):
    return {"interval": KINDS[kind]["default"], "order": "random", "index": -1, "last": "", "next": 0,
            "flood_until": 0, "original": None, "count": 0, "updated": 0, "error": ""}


def load_cfg(db):
    stored = db.get_key(CFG_KEY)
    stored = stored if isinstance(stored, dict) else {}
    cfg = {"quiet": stored.get("quiet"), "tz": stored.get("tz")}
    for kind in KINDS:
        item = stored.get(kind)
        cfg[kind] = {**_blank(kind), **(item if isinstance(item, dict) else {})}
    return cfg


def save_cfg(db, cfg):
    db.set_key(CFG_KEY, cfg)


def account_tz(uid, cfg):
    """Account time zone: explicit TimeZone setting, else the manager-bot default region."""
    if cfg.get("tz"):
        return cfg["tz"]
    try:
        settings = client.DB.get_key(f"SETTING_{int(uid)}") or {}
        return settings.get("DEFAULT_REGION")
    except Exception:
        return None


def in_quiet(cfg, tz):
    quiet = cfg.get("quiet")
    if not quiet:
        return False
    start, end = int(quiet[0]), int(quiet[1])
    hour = now_in(tz).hour
    if start == end:
        return False
    return start <= hour < end if start < end else (hour >= start or hour < end)


def split_name(text):
    first, _, last = str(text).partition("/")
    return first.strip()[:NAME_LIMIT], last.strip()[:NAME_LIMIT]


def bio_limit(sinclient):
    return BIO_LIMIT_PREMIUM if getattr(getattr(sinclient, "me", None), "premium", False) else BIO_LIMIT


def too_long(kind, text, sinclient=None):
    if kind == "name":
        first, _, last = str(text).partition("/")
        return len(first.strip()) > NAME_LIMIT or len(last.strip()) > NAME_LIMIT
    return len(text) > (bio_limit(sinclient) if sinclient else BIO_LIMIT_PREMIUM)


def pick_index(st, items):
    if st["order"] == "order":
        return (int(st.get("index", -1)) + 1) % len(items)
    if len(items) == 1:
        return 0
    choices = [i for i in range(len(items)) if i != st.get("index", -1)]
    return random.choice(choices)


async def render(db, uid, cfg, text):
    return await add_items(text=text, time=True, font=db.get_key("TIME_FONT") or 1, tz=account_tz(uid, cfg))


def ago(ts):
    if not ts:
        return client.getstrings(STRINGS)["never"]
    return client.functions.convert_time(max(1, int(time.time() - ts))) + " ago"


async def _capture_original(kind, sinclient, st):
    if st.get("original") is not None:
        return
    me = await sinclient.get_me()
    if kind == "name":
        st["original"] = {"first": me.first_name or "", "last": me.last_name or ""}
    else:
        full = await sinclient(functions.users.GetFullUserRequest("me"))
        st["original"] = {"about": full.full_user.about or ""}


async def _apply(kind, sinclient, text):
    if kind == "name":
        first, last = split_name(text)
        if not first:
            raise ValueError("The first name is empty")
        await sinclient(functions.account.UpdateProfileRequest(first_name=first, last_name=last))
    else:
        await sinclient(functions.account.UpdateProfileRequest(about=text[:bio_limit(sinclient)]))


async def update_account(kind, uid, sinclient, force=False):
    """Run one rotation step. Returns (status, detail)."""
    spec = KINDS[kind]
    db = sinclient.DB
    if not force and (db.get_key(spec["mode"]) or "OFF") != "ON":
        return "off", ""
    items = db.get_key(spec["list"]) or []
    if not items:
        return "empty", ""
    cfg = load_cfg(db)
    st = cfg[kind]
    now = time.time()
    if st["flood_until"] > now:
        return "flood", str(int(st["flood_until"] - now))
    if not force:
        if in_quiet(cfg, account_tz(uid, cfg)):
            return "quiet", ""
        if now < st["next"]:
            return "wait", ""
    index = pick_index(st, items)
    text = await render(db, uid, cfg, items[index])
    st["index"] = index
    interval = max(1, int(st["interval"]))
    if text == st["last"]:
        st["next"] = now + interval * 60 - 3
        save_cfg(db, cfg)
        return "same", text
    try:
        await _capture_original(kind, sinclient, st)
        await _apply(kind, sinclient, text)
    except errors.FloodWaitError as exc:
        st["flood_until"] = now + int(exc.seconds) + 5
        st["error"] = f"Flood wait {exc.seconds}s"
        save_cfg(db, cfg)
        return "flood", str(exc.seconds)
    except Exception as exc:
        st["error"] = f"{type(exc).__name__}: {str(exc)[:80]}"
        st["next"] = now + interval * 60 - 3
        save_cfg(db, cfg)
        client.LOGS.warning("Time Manager (%s) failed for %s: %s", kind, uid, st["error"])
        return "error", st["error"]
    st.update(last=text, next=now + interval * 60 - 3, updated=now, count=int(st["count"]) + 1, error="")
    save_cfg(db, cfg)
    return "updated", text


async def run_kind(kind, only=None, force=False):
    results = {}
    for uid, sinclient in list(client.clients.items()):
        if only is not None and uid != only:
            continue
        try:
            results[uid] = await update_account(kind, uid, sinclient, force)
        except Exception:
            client.LOGS.exception("Time Manager (%s) crashed for %s", kind, uid)
    return results


async def namechanger(only=None, force=False):
    return await run_kind("name", only, force)


async def biochanger(only=None, force=False):
    return await run_kind("bio", only, force)


async def timetick():
    await namechanger()
    await biochanger()


client.scheduler.add_job(timetick, "cron", minute="*/1", max_instances=1, coalesce=True)


# ---------------------------------------------------------------- commands
def _kind(word):
    return str(word).lower()


def _uid(event):
    return event.client.me.id


def _describe(event, kind):
    spec = KINDS[kind]
    db = event.client.DB
    cfg = load_cfg(db)
    st = cfg[kind]
    on = (db.get_key(spec["mode"]) or "OFF") == "ON"
    mode = "🟢 ON" if on else "⚪ OFF"
    wait = st["next"] - time.time()
    nxt = client.functions.convert_time(int(wait)) if wait > 0 else client.getstrings(STRINGS)["soon"]
    extra = ""
    if st["flood_until"] > time.time():
        extra += f"\n• ⏳ Flood wait: `{int(st['flood_until'] - time.time())}`s"
    if st["error"]:
        extra += f"\n• ⚠️ Last error: `{st['error']}`"
    last = f"`{st['last']}` ({ago(st['updated'])})" if st["last"] else client.getstrings(STRINGS)["never"]
    return client.getstrings(STRINGS)["kind"].format(
        icon=spec["icon"], title=spec["title"], mode=mode, items=len(db.get_key(spec["list"]) or []),
        interval=st["interval"], order=st["order"], count=st["count"], last=last, next=nxt, extra=extra)


@client.Command(command="TimeStatus")
async def timestatus(event):
    await event.edit(client.STRINGS["wait"])
    db = event.client.DB
    cfg = load_cfg(db)
    quiet = f"{cfg['quiet'][0]:02d}-{cfg['quiet'][1]:02d}" if cfg["quiet"] else "off"
    font = db.get_key("TIME_FONT") or 1
    await event.edit(client.getstrings(STRINGS)["status"].format(
        name=_describe(event, "name"), bio=_describe(event, "bio"),
        tz=account_tz(_uid(event), cfg) or "server default", quiet=quiet, font=font))


@client.Command(command="TimeInterval (Name|Bio) (\\d+)")
async def timeinterval(event):
    await event.edit(client.STRINGS["wait"])
    kind = _kind(event.pattern_match.group(1))
    minutes = int(event.pattern_match.group(2))
    if not 1 <= minutes <= 1440:
        return await event.edit(client.getstrings(STRINGS)["badinterval"])
    cfg = load_cfg(event.client.DB)
    cfg[kind].update(interval=minutes, next=0)
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["interval"].format(KINDS[kind]["title"], minutes))


@client.Command(command="TimeOrder (Name|Bio) (Random|Order)")
async def timeorder(event):
    await event.edit(client.STRINGS["wait"])
    kind = _kind(event.pattern_match.group(1))
    order = _kind(event.pattern_match.group(2))
    cfg = load_cfg(event.client.DB)
    cfg[kind].update(order=order, index=-1)
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["order"].format(KINDS[kind]["title"], order))


@client.Command(command="TimeQuiet (Off|\\d{1,2}\\-\\d{1,2})")
async def timequiet(event):
    await event.edit(client.STRINGS["wait"])
    value = event.pattern_match.group(1)
    cfg = load_cfg(event.client.DB)
    if value.lower() == "off":
        cfg["quiet"] = None
        save_cfg(event.client.DB, cfg)
        return await event.edit(client.getstrings(STRINGS)["quietoff"])
    start, end = (int(part) for part in value.split("-"))
    if not (0 <= start <= 23 and 0 <= end <= 23) or start == end:
        return await event.edit(client.getstrings(STRINGS)["badquiet"])
    cfg["quiet"] = [start, end]
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["quiet"].format(f"{start:02d}-{end:02d}"))


@client.Command(command="TimeZone (.+)")
async def timezone(event):
    await event.edit(client.STRINGS["wait"])
    value = event.pattern_match.group(1).strip()
    cfg = load_cfg(event.client.DB)
    if value.lower() == "off":
        cfg["tz"] = None
        save_cfg(event.client.DB, cfg)
        return await event.edit(client.getstrings(STRINGS)["tzoff"])
    try:
        ZoneInfo(value)
    except Exception:
        return await event.edit(client.getstrings(STRINGS)["badtz"].format(value))
    cfg["tz"] = value
    for kind in KINDS:
        cfg[kind]["next"] = 0
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["tz"].format(value))


@client.Command(command="TimeFont ?(.*)")
async def timefont(event):
    await event.edit(client.STRINGS["wait"])
    value = event.pattern_match.group(1).strip().lower()
    now = now_in(account_tz(_uid(event), load_cfg(event.client.DB))).strftime("%H:%M")
    if not value:
        rows = [f"`{number}` ➜ {client.functions.create_font(now, number)}" for number in client.functions.FONTS]
        return await event.edit(client.getstrings(STRINGS)["fonts"].format("\n".join(rows)))
    if value in ("random", "random2"):
        font = value
    elif value.isdigit() and int(value) in client.functions.FONTS:
        font = int(value)
    else:
        return await event.edit(client.getstrings(STRINGS)["badfont"])
    event.client.DB.set_key("TIME_FONT", font)
    cfg = load_cfg(event.client.DB)
    for kind in KINDS:
        cfg[kind]["next"] = 0
        cfg[kind]["last"] = ""
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["font"].format(font, client.functions.create_font(now, font)))


@client.Command(command="TimePreview (Name|Bio)")
async def timepreview(event):
    await event.edit(client.STRINGS["wait"])
    kind = _kind(event.pattern_match.group(1))
    spec = KINDS[kind]
    db = event.client.DB
    items = db.get_key(spec["list"]) or []
    if not items:
        return await event.edit(client.getstrings(STRINGS)["previewempty"].format(spec["title"]))
    cfg = load_cfg(db)
    text = await render(db, _uid(event), cfg, items[pick_index(cfg[kind], items)])
    result = client.getstrings(STRINGS)["preview"].format(spec["title"], len(text), text)
    if too_long(kind, text, event.client):
        result += "\n\n" + client.getstrings(STRINGS)["toolong"]
    await event.edit(result)


@client.Command(command="TimeNow (Name|Bio)")
async def timenow(event):
    await event.edit(client.STRINGS["wait"])
    kind = _kind(event.pattern_match.group(1))
    title = KINDS[kind]["title"]
    status, detail = (await run_kind(kind, only=_uid(event), force=True)).get(_uid(event), ("empty", ""))
    if status in ("updated", "same"):
        return await event.edit(client.getstrings(STRINGS)["now"].format(title, detail))
    reason = {"empty": "the list is empty", "flood": f"flood wait {detail}s"}.get(status, detail or status)
    await event.edit(client.getstrings(STRINGS)["nonow"].format(title, reason))


async def restore(event, kind):
    db = event.client.DB
    cfg = load_cfg(db)
    st = cfg[kind]
    original = st.get("original")
    db.set_key(KINDS[kind]["mode"], "OFF")
    if not original:
        return None
    if kind == "name":
        await event.client(functions.account.UpdateProfileRequest(first_name=original["first"], last_name=original["last"]))
        shown = f"`{original['first']} {original['last']}`".strip()
    else:
        await event.client(functions.account.UpdateProfileRequest(about=original["about"]))
        shown = f"`{original['about']}`"
    st.update(original=None, last="", next=0)
    save_cfg(db, cfg)
    return shown


@client.Command(command="TimeRestore (Name|Bio|All)")
async def timerestore(event):
    await event.edit(client.STRINGS["wait"])
    choice = _kind(event.pattern_match.group(1))
    kinds = list(KINDS) if choice == "all" else [choice]
    lines = []
    for kind in kinds:
        title = KINDS[kind]["title"]
        try:
            shown = await restore(event, kind)
        except Exception as exc:
            lines.append(f"{title}: ⚠️ `{type(exc).__name__}`")
            continue
        lines.append(f"{title}: {shown}" if shown else client.getstrings(STRINGS)["norestore"].format(title))
    await event.edit(client.getstrings(STRINGS)["restored"].format("\n" + "\n".join(lines)))
