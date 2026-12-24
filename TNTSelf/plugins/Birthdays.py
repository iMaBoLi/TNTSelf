"""Birthdays and yearly occasions with Jalali dates, reminders and automatic greetings."""
import random
from datetime import date, datetime
from zoneinfo import ZoneInfo

import jdatetime

from TNTSelf import client
from TNTSelf.theme import Raw

__NAME__ = "Birthdays"
__INFO__ = {
    "Help": "To Remember Birthdays And Occasions And Congratulate Automatically!",
    "Commands": {
        "{CMD}AddBirthday <Date> <Name>": {
            "Help": "To Add A Birthday ( Reply To A User Or Write A Name )",
            "Note": "Dates: 1380/05/12, 05/12 Or 2001-08-03. A Yearly Occasion Is Added The Same Way."},
        "{CMD}DelBirthday <ID>": {"Help": "To Delete"},
        "{CMD}Birthdays <Count>": {"Help": "To See Upcoming Birthdays"},
        "{CMD}BirthdayToday": {"Help": "Today Birthdays"},
        "{CMD}BirthdayInfo <ID>": {"Help": "Age, Days Left, Zodiac And More"},
        "{CMD}BirthdayMonth <1-12>": {"Help": "Birthdays Of A Jalali Month"},
        "{CMD}BirthdayAuto <ID> <On-Off>": {"Help": "Congratulate This User In Private Automatically"},
        "{CMD}BirthdayChat <ID> <On-Off>": {"Help": "Congratulate In The Current Chat"},
        "{CMD}BirthdayMsg <Text>": {"Help": "Custom Greeting With {name} And {age}, Off To Reset"},
        "{CMD}BirthdayTime <HH:MM>": {"Help": "When Greetings And Reminders Are Sent"},
        "{CMD}BirthdayRemind <Days>": {"Help": "Remind Me Some Days Before In Realm Chat"},
        "{CMD}BirthdayTest <ID>": {"Help": "To Preview The Greeting"},
    }
}
client.HELP.update({__NAME__: __INFO__})

ZONE = ZoneInfo("Asia/Tehran")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
KEY = "BIRTHDAYS"
MONTHS = ["Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar", "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"]
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
GREETINGS = [
    "🎉 Happy Birthday Dear {name}! I Hope Your New Year Is Full Of Good Things.",
    "🎂 Happy Birthday {name}! Stay Healthy And Keep Smiling.",
    "🎈 {name}, Happy Birthday! May All Your Beautiful Wishes Come True.",
    "🥳 Happy Birthday {name}! Today Is Your Day, Enjoy It.",
]


def today():
    return datetime.now(ZONE).date()


def items(app):
    return app.DB.get_key(KEY) or []


def clean(text):
    return " ".join(str(text or "").replace("`", "").replace("*", "").replace("[", "").replace("]", "").split())[:40]


def parse_date(raw):
    """Return (jalali_year_or_0, jalali_month, jalali_day) or None."""
    parts = raw.translate(DIGITS).replace("-", "/").replace(".", "/").split("/")
    if not all(p.isdigit() for p in parts) or len(parts) not in (2, 3):
        return None
    numbers = [int(p) for p in parts]
    try:
        if len(numbers) == 2:
            jdatetime.date(1403, *numbers)  # 1403 is a leap year, so 12/30 is accepted
            return (0, *numbers)
        if numbers[0] > 1700:
            converted = jdatetime.date.fromgregorian(date=date(*numbers))
            numbers = [converted.year, converted.month, converted.day]
        if jdatetime.date(*numbers).togregorian() > today():
            return None
        return tuple(numbers)
    except ValueError:
        return None


def occurrence(item, year):
    """Gregorian date of the celebration in a Jalali year (12/30 falls back to 12/29)."""
    day = item["d"]
    while True:
        try:
            return jdatetime.date(year, item["m"], day).togregorian()
        except ValueError:
            day -= 1


def upcoming(item):
    """(days left, jalali year of the next celebration)."""
    now = today()
    year = jdatetime.date.fromgregorian(date=now).year
    when = occurrence(item, year)
    if when < now:
        year += 1
        when = occurrence(item, year)
    return (when - now).days, year


