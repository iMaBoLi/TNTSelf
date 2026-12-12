from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import jdatetime
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Time"
__INFO__ = {"Help": "Show UTC, local time-zone and Persian calendar date.", "Help_fa": "نمایش زمان UTC، منطقه زمانی محلی و تاریخ شمسی.", "Commands": {"{CMD}Time": {"Help": "Show full time and date information.", "Help_fa": "نمایش اطلاعات کامل زمان و تاریخ."}}}
client.HELP.update({__NAME__: __INFO__})

@client.Command(command="Time")
async def show_time(event):
    db = event.client.DB
    settings = client.DB.get_key(f"SETTING_{event.sender_id}") or {}
    region = settings.get("DEFAULT_REGION") or db.get_key("DEFAULT_REGION") or "Asia/Tehran"
    try: local = datetime.now(timezone.utc).astimezone(ZoneInfo(region))
    except ZoneInfoNotFoundError:
        region = "Asia/Tehran"
        local = datetime.now(timezone.utc).astimezone(ZoneInfo(region))
    utc = datetime.now(timezone.utc)
    jalali = jdatetime.datetime.fromgregorian(datetime=local)
    fa = get_language("self", account_db=db, global_db=client.DB) == "fa"
    if fa:
        text = f"🕒 **زمان و تاریخ**\n\n🌍 UTC: {utc:%H:%M:%S} · {utc:%Y/%m/%d}\n📍 منطقه: {region}\n🕰 محلی: {local:%H:%M:%S} · {local:%Y/%m/%d}\n📅 روز: {local:%A}\n🌙 شمسی: {jalali:%Y/%m/%d}"
    else:
        text = f"🕒 **TIME & DATE**\n\n🌍 UTC: {utc:%H:%M:%S} · {utc:%Y/%m/%d}\n📍 Time zone: {region}\n🕰 Local: {local:%H:%M:%S} · {local:%Y/%m/%d}\n📅 Weekday: {local:%A}\n🌙 Persian date: {jalali:%Y/%m/%d}"
    await event.edit(text)
