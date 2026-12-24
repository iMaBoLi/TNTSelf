import math
import re
from datetime import date, datetime, timedelta

import jdatetime

from TNTSelf import client
from TNTSelf.functions.strings import themed

__NAME__ = "Convert Date"
__INFO__ = {
    "Help": "Convert Dates Between Gregorian, Persian (Solar Hijri) And Islamic (Hijri) Calendars, Plus Age And Date Math.",
    "Commands": {
        "{CMD}ConvertDate <YYYY/MM/DD>": {"Help": "Gregorian → Persian + Hijri. Without A Date: Today."},
        "{CMD}ConvertEnDate <YYYY/MM/DD>": {"Help": "Persian → Gregorian + Hijri."},
        "{CMD}ConvertHijri <YYYY/MM/DD>": {"Help": "Islamic Hijri → Gregorian + Persian."},
        "{CMD}DateDiff <Date1> <Date2>": {"Help": "Days/Months/Years Between Two Gregorian Dates (Use `today` Too)."},
        "{CMD}DateAdd <Date> <+-Days>": {"Help": "Add / Subtract Days, e.g. DateAdd Today +45"},
        "{CMD}Age <YYYY/MM/DD>": {"Help": "Age From A Gregorian Birth Date. Prefix With `p` For Persian: Age P1375/5/3"},
    },
}
client.HELP.update({__NAME__: __INFO__})

DAYS_FA = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS_FA = ["Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar", "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"]
MONTHS_HIJRI = ["Muharram", "Safar", "Rabi I", "Rabi II", "Jumada I", "Jumada II", "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu Al-Qadah", "Dhu Al-Hijjah"]
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
DATE_RE = r"(?:\d{4}[/\-.]\d{1,2}[/\-.]\d{1,2})"


# ---- Islamic civil (tabular) calendar ------------------------------------------
def _hjd(y, m, d):
    return d + math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948439.5 - 1


def hijri_to_gregorian(y, m, d):
    return date.fromordinal(int(round(_hjd(y, m, d) - 1721424.5)))


def gregorian_to_hijri(g):
    jd = g.toordinal() + 1721424.5
    y = int((30 * (jd - 1948439.5) + 10646) // 10631)
    m = min(12, max(1, math.ceil((jd - (29 + _hjd(y, 1, 1))) / 29.5) + 1))
    d = int(jd - _hjd(y, m, 1)) + 1
    return y, m, d


def _parse(raw, persian=False):
    raw = raw.translate(_DIGITS).strip()
    low = raw.lower()
    if low in ("today", "now", "امروز"):
        return date.today()
    if low.startswith("p") and re.match(r"^p\d", low):
        persian, raw = True, raw[1:]
    parts = [int(x) for x in re.split(r"[/\-.]", raw)]
    if len(parts) != 3:
        raise ValueError("format")
    if persian:
        return jdatetime.date(*parts).togregorian()
    return date(*parts)


def _fmt_all(g, skip=None):
    j = jdatetime.date.fromgregorian(date=g)
    hy, hm, hd = gregorian_to_hijri(g)
    lines = []
    if skip != "g":
        lines.append(f"**֍ Gregorian:** `{g:%Y/%m/%d}` ({DAYS_EN[g.weekday()]})")
    if skip != "p":
        lines.append(f"**֍ Persian:** `{j.year}/{j.month:02d}/{j.day:02d}` ({DAYS_FA[g.weekday()]} {j.day} {MONTHS_FA[j.month - 1]} {j.year})")
    if skip != "h":
        lines.append(f"**֍ Hijri:** `{hy}/{hm:02d}/{hd:02d}` ({hd} {MONTHS_HIJRI[hm - 1]} {hy})")
    return "\n".join(lines)


def _bad():
    return "❌ Invalid Date. Expected Format: `YYYY/MM/DD`."


@client.Command(command=rf"ConvertDate(?:\s+({DATE_RE}|today))?")
async def to_persian(event):
    raw = event.pattern_match.group(1)
    try:
        g = _parse(raw) if raw else date.today()
        await event.edit(_fmt_all(g))
    except (ValueError, TypeError, OverflowError):
        await event.edit(themed(_bad()))


@client.Command(command=rf"ConvertEnDate\s+({DATE_RE})")
async def to_gregorian(event):
    try:
        g = _parse(event.pattern_match.group(1), persian=True)
        await event.edit(_fmt_all(g, "p").replace("📅", "📅"))
    except (ValueError, TypeError, OverflowError):
        await event.edit(themed(_bad()))


@client.Command(command=rf"ConvertHijri\s+({DATE_RE})")
async def from_hijri(event):
    try:
        y, m, d = (int(x) for x in re.split(r"[/\-.]", event.pattern_match.group(1).translate(_DIGITS)))
        if not (1 <= m <= 12 and 1 <= d <= 30):
            raise ValueError
        g = hijri_to_gregorian(y, m, d)
        await event.edit(_fmt_all(g, "h"))
    except (ValueError, TypeError, OverflowError):
        await event.edit(themed(_bad()))


def _span(a, b):
    if a > b:
        a, b = b, a
    y = b.year - a.year
    m = b.month - a.month
    d = b.day - a.day
    if d < 0:
        m -= 1
        prev = (b.replace(day=1) - timedelta(days=1)).day
        d += prev
    if m < 0:
        y -= 1
        m += 12
    return y, m, d


@client.Command(command=rf"DateDiff\s+(\S+)\s+(\S+)")
async def datediff(event):
    try:
        a, b = _parse(event.pattern_match.group(1)), _parse(event.pattern_match.group(2))
    except (ValueError, TypeError, OverflowError):
        return await event.edit(themed(_bad()))
    days = abs((b - a).days)
    y, m, d = _span(a, b)
    await event.edit(f"**֍ {a:%Y/%m/%d}** ↔ **{b:%Y/%m/%d}**\n\n**֍ Days:** `{days}`  (**Weeks:** `{days // 7}`)\n**֍ Span:** `{y}` Years, `{m}` Months, `{d}` Days")


@client.Command(command=r"DateAdd\s+(\S+)\s+([+-]?\d+)")
async def dateadd(event):
    try:
        base = _parse(event.pattern_match.group(1))
        res = base + timedelta(days=int(event.pattern_match.group(2)))
    except (ValueError, TypeError, OverflowError):
        return await event.edit(themed(_bad()))
    await event.edit(f"**֍ `{base:%Y/%m/%d}` {event.pattern_match.group(2)} days:**\n\n" + _fmt_all(res))


@client.Command(command=r"Age\s+(\S+)")
async def age(event):
    try:
        born = _parse(event.pattern_match.group(1))
    except (ValueError, TypeError, OverflowError):
        return await event.edit(themed(_bad()))
    today = date.today()
    if born > today:
        return await event.edit("**֍ Birth Date Is In The Future.**")
    y, m, d = _span(born, today)
    nxt = born.replace(year=today.year) if not (born.month == 2 and born.day == 29) else date(today.year, 3, 1)
    if nxt < today:
        nxt = nxt.replace(year=today.year + 1) if not (born.month == 2 and born.day == 29) else date(today.year + 1, 3, 1)
    await event.edit(f"**֍ Age:** `{y}` Years, `{m}` Months, `{d}` Days\n**֍ Days Lived:** `{(today - born).days}`\n"
                     f"**Next Birthday:** In `{(nxt - today).days}` Days ({DAYS_EN[nxt.weekday()]})\n\n" + _fmt_all(born))
