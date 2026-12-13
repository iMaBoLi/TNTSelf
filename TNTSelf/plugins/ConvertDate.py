from datetime import datetime
import jdatetime
from TNTSelf import client

__NAME__ = "Convert Date"
__INFO__ = {"Help": "Convert dates between Gregorian and Persian Solar Hijri calendars.", "Commands": {"{CMD}ConvertDate <YYYY/MM/DD>": {"Help": "Convert Gregorian date to Persian date."}, "{CMD}ConvertEnDate <YYYY/MM/DD>": {"Help": "Convert Persian date to Gregorian date."}}}
client.HELP.update({__NAME__: __INFO__})


def _error(event):
    return "❌ Invalid date. Expected format: YYYY/MM/DD."

@client.Command(command=r"ConvertDate\s+(\d{4}/\d{1,2}/\d{1,2})")
async def to_persian(event):
    raw = event.pattern_match.group(1)
    try:
        date = datetime.strptime(raw, "%Y/%m/%d")
        result = jdatetime.date.fromgregorian(date=date.date()).strftime("%Y/%m/%d")
        await event.edit(("📅 **GREGORIAN:** ") + date.strftime("%Y/%m/%d") + ("\n🌙 **PERSIAN:** ") + result)
    except (ValueError, TypeError):
        await event.edit(_error(event))

@client.Command(command=r"ConvertEnDate\s+(\d{4}/\d{1,2}/\d{1,2})")
async def to_gregorian(event):
    raw = event.pattern_match.group(1)
    try:
        year, month, day = map(int, raw.split("/"))
        date = jdatetime.date(year, month, day)
        result = date.togregorian().strftime("%Y/%m/%d")
        await event.edit(("🌙 **PERSIAN:** ") + date.strftime("%Y/%m/%d") + ("\n📅 **GREGORIAN:** ") + result)
    except (ValueError, TypeError):
        await event.edit(_error(event))
