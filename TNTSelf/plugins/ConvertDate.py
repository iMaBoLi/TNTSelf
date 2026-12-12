from datetime import datetime
import jdatetime
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Convert Date"
__INFO__ = {"Help": "Convert dates between Gregorian and Persian Solar Hijri calendars.", "Help_fa": "تبدیل تاریخ میلادی و شمسی به یکدیگر.", "Commands": {"{CMD}ConvertDate <YYYY/MM/DD>": {"Help": "Convert Gregorian date to Persian date.", "Help_fa": "تبدیل تاریخ میلادی به شمسی."}, "{CMD}ConvertEnDate <YYYY/MM/DD>": {"Help": "Convert Persian date to Gregorian date.", "Help_fa": "تبدیل تاریخ شمسی به میلادی."}}}
client.HELP.update({__NAME__: __INFO__})

def _fa(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"

def _error(event):
    return "❌ تاریخ نامعتبر است. قالب صحیح: YYYY/MM/DD" if _fa(event) else "❌ Invalid date. Expected format: YYYY/MM/DD."

@client.Command(command=r"ConvertDate\s+(\d{4}/\d{1,2}/\d{1,2})")
async def to_persian(event):
    raw = event.pattern_match.group(1)
    try:
        date = datetime.strptime(raw, "%Y/%m/%d")
        result = jdatetime.date.fromgregorian(date=date.date()).strftime("%Y/%m/%d")
        await event.edit(("📅 **تاریخ میلادی:** " if _fa(event) else "📅 **GREGORIAN:** ") + date.strftime("%Y/%m/%d") + ("\n🌙 **تاریخ شمسی:** " if _fa(event) else "\n🌙 **PERSIAN:** ") + result)
    except (ValueError, TypeError):
        await event.edit(_error(event))

@client.Command(command=r"ConvertEnDate\s+(\d{4}/\d{1,2}/\d{1,2})")
async def to_gregorian(event):
    raw = event.pattern_match.group(1)
    try:
        year, month, day = map(int, raw.split("/"))
        date = jdatetime.date(year, month, day)
        result = date.togregorian().strftime("%Y/%m/%d")
        await event.edit(("🌙 **تاریخ شمسی:** " if _fa(event) else "🌙 **PERSIAN:** ") + date.strftime("%Y/%m/%d") + ("\n📅 **تاریخ میلادی:** " if _fa(event) else "\n📅 **GREGORIAN:** ") + result)
    except (ValueError, TypeError):
        await event.edit(_error(event))
