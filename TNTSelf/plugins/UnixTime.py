import re
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import jdatetime

from TNTSelf import client

__NAME__ = "Unix Time"
__INFO__ = {
    "Help": "To Convert A Date And Time To Unix Timestamp And Back!",
    "Commands": {
        "{CMD}ToUnix <Date> <Time>": {
            "Help": "To Convert Date And Time To Unix Timestamp",
            "Input": {
                "<Date>": "YYYY/MM/DD ( Gregorian ) Or PYYYY/MM/DD ( Persian ), Or `now`",
                "<Time>": "HH:MM Or HH:MM:SS ( Optional, Default 00:00 )"
            },
            "Note": "Add A Zone At The End, For Example `UTC` Or `Europe/Berlin`. The Default Zone Is Asia/Tehran."
        },
        "{CMD}FromUnix <Timestamp>": {
            "Help": "To Convert Unix Timestamp ( Seconds Or Milliseconds ) To Date And Time",
            "Input": {
                "<Timestamp>": "Unix Timestamp Like 1700000000"
            },
            "Note": "Add A Zone At The End, For Example `FromUnix 1700000000 UTC`."
        },
        "{CMD}UnixNow": {
            "Help": "To Get The Current Unix Timestamp"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tounix": "**{STR} Unix Timestamp:** ( `{}` )\n**{STR} Milliseconds:** ( `{}` )\n\n**{STR} Input:** ( `{}` )\n**{STR} Zone:** ( `{}` )\n**{STR} UTC:** ( `{}` )",
    "fromunix": "**{STR} Unix Timestamp:** ( `{}` )\n\n**{STR} UTC:** ( `{}` )\n**{STR} {}:** ( `{}` )\n**{STR} Persian:** ( `{}` )\n**{STR} ISO 8601:** ( `{}` )",
    "now": "**{STR} Unix Now:** ( `{}` )\n**{STR} Milliseconds:** ( `{}` )\n**{STR} UTC:** ( `{}` )",
    "badzone": "**{STR} Unknown Time Zone** ( `{}` )**. Use Names Like** `UTC` **Or** `Asia/Tehran`**.**",
    "baddate": "**{STR} Invalid Date Or Time! Example:** `{CMD}ToUnix 2025/01/31 18:30`",
    "badts": "**{STR} Invalid Timestamp! Example:** `{CMD}FromUnix 1700000000`",
}

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
DEFAULT_ZONE = "Asia/Tehran"


def zone_of(name):
    name = (name or DEFAULT_ZONE).strip()
    if name.upper() == "UTC":
        return timezone.utc, "UTC"
    return ZoneInfo(name), name


def parse_datetime(raw, tz):
    raw = raw.translate(DIGITS).strip()
    if raw.lower() in ("now", "today"):
        return datetime.now(tz)
    match = re.match(r"^(p)?(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})(?:[ T]+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$", raw, re.I)
    if not match:
        raise ValueError("format")
    persian, year, month, day, hour, minute, second = match.groups()
    year, month, day = int(year), int(month), int(day)
    if persian or year < 1700:
        gdate = jdatetime.date(year, month, day).togregorian()
        year, month, day = gdate.year, gdate.month, gdate.day
    return datetime(year, month, day, int(hour or 0), int(minute or 0), int(second or 0), tzinfo=tz)


@client.Command(command=r"ToUnix (.+)")
async def tounix(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    raw = event.pattern_match.group(1).strip()
    zone_name = None
    match = re.search(r"\s+([A-Za-z_]+(?:/[A-Za-z_\-+0-9]+)*)$", raw)
    if match and not re.fullmatch(r"now|today|p?\d+", match.group(1), re.I):
        zone_name, raw = match.group(1), raw[:match.start()]
    try:
        tz, label = zone_of(zone_name)
    except Exception:
        return await event.edit(strings["badzone"].format(zone_name))
    try:
        moment = parse_datetime(raw, tz)
    except Exception:
        return await event.edit(strings["baddate"].replace("{CMD}", client.CMD))
    stamp = int(moment.timestamp())
    await event.edit(strings["tounix"].format(stamp, stamp * 1000, moment.strftime("%Y-%m-%d %H:%M:%S"), label,
                                              datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")))


@client.Command(command=r"FromUnix (\-?\d+)(?: (\S+))?")
async def fromunix(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    stamp = int(event.pattern_match.group(1))
    zone_name = event.pattern_match.group(2)
    if abs(stamp) >= 10 ** 11:
        stamp //= 1000
    try:
        tz, label = zone_of(zone_name)
    except Exception:
        return await event.edit(strings["badzone"].format(zone_name))
    try:
        utc = datetime.fromtimestamp(stamp, timezone.utc)
        local = utc.astimezone(tz)
    except Exception:
        return await event.edit(strings["badts"].replace("{CMD}", client.CMD))
    jalali = jdatetime.datetime.fromgregorian(datetime=local)
    await event.edit(strings["fromunix"].format(
        stamp, utc.strftime("%Y-%m-%d %H:%M:%S"), label, local.strftime("%Y-%m-%d %H:%M:%S"),
        jalali.strftime("%Y/%m/%d %H:%M:%S"), local.isoformat()))


@client.Command(command="UnixNow")
async def unixnow(event):
    await event.edit(client.STRINGS["wait"])
    now = time.time()
    await event.edit(client.getstrings(STRINGS)["now"].format(
        int(now), int(now * 1000), datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")))