def line(item):
    days, year = upcoming(item)
    age = f" · {year - item['y']} Years" if item["y"] else ""
    left = "🎉 Today" if days == 0 else f"In {days} Days"
    flags = ("📩" if item.get("auto") else "") + ("💬" if item.get("chat") else "")
    return f"`#{item['id']}` **{item['name']}** · {item['d']} {MONTHS[item['m'] - 1]}{age} · {left} {flags}"


def greeting(app, item):
    _, year = upcoming(item)
    custom = app.DB.get_key("BIRTHDAY_MSG")
    template = custom or random.choice(GREETINGS)
    age = str(year - item["y"]) if item["y"] else ""
    text = template.replace("{name}", item["name"]).replace("{age}", age)
    return Raw(text) if custom else text


def find(app, number):
    rows = items(app)
    return rows, next((r for r in rows if r["id"] == int(number)), None)


@client.Command(command=r"AddBirthday\s+(\S+)(?:\s+(.+))?")
async def addbirthday(event):
    parsed = parse_date(event.pattern_match.group(1))
    if not parsed:
        return await event.edit("**֍ The Date Is Not Valid!** Example: `.AddBirthday 1380/05/12 Ali`")
    name, userid = clean(event.pattern_match.group(2)), 0
    if event.is_reply:
        sender = event.reply_message.sender
        userid = int(event.reply_message.sender_id or 0)
        name = name or clean(getattr(sender, "first_name", None) or getattr(sender, "title", None))
    elif event.is_private and not name:
        userid = event.chat_id
        name = clean(getattr(event.chat, "first_name", None))
    if not name:
        return await event.edit("**֍ Write A Name Or Reply To A User!**")
    rows = items(event.client)
    item = {"id": max((r["id"] for r in rows), default=0) + 1, "name": name, "user": userid,
            "y": parsed[0], "m": parsed[1], "d": parsed[2], "auto": False, "chat": 0}
    rows.append(item)
    event.client.DB.set_key(KEY, rows)
    await event.edit("**֍ Saved:**\n" + line(item))


@client.Command(command=r"DelBirthday\s+(\d+)")
async def delbirthday(event):
    rows, item = find(event.client, event.pattern_match.group(1))
    if not item:
        return await event.edit("**֍ Not Found!**")
    rows.remove(item)
    event.client.DB.set_key(KEY, rows)
    await event.edit(f"**֍ Deleted:** {item['name']}")


@client.Command(command=r"Birthdays(?:\s+(\d+))?")
async def birthdays(event):
    rows = sorted(items(event.client), key=lambda r: upcoming(r)[0])
    if not rows:
        return await event.edit("**֍ No Birthday Is Saved!**")
    count = min(int(event.pattern_match.group(1) or 20), 50)
    await event.edit("\n".join(["**֍ Upcoming Birthdays:**", ""] + [line(r) for r in rows[:count]])[:4000])


@client.Command(command=r"BirthdayToday")
async def birthdaytoday(event):
    rows = [line(r) for r in items(event.client) if upcoming(r)[0] == 0]
    await event.edit("\n".join(["**֍ Today:**", ""] + rows) if rows else "**֍ No Birthday Today.**")


@client.Command(command=r"BirthdayMonth\s+(\d+)")
async def birthdaymonth(event):
    month = int(event.pattern_match.group(1))
    if not 1 <= month <= 12:
        return await event.edit("**֍ Month Must Be 1 To 12!**")
    rows = sorted((r for r in items(event.client) if r["m"] == month), key=lambda r: r["d"])
    text = "\n".join([f"**֍ {MONTHS[month - 1]}:**", ""] + [line(r) for r in rows])
    await event.edit(text[:4000] if rows else f"**֍ No Birthday In {MONTHS[month - 1]}.**")


@client.Command(command=r"BirthdayInfo\s+(\d+)")
async def birthdayinfo(event):
    _, item = find(event.client, event.pattern_match.group(1))
    if not item:
        return await event.edit("**֍ Not Found!**")
    days, year = upcoming(item)
    lines = [f"**֍ {item['name']}**", "", f"📅 {item['d']} {MONTHS[item['m'] - 1]} {item['y'] or ''}",
             f"**֍ Sign:** {SIGNS[item['m'] - 1]}", f"**֍ Next Birthday In:** {days} Days",
             f"**֍ Next Birthday:** {WEEKDAYS[occurrence(item, year).weekday()]}"]
    if item["y"]:
        born = jdatetime.date(item["y"], item["m"], item["d"]).togregorian()
        lived = (today() - born).days
        lines += [f"**֍ Next Age:** {year - item['y']}", f"**֍ Born On:** {WEEKDAYS[born.weekday()]}",
                  f"**֍ Days Lived:** {lived:,}", f"🏁 Days Until Day {(lived // 1000 + 1) * 1000:,}: {1000 - lived % 1000}"]
    await event.edit("\n".join(lines))


