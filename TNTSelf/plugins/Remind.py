import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Remind"
__INFO__ = {
    "Help": "To Set Reminders That Telegram Itself Sends To Your Realm Chat At The Right Time, Even If Self Is Offline!",
    "Commands": {
        "{CMD}Remind <Time> <Text>": {
            "Help": "To Schedule A Reminder In Your Realm Chat ( Or Reply To A Message To Remind About It )",
            "Input": {"<Time>": "10m, 2h, 1d, 1h30m, Or A Clock Time Like 18:30 ( Today Or Tomorrow )", "<Text>": "Reminder Text"},
            "Reply": ["Text"],
            "Note": "Time Zone Is Asia/Tehran For Clock Times. Minimum 1 Minute, Maximum 365 Days."
        },
        "{CMD}Reminders": {
            "Help": "To Show Your Waiting Reminders"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

ZONE = ZoneInfo("Asia/Tehran")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
SPAN = re.compile(r"^(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$", re.I)
CLOCK = re.compile(r"^(\d{1,2}):(\d{2})$")


def when_of(raw):
    raw = raw.translate(DIGITS).strip().lower()
    now = datetime.now(ZONE)
    match = CLOCK.match(raw)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        if hour > 23 or minute > 59:
            return None
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        return target if target > now + timedelta(seconds=60) else target + timedelta(days=1)
    match = SPAN.match(raw)
    if match and any(match.groups()):
        d, h, m, s = (int(x or 0) for x in match.groups())
        return now + timedelta(days=d, hours=h, minutes=m, seconds=s)
    if raw.isdigit():
        return now + timedelta(minutes=int(raw))
    return None


@client.Command(command=r"Remind (\S+)(?: ([\s\S]+))?")
async def remind(event):
    target = when_of(event.pattern_match.group(1))
    text = (event.pattern_match.group(2) or "").strip()
    if not text and event.reply_message:
        text = (event.reply_message.text or event.reply_message.caption or "").strip()
    if not target:
        return await event.edit(hbold("❌ Time Is Not Valid. Examples: 10m, 2h, 1h30m, 18:30"), parse_mode="html")
    now = datetime.now(ZONE)
    if target < now + timedelta(seconds=60):
        return await event.edit(hbold("❌ The Time Must Be At Least 1 Minute From Now."), parse_mode="html")
    if target > now + timedelta(days=365):
        return await event.edit(hbold("❌ The Time Must Be Within 365 Days."), parse_mode="html")
    if not text:
        return await event.edit(hbold("❌ Write The Reminder Text Or Reply To A Message."), parse_mode="html")
    try:
        await event.client.send_message(event.client.REALM, hbold(f"⏰ REMINDER\n\n{text}"[:4000]), schedule_date=target,
                                        parse_mode="html")
    except Exception as exc:
        return await event.edit(hbold("֍ Could Not Schedule The Reminder: " + str(exc)[:150]), parse_mode="html")
    left = target - now
    hours, rest = divmod(int(left.total_seconds()), 3600)
    await event.edit(hbold(f"⏰ Reminder Set For {target:%Y/%m/%d %H:%M} ( In {hours}h {rest // 60}m ). It Will Arrive In Your Realm Chat."),
                     parse_mode="html")


@client.Command(command=r"Reminders")
async def reminders(event):
    try:
        items = []
        for chat in dict.fromkeys((event.client.REALM, event.client.me.id)):  # old reminders are in "me"
            items += await event.client.get_scheduled_messages(chat)
    except Exception as exc:
        return await event.edit(hbold("֍ Could Not Read Reminders: " + str(exc)[:150]), parse_mode="html")
    items = [m for m in items if (m.text or "").startswith("⏰ REMINDER")]
    if not items:
        return await event.edit(hbold("📭 There Are No Waiting Reminders."), parse_mode="html")
    lines = ["⏰ WAITING REMINDERS", ""]
    for index, message in enumerate(sorted(items, key=lambda m: m.date), 1):
        when = message.date.astimezone(ZONE) if message.date.tzinfo else message.date.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZONE)
        body = message.text.split("\n\n", 1)[-1].replace("\n", " ")
        lines.append(f"{index}. {when:%Y/%m/%d %H:%M} · {body[:60]}")
    lines += ["", "To Cancel One, Delete It From Scheduled Messages In Realm Chat Or Saved Messages."]
    await event.edit(hbold("\n".join(lines)[:4000]), parse_mode="html")
