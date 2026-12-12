import asyncio
import html
import re
import time
import uuid
import requests
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "FakeMail"
__INFO__ = {
    "Help": "Create disposable inboxes, refresh them and keep a local history of received messages.",
    "Help_fa": "ساخت ایمیل موقت، بررسی صندوق ورودی و نگهداری تاریخچه پیام‌ها.",
    "Commands": {
        "{CMD}FakeMail [1sec|guerrilla|10min]": {"Help": "Create a disposable inbox.", "Help_fa": "ساخت صندوق ایمیل موقت."},
        "{CMD}Mailboxes": {"Help": "List your saved disposable inboxes.", "Help_fa": "نمایش ایمیل‌های ذخیره‌شده."},
        "{CMD}GetMail <ID/Email>": {"Help": "Refresh an inbox and save new messages.", "Help_fa": "بررسی صندوق و ذخیره پیام‌های جدید."},
        "{CMD}MailHistory <ID/Email>": {"Help": "Show previously received messages.", "Help_fa": "نمایش تاریخچه پیام‌های دریافتی."},
        "{CMD}DelMail <ID/Email>": {"Help": "Remove a saved inbox from this account.", "Help_fa": "حذف ایمیل از فهرست محلی."},
    },
}
client.HELP.update({__NAME__: __INFO__})
API_1SEC = "https://www.1secmail.com/api/v1/"
API_GUERRILLA = "https://api.guerrillamail.com/ajax.php"
TIMEOUT = (8, 20)
MAX_BOXES = 20
MAX_HISTORY = 100


def _lang(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB)


def _msg(event, fa, en):
    return fa if _lang(event) == "fa" else en


def _boxes(db):
    value = db.get_key("FAKEMAIL_BOXES") or {}
    return value if isinstance(value, dict) else {}


def _save_boxes(db, boxes):
    db.set_key("FAKEMAIL_BOXES", boxes)


def _find_box(boxes, query):
    query = str(query or "").strip()
    for key, box in boxes.items():
        if key == query or box.get("email", "").lower() == query.lower():
            return key, box
    return None, None


def _create_1sec():
    response = requests.get(API_1SEC, params={"action": "genRandomMailbox", "count": 1}, timeout=TIMEOUT)
    response.raise_for_status()
    values = response.json()
    if not values or "@" not in values[0]:
        raise RuntimeError("1secmail did not return an address")
    return {"email": values[0], "provider": "1sec", "created": int(time.time())}


def _create_guerrilla():
    response = requests.get(API_GUERRILLA, params={"f": "get_email_address"}, timeout=TIMEOUT)
    response.raise_for_status()
    data = response.json()
    if not data.get("email_addr") or not data.get("sid_token"):
        raise RuntimeError("Guerrilla Mail did not return a mailbox session")
    return {"email": data["email_addr"], "provider": "guerrilla", "token": data["sid_token"], "created": int(time.time())}


def _create_10min():
    result = client.functions.FakeEmail().Mail()
    return {"email": result["mail"], "provider": "10min", "token": result["session"], "created": int(time.time())}


def _fetch_1sec(box):
    login, domain = box["email"].split("@", 1)
    response = requests.get(API_1SEC, params={"action": "getMessages", "login": login, "domain": domain}, timeout=TIMEOUT)
    response.raise_for_status()
    result = []
    for item in response.json()[:20]:
        message = requests.get(API_1SEC, params={"action": "readMessage", "login": login, "domain": domain, "id": item["id"]}, timeout=TIMEOUT)
        message.raise_for_status()
        data = message.json()
        body = data.get("textBody") or html.unescape(re.sub(r"<[^>]+>", " ", data.get("htmlBody", "")))
        result.append({"id": str(item["id"]), "from": data.get("from", ""), "subject": data.get("subject", ""), "date": data.get("date", ""), "body": body})
    return result


def _fetch_guerrilla(box):
    response = requests.get(API_GUERRILLA, params={"f": "get_email_list", "sid_token": box["token"], "offset": 0}, timeout=TIMEOUT)
    response.raise_for_status()
    result = []
    for item in (response.json().get("list") or [])[:20]:
        message = requests.get(API_GUERRILLA, params={"f": "fetch_email", "sid_token": box["token"], "email_id": item.get("mail_id")}, timeout=TIMEOUT)
        message.raise_for_status()
        data = message.json().get("mail", {})
        result.append({"id": str(item.get("mail_id")), "from": data.get("mail_from", item.get("mail_from", "")), "subject": data.get("mail_subject", item.get("mail_subject", "")), "date": data.get("mail_timestamp", item.get("mail_timestamp", "")), "body": data.get("mail_body", "")})
    return result


def _fetch_10min(box):
    inbox = client.functions.FakeEmail(box["token"]).inbox()
    if not inbox:
        return []
    return [{"id": str(inbox.get("datetime") or inbox.get("topic") or uuid.uuid4().hex), "from": inbox.get("from", ""), "subject": inbox.get("topic", ""), "date": inbox.get("datetime", ""), "body": inbox.get("message", "")}]


def _fetch(box):
    provider = box.get("provider")
    if provider == "1sec":
        return _fetch_1sec(box)
    if provider == "guerrilla":
        return _fetch_guerrilla(box)
    if provider == "10min":
        return _fetch_10min(box)
    raise RuntimeError("Unknown disposable email provider")


def _history(db):
    value = db.get_key("FAKEMAIL_HISTORY") or {}
    return value if isinstance(value, dict) else {}