@client.Command(command=r"Birthday(Auto|Chat)\s+(\d+)\s+(On|Off)")
async def birthdaytoggle(event):
    kind, number, state = event.pattern_match.group(1).lower(), event.pattern_match.group(2), event.pattern_match.group(3)
    rows, item = find(event.client, number)
    if not item:
        return await event.edit("**֍ Not Found!**")
    enabled = state.lower() == "on"
    if kind == "auto":
        if enabled and not item["user"]:
            return await event.edit("**֍ This Item Has No User! Add It By Reply.**")
        item["auto"] = enabled
    else:
        item["chat"] = event.chat_id if enabled else 0
    event.client.DB.set_key(KEY, rows)
    await event.edit("**֍ Updated:**\n" + line(item))


@client.Command(command=r"BirthdayMsg\s+([\s\S]+)")
async def birthdaymsg(event):
    text = event.pattern_match.group(1).strip()
    if text.lower() == "off":
        event.client.DB.del_key("BIRTHDAY_MSG")
        return await event.edit("**֍ Default Greetings Are Used Again.**")
    event.client.DB.set_key("BIRTHDAY_MSG", text[:1000])
    await event.edit("**֍ Greeting Saved.**")


@client.Command(command=r"BirthdayTime\s+(\d{1,2}):(\d{2})")
async def birthdaytime(event):
    hour, minute = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if hour > 23 or minute > 59:
        return await event.edit("**֍ The Time Is Not Valid!**")
    event.client.DB.set_key("BIRTHDAY_TIME", f"{hour:02d}:{minute:02d}")
    await event.edit(f"**֍ Birthday Time:** `{hour:02d}:{minute:02d}` (Tehran)")


@client.Command(command=r"BirthdayRemind\s+(\d+)")
async def birthdayremind(event):
    days = min(int(event.pattern_match.group(1)), 60)
    event.client.DB.set_key("BIRTHDAY_BEFORE", days)
    await event.edit(f"**֍ You Will Be Reminded** `{days}` **Days Before And On The Day.**")


@client.Command(command=r"BirthdayTest\s+(\d+)")
async def birthdaytest(event):
    _, item = find(event.client, event.pattern_match.group(1))
    if not item:
        return await event.edit("**֍ Not Found!**")
    await event.edit(greeting(event.client, item))


async def birthday_tick():
    now = datetime.now(ZONE)
    for app in list(client.clients.values()):
        try:
            if app.DB.get_key("SELFALL") == "OFF" or f"{now:%H:%M}" < (app.DB.get_key("BIRTHDAY_TIME") or "09:00"):
                continue
            rows = items(app)
            before = app.DB.get_key("BIRTHDAY_BEFORE")
            before = 1 if before is None else before
            stamp = today().isoformat()
            due = [r for r in rows if r.get("sent") != stamp and upcoming(r)[0] in (0, before)]
            if not due:
                continue
            # Mark first so a failing send cannot repeat every minute.
            for item in due:
                item["sent"] = stamp
            app.DB.set_key(KEY, rows)
            for item in due:
                try:
                    days = upcoming(item)[0]
                    note = "Today" if days == 0 else f"In {days} Days"
                    await app.send_message(app.REALM, f"**֍ Birthday Reminder ({note}):\n{line(item)}**")
                    if days == 0 and item.get("auto") and item["user"]:
                        await app.send_message(item["user"], greeting(app, item))
                    if days == 0 and item.get("chat") and not (item.get("auto") and item["chat"] == item["user"]):
                        await app.send_message(item["chat"], greeting(app, item))
                except Exception:
                    client.LOGS.warning("Birthday message failed", exc_info=True)
        except Exception:
            client.LOGS.warning("Birthday check failed", exc_info=True)


client.scheduler.add_job(birthday_tick, "cron", second=20, id="birthday_tick", replace_existing=True)
