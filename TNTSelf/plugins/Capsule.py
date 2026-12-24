"""Time capsules: lock a message or file now and open it later in the same chat."""
import calendar
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import jdatetime

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Capsule"
client.HELP.update({__NAME__: {
    "Help": "Lock A Message Or File And Open It Months Or Years Later.",
    "Commands": {
        "{CMD}Capsule <Time> [Text]": {
            "Help": "To Lock A Capsule For This Chat (Reply To A Message Or File To Put It Inside).",
            "Note": "Time: 10m, 2h, 30d, 2w, 6mo, 1y, 1y6mo, 2027-03-21, 1406/01/01 Or 2027-03-21_18:30."},
        "{CMD}CapsuleMe <Time> [Text]": {"Help": "A Capsule To Your Future Self, Opened In Realm Chat."},
        "{CMD}Capsules [Here]": {"Help": "To See The Locked Capsules And Their Countdown."},
        "{CMD}CapsuleDelay <Number> <Time>": {"Help": "To Move The Opening Further."},
        "{CMD}CapsuleRepeat <Number> <Yearly/Monthly/Weekly/Off>": {"Help": "To Open It Again Every Period."},
        "{CMD}CapsuleOpen <Number>": {"Help": "To Open A Capsule Now."},
        "{CMD}CapsuleDel <Number/All>": {"Help": "To Destroy A Capsule."},
    },
}})

KEY = "CAPSULES"
ZONE = ZoneInfo("Asia/Tehran")
MAX_CAPSULES, MAX_TRIES = 100, 5
REPEATS = {"Yearly": "1y", "Monthly": "1mo", "Weekly": "1w"}
UNIT = re.compile(r"(\d+)(y|mo|w|d|h|m)", re.IGNORECASE)


def load(app):
    return app.DB.get_key(KEY) or {"next": 1, "items": {}}


def save(app, data):
    app.DB.set_key(KEY, data)


def add_months(moment, months):
    year, month = divmod(moment.month - 1 + months, 12)
    year += moment.year
    return moment.replace(year=year, month=month + 1,
                          day=min(moment.day, calendar.monthrange(year, month + 1)[1]))


def parse_time(value, start=None):
    """The opening moment for a duration or a date, or None when it is not valid."""
    start = start or datetime.now(ZONE)
    try:
        date = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:_(\d{1,2}):(\d{2}))?", value)
        if date:
            year, month, day = map(int, date.groups()[:3])
            hour, minute = int(date[4] or 9), int(date[5] or 0)
            if year < 1700:  # Jalali
                moment = jdatetime.datetime(year, month, day, hour, minute).togregorian()
            else:
                moment = datetime(year, month, day, hour, minute)
            return moment.replace(tzinfo=ZONE)
        parts = UNIT.findall(value)
        if not parts or "".join(a + b for a, b in parts).lower() != value.lower():
            return None
        moment = start
        for amount, unit in parts:
            amount, unit = int(amount), unit.lower()
            if unit in ("y", "mo"):
                moment = add_months(moment, amount * (12 if unit == "y" else 1))
            else:
                name = {"w": "weeks", "d": "days", "h": "hours", "m": "minutes"}[unit]
                moment += timedelta(**{name: amount})
        return moment
    except (ValueError, OverflowError):
        return None


def when_text(stamp):
    moment = datetime.fromtimestamp(stamp, ZONE)
    jalali = jdatetime.datetime.fromgregorian(datetime=moment.replace(tzinfo=None))
    return f"{moment:%Y/%m/%d %H:%M} ({jalali.strftime('%Y/%m/%d')})"


def left_text(stamp):
    seconds = max(0, int(stamp - time.time()))
    days, rest = divmod(seconds, 86400)
    hours, minutes = rest // 3600, rest % 3600 // 60
    return f"{days}d {hours}h {minutes}m"


async def open_capsule(app, item):
    created = datetime.fromtimestamp(item["created"], ZONE)
    jalali = jdatetime.datetime.fromgregorian(datetime=created.replace(tzinfo=None)).strftime("%Y/%m/%d")
    header = f"**֍ Time Capsule Opened!** ⏳\n\n**֍ Locked On:** `{created:%Y/%m/%d %H:%M}` (`{jalali}`)"
    with untouched():
        body = f"\n\n{item['text']}" if item.get("text") else ""
        await app.send_message(item["chat"], (header + body)[:4096])
    if item.get("media"):
        with untouched():
            await app.copy_message(item["chat"], item.get("vault", "me"), item["media"])


async def lock(event, chat_id, title):
    app = event.client
    moment = parse_time(event.pattern_match.group(1))
    if not moment or moment.timestamp() < time.time() + 60:
        return await event.edit("**֍ The Time Is Not Valid.**\n\n**֍ Examples:** `10m` `30d` `1y` `2027-03-21` `1406/01/01`")
    text = (event.pattern_match.group(2) or "").strip()
    reply = event.reply_message
    media = None
    if reply and reply.media and not reply.web_page:
        try:
            media = (await app.copy_message(app.REALM, event.chat_id, reply.id)).id
        except Exception as exc:
            client.LOGS.warning("Capsule copy failed: %s", exc)
            return await event.edit("**֍ This File Can Not Be Copied, So It Can Not Be Locked.**")
    elif reply and reply.text:
        text = f"{text}\n\n{reply.text}".strip()
    if not text and not media:
        return await event.edit("**֍ Write A Text Or Reply To A Message.**")
    data = load(app)
    if len(data["items"]) >= MAX_CAPSULES:
        return await event.edit(f"**֍ You Can Lock Up To** `{MAX_CAPSULES}` **Capsules.**")
    number = data["next"]
    data["next"] = number + 1
    data["items"][str(number)] = {"chat": chat_id, "title": title, "text": text[:3800], "media": media, "vault": app.REALM,
                                  "created": time.time(), "due": moment.timestamp(), "repeat": None, "tries": 0}
    save(app, data)
    await event.edit(f"**֍ Capsule** `#{number}` **Is Locked!** 🔒\n\n**֍ Opens On:** `{when_text(moment.timestamp())}`\n"
                     f"**֍ Time Left:** `{left_text(moment.timestamp())}`")


