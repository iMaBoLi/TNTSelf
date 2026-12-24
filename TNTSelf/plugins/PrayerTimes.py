"""Prayer times (اوقات شرعی) with Tehran Institute of Geophysics method and reminders."""
from datetime import datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import aiohttp
import jdatetime

from TNTSelf import client
from TNTSelf.functions.strings import themed

__NAME__ = "Prayer Times"
__INFO__ = {
    "Help": "To Get Prayer Times, Sahar And Iftar, Qibla And Automatic Reminders!",
    "Commands": {
        "{CMD}Azan <City>": {"Help": "Today Times Of A City ( Or Of Your Saved City )"},
        "{CMD}AzanSet <City>": {"Help": "To Save Your City"},
        "{CMD}AzanTomorrow <City>": {"Help": "Tomorrow Times"},
        "{CMD}AzanWeek <City>": {"Help": "Times Of The Next 7 Days"},
        "{CMD}Sahar <City>": {"Help": "Sahar And Iftar Times With Countdown"},
        "{CMD}Qibla <City>": {"Help": "Qibla Direction"},
        "{CMD}AzanAlert <On-Off>": {"Help": "To Get Reminders In This Chat"},
        "{CMD}AzanBefore <Minutes>": {"Help": "Also Remind Some Minutes Before ( 0 To Disable )"},
        "{CMD}AzanPick <Fajr Sunrise Dhuhr Asr Maghrib Isha>": {"Help": "Choose Which Times To Remind"},
        "{CMD}AzanStatus": {"Help": "To See Reminder Settings"},
    }
}
client.HELP.update({__NAME__: __INFO__})

NAMES = {
    "Imsak": "Imsak", "Fajr": "Fajr", "Sunrise": "Sunrise", "Dhuhr": "Dhuhr", "Asr": "Asr",
    "Sunset": "Sunset", "Maghrib": "Maghrib", "Isha": "Isha", "Midnight": "Midnight",
}
ALERTABLE = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]
DEFAULT_PICK = ["Fajr", "Dhuhr", "Maghrib"]
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
CACHE = {}
CITIES = {}


async def fetch(url):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json(content_type=None)


async def find_city(name):
    key = name.strip().lower()
    if key in CITIES:
        return CITIES[key]
    data = await fetch(f"https://geocoding-api.open-meteo.com/v1/search?name={quote(name.strip())}&count=10&language=fa")
    results = data.get("results") or []
    if not results:
        return None
    best = next((r for r in results if r.get("country_code") == "IR"), results[0])
    CITIES[key] = {"name": best["name"], "country": best.get("country", ""), "lat": best["latitude"],
                   "lon": best["longitude"], "zone": best.get("timezone") or "Asia/Tehran"}
    return CITIES[key]


def now_in(city):
    return datetime.now(ZoneInfo(city["zone"]))


async def timings(city, day):
    key = (city["lat"], city["lon"], day.isoformat())
    if key not in CACHE:
        data = await fetch(f"https://api.aladhan.com/v1/timings/{day:%d-%m-%Y}?latitude={city['lat']}"
                           f"&longitude={city['lon']}&method=7&timezonestring={quote(city['zone'])}")
        if len(CACHE) > 500:
            CACHE.clear()
        CACHE[key] = data["data"]
    return CACHE[key]


def moment(city, day, value):
    hour, minute = map(int, value.split()[0].split(":"))
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ZoneInfo(city["zone"]))