@client.Command(command=r"FakeMail(?:\s+(1sec|guerrilla|10min))?")
async def create_mail(event):
    await event.edit(client.STRINGS["wait"])
    provider = (event.pattern_match.group(1) or "1sec").lower()
    creators = {"1sec": _create_1sec, "guerrilla": _create_guerrilla, "10min": _create_10min}
    try:
        box = await asyncio.to_thread(creators[provider])
        boxes = _boxes(event.client.DB)
        if len(boxes) >= MAX_BOXES:
            oldest = sorted(boxes, key=lambda key: boxes[key].get("created", 0))[0]
            boxes.pop(oldest, None)
        key = uuid.uuid4().hex[:10]
        boxes[key] = box
        _save_boxes(event.client.DB, boxes)
        heading = "📬 صندوق ایمیل موقت ساخته شد" if _lang(event) == "fa" else "📬 Disposable inbox created"
        action = "برای دریافت پیام‌ها دستور GetMail " + key + " را اجرا کن." if _lang(event) == "fa" else "Refresh it with GetMail " + key + "."
        await event.edit(heading + "\n\n✉️ " + box["email"] + "\n🆔 " + key + "\n🌐 " + provider + "\n\n" + action)
    except Exception as exc:
        await event.edit(_msg(event, "❌ ساخت ایمیل ناموفق بود: " + str(exc)[:180], "❌ Could not create inbox: " + str(exc)[:180]))


@client.Command(command="Mailboxes")
async def list_mailboxes(event):
    boxes = _boxes(event.client.DB)
    if not boxes:
        return await event.edit(_msg(event, "📭 هنوز ایمیلی نساخته‌ای.", "📭 You have no saved inboxes yet."))
    lines = ["📬 ایمیل‌های ذخیره‌شده" if _lang(event) == "fa" else "📬 SAVED INBOXES", ""]
    for key, box in sorted(boxes.items(), key=lambda item: item[1].get("created", 0), reverse=True):
        lines.append("• " + box.get("email", "") + " · " + key + " · " + box.get("provider", ""))
    await event.edit("\n".join(lines))


@client.Command(command=r"GetMail\s+(.+)")
async def refresh_mail(event):
    await event.edit(client.STRINGS["wait"])
    boxes = _boxes(event.client.DB)
    key, box = _find_box(boxes, event.pattern_match.group(1))
    if not box:
        return await event.edit(_msg(event, "❌ ایمیل پیدا نشد. از Mailboxes استفاده کن.", "❌ Inbox not found. Use Mailboxes."))
    try:
        incoming = await asyncio.to_thread(_fetch, box)
        history = _history(event.client.DB)
        saved = history.setdefault(key, [])
        known = {str(item.get("id")) for item in saved}
        fresh = [item for item in incoming if str(item.get("id")) not in known]
        for item in fresh:
            item["received_at"] = int(time.time())
            saved.append(item)
        history[key] = saved[-MAX_HISTORY:]
        event.client.DB.set_key("FAKEMAIL_HISTORY", history)
        if not incoming:
            return await event.edit(_msg(event, "📭 صندوق " + box["email"] + " خالی است.", "📭 Inbox " + box["email"] + " is empty."))
        lines = ["📨 پیام‌های جدید" if _lang(event) == "fa" else "📨 INBOX UPDATE", "✉️ " + box["email"], ""]
        for item in fresh[:10]:
            body = re.sub(r"\s+", " ", (item.get("body") or "").strip())[:700] or "—"
            lines.extend(["موضوع: " + (item.get("subject") or "(بدون موضوع)"), "فرستنده: " + (item.get("from") or "—") + " · " + (item.get("date") or "—"), body, "────────────"])
        if not fresh:
            lines.append(_msg(event, "پیام جدیدی نیست؛ تاریخچه را با MailHistory ببین.", "No new messages; use MailHistory to view saved messages."))
        await event.edit("\n".join(lines)[:3900])
    except Exception as exc:
        await event.edit(_msg(event, "❌ دریافت ایمیل ناموفق بود: " + str(exc)[:180], "❌ Inbox refresh failed: " + str(exc)[:180]))


@client.Command(command=r"MailHistory\s+(.+)")
async def mail_history(event):
    boxes = _boxes(event.client.DB)
    key, box = _find_box(boxes, event.pattern_match.group(1))
    if not box:
        return await event.edit(_msg(event, "❌ ایمیل پیدا نشد.", "❌ Inbox not found."))
    history = _history(event.client.DB).get(key, [])
    if not history:
        return await event.edit(_msg(event, "📭 هنوز پیامی ذخیره نشده؛ ابتدا GetMail را اجرا کن.", "📭 No saved messages. Run GetMail first."))
    lines = ["🗂 تاریخچه " + box["email"] if _lang(event) == "fa" else "🗂 HISTORY · " + box["email"], ""]
    for item in reversed(history[-20:]):
        body = re.sub(r"\s+", " ", item.get("body") or "")[:250] or "—"
        lines.extend(["موضوع: " + (item.get("subject") or "(بدون موضوع)"), "فرستنده: " + (item.get("from") or "—"), body, "────────"])
    await event.edit("\n".join(lines)[:3900])


@client.Command(command=r"DelMail\s+(.+)")
async def delete_mailbox(event):
    boxes = _boxes(event.client.DB)
    key, box = _find_box(boxes, event.pattern_match.group(1))
    if not box:
        return await event.edit(_msg(event, "❌ ایمیل پیدا نشد.", "❌ Inbox not found."))
    boxes.pop(key, None)
    _save_boxes(event.client.DB, boxes)
    history = _history(event.client.DB)
    history.pop(key, None)
    event.client.DB.set_key("FAKEMAIL_HISTORY", history)
    await event.edit(_msg(event, "🗑 ایمیل و تاریخچه محلی حذف شد: " + box["email"], "🗑 Inbox and local history deleted: " + box["email"]))