@client.Command(command=r"Capsule\s+(\S+)(?:\s+([\s\S]+))?", allowedits=False)
async def capsule(event):
    chat = await event.client.get_chat(event.chat_id)
    await lock(event, event.chat_id, chat.title or chat.first_name or "This Chat")


@client.Command(command=r"CapsuleMe\s+(\S+)(?:\s+([\s\S]+))?", allowedits=False)
async def capsule_me(event):
    await lock(event, event.client.REALM, "Realm Chat")


@client.Command(command=r"Capsules(?:\s+(Here))?")
async def capsule_list(event):
    items = load(event.client)["items"]
    here = bool(event.pattern_match.group(1))
    rows = sorted(((n, item) for n, item in items.items() if not here or item["chat"] == event.chat_id),
                  key=lambda pair: pair[1]["due"])
    if not rows:
        return await event.edit("**֍ There Is No Locked Capsule.**")
    lines = [f"**֍ Locked Capsules:** `{len(rows)}`", ""]
    for number, item in rows[:30]:
        repeat = f" 🔁 {item['repeat']}" if item.get("repeat") else ""
        lines += [f"🔒 `#{number}` **{item['title']}**{repeat}",
                  f"▪️ `{when_text(item['due'])}` **- Left:** `{left_text(item['due'])}`"]
    await event.edit("\n".join(lines))


@client.Command(command=r"CapsuleDelay\s+(\d+)\s+(\S+)", allowedits=False)
async def capsule_delay(event):
    data = load(event.client)
    number, value = event.pattern_match.group(1), event.pattern_match.group(2)
    item = data["items"].get(number)
    if not item:
        return await event.edit("**֍ The Capsule Was Not Found.**")
    moment = parse_time(value, datetime.fromtimestamp(item["due"], ZONE))
    if not moment or moment.timestamp() <= item["due"]:
        return await event.edit("**֍ The New Time Must Be Later Than The Old One.**")
    item["due"] = moment.timestamp()
    save(event.client, data)
    await event.edit(f"**֍ Capsule** `#{number}` **Opens On** `{when_text(item['due'])}`")


@client.Command(command=r"CapsuleRepeat\s+(\d+)\s+(Yearly|Monthly|Weekly|Off)")
async def capsule_repeat(event):
    data = load(event.client)
    number, value = event.pattern_match.group(1), event.pattern_match.group(2).title()
    item = data["items"].get(number)
    if not item:
        return await event.edit("**֍ The Capsule Was Not Found.**")
    item["repeat"] = None if value == "Off" else value
    save(event.client, data)
    await event.edit(f"**֍ Capsule** `#{number}` **Repeat:** `{value}`")


@client.Command(command=r"CapsuleOpen\s+(\d+)", allowedits=False)
async def capsule_open(event):
    number = event.pattern_match.group(1)
    data = load(event.client)
    item = data["items"].get(number)
    if not item:
        return await event.edit("**֍ The Capsule Was Not Found.**")
    # Removed first so the scheduler can not send the same capsule meanwhile.
    data["items"].pop(number)
    save(event.client, data)
    try:
        await open_capsule(event.client, item)
    except Exception:
        data = load(event.client)
        data["items"][number] = item
        save(event.client, data)
        raise
    await event.delete()


@client.Command(command=r"CapsuleDel\s+(\d+|All)")
async def capsule_delete(event):
    data = load(event.client)
    target = event.pattern_match.group(1)
    if target.lower() == "all":
        data["items"] = {}
    elif not data["items"].pop(target, None):
        return await event.edit("**֍ The Capsule Was Not Found.**")
    save(event.client, data)
    await event.edit("**֍ Destroyed.** 💥")


async def open_due():
    for app in list(client.clients.values()):
        try:
            due = [n for n, item in load(app)["items"].items() if item["due"] <= time.time()]
            for number in due:
                item = load(app)["items"].get(number)
                if not item:
                    continue
                error = None
                try:
                    await open_capsule(app, item)
                except Exception as exc:
                    error = exc
                    client.LOGS.warning("Capsule %s could not be opened: %s", number, exc)
                data = load(app)
                item = data["items"].get(number)
                if not item:
                    continue
                if error and item["tries"] + 1 < MAX_TRIES:
                    item["tries"] += 1
                    item["due"] = time.time() + 600
                elif error:
                    data["items"].pop(number)
                    await app.send_message(app.REALM, f"**֍ Capsule** `#{number}` **Could Not Be Sent To {item['title']}.**\n\n"
                                                 f"{item.get('text') or ''}"[:4096])
                elif item.get("repeat"):
                    item["tries"] = 0
                    while item["due"] <= time.time():
                        item["due"] = parse_time(REPEATS[item["repeat"]],
                                                 datetime.fromtimestamp(item["due"], ZONE)).timestamp()
                else:
                    data["items"].pop(number)
                save(app, data)
        except Exception:
            client.LOGS.exception("Capsule job failed")


client.scheduler.add_job(open_due, "interval", seconds=30, id="time_capsules", replace_existing=True)