def span(delta):
    minutes = max(0, int(delta.total_seconds() // 60))
    hours, minutes = divmod(minutes, 60)
    return (f"{hours} Hours And " if hours else "") + f"{minutes} Minutes"


def title(city, day, data):
    jalali = jdatetime.date.fromgregorian(date=day)
    hijri = data["date"]["hijri"]
    return (f"**֍ Prayer Times Of {city['name']}** ({city['country']})\n"
            f"📅 `{jalali.year}/{jalali.month:02d}/{jalali.day:02d}` · `{day.isoformat()}`\n"
            f"🌙 `{hijri['day']} {hijri['month']['en']} {hijri['year']}`")


async def city_for(event, raw):
    """City from the argument, else the saved one. Edits the message on failure."""
    if raw:
        city = await find_city(raw)
        if not city:
            await event.edit("**֍ City Not Found!**")
        return city
    city = event.client.DB.get_key("AZAN_CITY")
    if not city:
        await event.edit("**֍ First Save Your City:** `.AzanSet Tehran`")
    return city


async def next_time(city, names):
    now = now_in(city)
    for offset in (0, 1):
        day = now.date() + timedelta(days=offset)
        data = await timings(city, day)
        for name in names:
            when = moment(city, day, data["timings"][name])
            if when > now:
                return name, when, when - now
    return None


@client.Command(command=r"Azan(Tomorrow)?(?:\s+(.+))?")
async def azan(event):
    await event.edit(client.STRINGS["wait"])
    try:
        city = await city_for(event, event.pattern_match.group(2))
        if not city:
            return
        tomorrow = bool(event.pattern_match.group(1))
        day = now_in(city).date() + timedelta(days=int(tomorrow))
        data = await timings(city, day)
        lines = [title(city, day, data), ""]
        lines += [f"▪️ {NAMES[key]}: `{data['timings'][key].split()[0]}`" for key in NAMES]
        if not tomorrow:
            upcoming = await next_time(city, ALERTABLE)
            if upcoming:
                lines += ["", f"⏳ {span(upcoming[2])} Until {NAMES[upcoming[0]]}"]
        await event.edit("\n".join(lines))
    except Exception as exc:
        await event.edit("**֍ Could Not Get The Times:** " + str(exc)[:150])


@client.Command(command=r"AzanWeek(?:\s+(.+))?")
async def azanweek(event):
    await event.edit(client.STRINGS["wait"])
    try:
        city = await city_for(event, event.pattern_match.group(1))
        if not city:
            return
        start = now_in(city).date()
        lines = [f"**֍ Weekly Prayer Times Of {city['name']}**", "Fajr · Dhuhr · Maghrib", ""]
        for offset in range(7):
            day = start + timedelta(days=offset)
            t = (await timings(city, day))["timings"]
            jalali = jdatetime.date.fromgregorian(date=day)
            lines.append(f"`{jalali.month:02d}/{jalali.day:02d}` · `{t['Fajr'][:5]}` · `{t['Dhuhr'][:5]}` · `{t['Maghrib'][:5]}`")
        await event.edit("\n".join(lines))
    except Exception as exc:
        await event.edit("**֍ Could Not Get The Times:** " + str(exc)[:150])


@client.Command(command=r"Sahar(?:\s+(.+))?")
async def sahar(event):
    await event.edit(client.STRINGS["wait"])
    try:
        city = await city_for(event, event.pattern_match.group(1))
        if not city:
            return
        now = now_in(city)
        data = await timings(city, now.date())
        t = data["timings"]
        lines = [title(city, now.date(), data), "",
                 f"🍽 Suhoor (Imsak): `{t['Imsak'][:5]}`", f"**֍ Fajr Azan:** `{t['Fajr'][:5]}`",
                 f"🥣 Iftar (Maghrib Azan): `{t['Maghrib'][:5]}`"]
        upcoming = await next_time(city, ["Fajr", "Maghrib"])
        if upcoming:
            lines += ["", f"⏳ {span(upcoming[2])} Until {'Suhoor' if upcoming[0] == 'Fajr' else 'Iftar'}"]
        await event.edit("\n".join(lines))
    except Exception as exc:
        await event.edit("**֍ Could Not Get The Times:** " + str(exc)[:150])


@client.Command(command=r"Qibla(?:\s+(.+))?")
async def qibla(event):
    await event.edit(client.STRINGS["wait"])
    try:
        city = await city_for(event, event.pattern_match.group(1))
        if not city:
            return
        data = await fetch(f"https://api.aladhan.com/v1/qibla/{city['lat']}/{city['lon']}")
        degree = data["data"]["direction"]
        arrows = ["⬆️", "↗️", "➡️", "↘️", "⬇️", "↙️", "⬅️", "↖️"]
        await event.edit(f"**֍ Qibla Of {city['name']}**\n\n{arrows[round(degree / 45) % 8]} `{degree:.1f}°` "
                         f"Clockwise From North")
    except Exception as exc:
        await event.edit("**֍ Could Not Get The Direction:** " + str(exc)[:150])


@client.Command(command=r"AzanSet\s+(.+)")
async def azanset(event):
    await event.edit(client.STRINGS["wait"])
    try:
        city = await find_city(event.pattern_match.group(1))
    except Exception as exc:
        return await event.edit("**֍ City Search Failed:** " + str(exc)[:150])
    if not city:
        return await event.edit("**֍ City Not Found!**")
    event.client.DB.set_key("AZAN_CITY", city)
    await event.edit(f"**֍ City Saved:** {city['name']} ({city['country']})")


@client.Command(command=r"AzanAlert\s+(On|Off)")
async def azanalert(event):
    if event.pattern_match.group(1).lower() == "off":
        event.client.DB.del_key("AZAN_CHAT")
        return await event.edit("**֍ Prayer Reminders Are Off.**")
    if not event.client.DB.get_key("AZAN_CITY"):
        return await event.edit("**֍ First Save Your City:** `.AzanSet Tehran`")
    event.client.DB.set_key("AZAN_CHAT", event.chat_id)
    await event.edit("**֍ Prayer Reminders Will Be Sent In This Chat.**")


@client.Command(command=r"AzanBefore\s+(\d+)")
async def azanbefore(event):
    minutes = min(int(event.pattern_match.group(1).translate(DIGITS)), 120)
    event.client.DB.set_key("AZAN_BEFORE", minutes)
    await event.edit(f"**֍ Early Reminder:** `{minutes}` Minutes")


@client.Command(command=r"AzanPick\s+(.+)")
async def azanpick(event):
    words = {w.lower() for w in event.pattern_match.group(1).replace(",", " ").split()}
    picked = [name for name in ALERTABLE if name.lower() in words]
    if not picked:
        return await event.edit("**֍ Use:** `" + " ".join(ALERTABLE) + "`")
    event.client.DB.set_key("AZAN_PICK", picked)
    await event.edit("**֍ Reminders For:** " + ", ".join(NAMES[n] for n in picked))


@client.Command(command=r"AzanStatus")
async def azanstatus(event):
    db = event.client.DB
    city = db.get_key("AZAN_CITY")
    await event.edit("**֍ Prayer Reminder Status**\n\n"
                     f"City: `{city['name'] if city else '-'}`\n"
                     f"Reminders: `{'On' if db.get_key('AZAN_CHAT') else 'Off'}`\n"
                     f"Early: `{db.get_key('AZAN_BEFORE') or 0}` Minutes\n"
                     f"Times: {', '.join(NAMES[n] for n in db.get_key('AZAN_PICK') or DEFAULT_PICK)}")


async def azan_tick():
    for app in list(client.clients.values()):
        try:
            chat, city = app.DB.get_key("AZAN_CHAT"), app.DB.get_key("AZAN_CITY")
            if not chat or not city or app.DB.get_key("SELFALL") == "OFF":
                continue
            now = now_in(city).replace(second=0, microsecond=0)
            before = app.DB.get_key("AZAN_BEFORE") or 0
            for offset in {0, before}:
                target = now + timedelta(minutes=offset)
                data = await timings(city, target.date())
                for name in app.DB.get_key("AZAN_PICK") or DEFAULT_PICK:
                    if moment(city, target.date(), data["timings"][name]) != target:
                        continue
                    if offset:
                        message = f"⏰ {offset} Minutes Until {NAMES[name]} In {city['name']}"
                    else:
                        message = f"**֍ {NAMES[name]}** In {city['name']}\n🕰 `{target:%H:%M}`"
                    await app.send_message(chat, themed(message))
        except Exception:
            client.LOGS.warning("Prayer reminder failed", exc_info=True)


client.scheduler.add_job(azan_tick, "cron", second=2, id="azan_tick", replace_existing=True)
