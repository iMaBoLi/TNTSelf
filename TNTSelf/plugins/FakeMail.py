import asyncio
import hashlib
import html as htmllib
import json as jsonlib
import os
import random
import re
import secrets
import string
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import quote

import aiohttp

from TNTSelf import client

__NAME__ = "FakeMail"
__INFO__ = {
    "Help": "To Create Disposable Email Inboxes On Several Services, Read Mails, Get Verification Codes And Links, Download Attachments And Keep A Local History!",
    "Commands": {
        "{CMD}FakeMail": {
            "Help": "To Create A New Disposable Inbox On VookMail ( Falls Back To Mail.tm If VookMail Refuses )"
        },
        "{CMD}FakeMail <Service> [Username] [Domain]": {
            "Help": "To Create An Inbox On A Chosen Service, With An Optional Custom Username And Domain",
            "Input": {
                "<Service>": "vook, tm, guerrilla Or 10min",
                "[Username]": "The Part Before @ ( Optional, Random If Empty )",
                "[Domain]": "A Domain Of The Service ( Optional, See FakeMailDomains )"
            },
            "Note": "You can also write the address as user@domain. VookMail gives about one free address per day to the same server IP."
        },
        "{CMD}FakeMailServices": {
            "Help": "To Show The Available Services And What Each One Supports"
        },
        "{CMD}FakeMailDomains [Service]": {
            "Help": "To Show The Domains You Can Choose For A Service ( vook Or tm )"
        },
        "{CMD}Mailboxes": {
            "Help": "To List Your Saved Inboxes With Their Numbers"
        },
        "{CMD}GetMail <ID/Number/Email>": {
            "Help": "To Refresh An Inbox, Show Its Messages With Codes And Save The New Ones"
        },
        "{CMD}ReadMail <ID/Number/Email> [N]": {
            "Help": "To Read Message Number N Of The Inbox ( Default 1, The Newest ) With Its Code, Link And Attachments",
            "Input": {
                "<ID/Number/Email>": "The Inbox Id, Its Number In Mailboxes Or Its Address",
                "[N]": "The Message Number From GetMail"
            }
        },
        "{CMD}WaitMail <ID/Number/Email> [Seconds]": {
            "Help": "To Wait Until A New Mail Arrives And Show Its Verification Code Right Away",
            "Input": {
                "[Seconds]": "How Long To Wait ( 10 To 300, Default 90 )"
            }
        },
        "{CMD}MailCode <ID/Number/Email>": {
            "Help": "To Show The Newest Verification Code And Action Link Found In The Inbox"
        },
        "{CMD}MailFile <ID/Number/Email> <N> <A>": {
            "Help": "To Download Attachment A Of Message N And Send It Here ( VookMail And Mail.tm )"
        },
        "{CMD}DelMsg <ID/Number/Email> <N>": {
            "Help": "To Delete Message N From The Service ( VookMail And Mail.tm )"
        },
        "{CMD}ExtendMail <ID/Number/Email>": {
            "Help": "To Extend The Lifetime Of A VookMail Inbox"
        },
        "{CMD}ShareMail <ID/Number/Email>": {
            "Help": "To Get A Temporary Link That Opens A VookMail Inbox In A Browser ( Valid 10 Minutes )"
        },
        "{CMD}MailInfo <ID/Number/Email>": {
            "Help": "To Show Details Of An Inbox: Service, Created Time, Expiry And Saved Message Count"
        },
        "{CMD}MailHistory <ID/Number/Email>": {
            "Help": "To Show Previously Received Messages That Were Saved Locally"
        },
        "{CMD}MailSearch <ID/Number/Email> <Text>": {
            "Help": "To Search The Saved Messages Of An Inbox"
        },
        "{CMD}DelMail <ID/Number/Email>": {
            "Help": "To Delete An Inbox ( On The Service When Possible ) And Its Local History"
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

BOXES_KEY, HISTORY_KEY = "FAKEMAIL_BOXES", "FAKEMAIL_HISTORY"
MAX_BOXES, MAX_HISTORY, MAX_SEEN = 30, 100, 300
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")


class MailError(Exception):
    pass


# ------------------------------------------------------------------ helpers
async def http(method, url, headers=None, json=None, params=None, raw=False, timeout=25):
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.request(method, url, headers=headers, json=json, params=params) as response:
                if raw:
                    return response.status, await response.read()
                text = await response.text()
                try:
                    data = jsonlib.loads(text) if text.strip() else {}
                except ValueError:
                    data = {"raw": text[:300]}
                return response.status, data
    except asyncio.TimeoutError:
        raise MailError("The service did not answer in time")
    except aiohttp.ClientError as exc:
        raise MailError("Could not reach the service: " + str(exc)[:80])


def parse_ts(value):
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0


def fmt_ts(ts):
    if not ts:
        return "-"
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def left_text(ts):
    seconds = int(ts - time.time())
    if seconds <= 0:
        return "expired"
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def html_to_text(value):
    if isinstance(value, list):
        value = "\n".join(str(v) for v in value)
    value = re.sub(r"(?is)<(script|style|head).*?</\1>", " ", value or "")
    value = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>", "\n", value)
    value = re.sub(r"(?i)<a\s[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", r"\2 ( \1 )", value, flags=re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    value = htmllib.unescape(value)
    value = re.sub(r"[ \t\xa0]+", " ", value)
    return re.sub(r"\n\s*\n+", "\n\n", value).strip()


CODE_WORDS = r"(?:code|otp|pin|passcode|password|verification|verify|confirm|token|security|کد|رمز)"


def find_code(text):
    text = text or ""
    for pattern in (rf"{CODE_WORDS}[^\d\n]{{0,40}}\b(\d{{4,8}})\b", rf"\b(\d{{4,8}})\b[^\d\n]{{0,25}}{CODE_WORDS}",
                    rf"{CODE_WORDS}[^A-Za-z0-9\n]{{0,25}}\b([A-Z0-9]{{6,10}})\b"):
        match = re.search(pattern, text, re.I)
        if match and not re.fullmatch(r"(?i)[a-z]+", match.group(1)):
            return match.group(1)
    return ""


def find_link(text):
    links = re.findall(r"https?://[^\s<>\"')\]]+", text or "")
    for link in links:
        if re.search(r"verif|confirm|activat|reset|token|magic|login|signin|auth|validate", link, re.I):
            return link
    return ""


def clean(value, limit=120):
    return re.sub(r"\s+", " ", str(value or "")).replace("`", "'").strip()[:limit]


def rand_name(length=10):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))


def message(mid, sender, subject, ts, preview="", code="", read=True):
    return {"id": str(mid), "from": clean(sender, 90), "subject": clean(subject, 140) or "(no subject)", "ts": parse_ts(ts),
            "preview": clean(preview, 200), "code": str(code or ""), "read": bool(read)}


# ------------------------------------------------------------------ services
class Vook:
    name = "VookMail"
    BASE = "https://www.vookmail.com/api/v1"
    HEAD = {"User-Agent": UA, "Origin": "https://www.vookmail.com", "Referer": "https://www.vookmail.com/",
            "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9"}
    features = "custom username, 37+ domains, codes and links, attachments, delete, extend, share link, about 24h life"

    @staticmethod
    def solve(challenge, difficulty):
        count = 0
        while count < 40_000_000:
            digest = hashlib.sha256(f"{challenge}:{count}".encode()).digest()
            if 256 - int.from_bytes(digest, "big").bit_length() >= difficulty:
                return count
            count += 1
        raise MailError("The proof of work took too long")

    @classmethod
    def fail(cls, status, data):
        error = (data or {}).get("error") or {}
        code, text = error.get("code", ""), error.get("message", "")
        if code == "need_recaptcha":
            raise MailError("VookMail asks for a captcha after the free address of the day from this server")
        if error.get("retry_after"):
            text += f" (retry after {error['retry_after']}s)"
        if error.get("suggest"):
            text += f" Try: {error['suggest']}"
        if status == 403 and code in ("forbidden", ""):
            text = text or "This inbox expired or is not yours"
        raise MailError(f"VookMail: {text or code or status}")

    @classmethod
    def headers(cls, box):
        return {**cls.HEAD, "X-Mailbox-Token": box["token"]}

    @classmethod
    def path(cls, box, suffix=""):
        return f"{cls.BASE}/mailboxes/{quote(box['email'], safe='')}{suffix}"

    @classmethod
    async def create(cls, username=None, domain=None):
        status, challenge = await http("GET", cls.BASE + "/challenge", headers=cls.HEAD)
        if status >= 400:
            cls.fail(status, challenge)
        body = {}
        if not challenge.get("skip"):
            nonce = await asyncio.to_thread(cls.solve, challenge["challenge"], int(challenge["difficulty"]))
            body = {"challenge": challenge["challenge"], "nonce": str(nonce)}
        if username:
            body["username"] = username
        if domain:
            body["domain"] = domain
        status, data = await http("POST", cls.BASE + "/mailboxes", headers=cls.HEAD, json=body)
        if status >= 400 or not data.get("address"):
            cls.fail(status, data)
        return {"email": data["address"], "token": data["token"], "expires": parse_ts(data.get("expires_at"))}

    @classmethod
    async def list(cls, box):
        status, data = await http("GET", cls.path(box, "/messages"), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)
        if data.get("expires_at"):
            box["expires"] = parse_ts(data["expires_at"])
        result = []
        for item in data.get("messages", []):
            sender = item.get("from") or {}
            name = sender.get("name") or ""
            who = f"{name} <{sender.get('email', '')}>" if name else sender.get("email", "")
            result.append(message(item["id"], who, item.get("subject"), item.get("received_at"),
                                  code=item.get("code"), read=item.get("is_read", True)))
        return result

    @classmethod
    async def read(cls, box, mid):
        status, data = await http("GET", cls.path(box, f"/messages/{mid}"), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)
        sender = data.get("from") or {}
        who = f"{sender.get('name')} <{sender.get('email', '')}>" if sender.get("name") else sender.get("email", "")
        body = data.get("text") or html_to_text(data.get("html"))
        attachments = [{"id": str(a["id"]), "name": a.get("filename", "file"), "size": a.get("size_bytes", 0),
                        "ok": bool(a.get("downloadable")), "risky": a.get("risk") == "caution"}
                       for a in data.get("attachments") or []]
        item = message(data.get("id", mid), who, data.get("subject"), data.get("received_at"), code=data.get("code"))
        item.update(body=body, link=data.get("action_url") or "", attachments=attachments,
                    trackers=data.get("trackers_blocked") or 0)
        return item

    @classmethod
    async def delete_message(cls, box, mid):
        status, data = await http("DELETE", cls.path(box, f"/messages/{mid}"), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)

    @classmethod
    async def delete_box(cls, box):
        status, data = await http("DELETE", cls.path(box), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)

    @classmethod
    async def extend(cls, box):
        status, data = await http("POST", cls.path(box, "/extend"), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)
        box["expires"] = parse_ts(data.get("expires_at"))
        return box["expires"]

    @classmethod
    async def share(cls, box):
        status, data = await http("GET", cls.path(box, "/share"), headers=cls.headers(box))
        if status >= 400:
            cls.fail(status, data)
        return data.get("url", ""), int(data.get("expires_in", 600))

    @classmethod
    async def attachment(cls, box, mid, aid):
        status, data = await http("GET", cls.path(box, f"/messages/{mid}/attachments/{aid}"), headers=cls.headers(box), raw=True, timeout=90)
        if status >= 400:
            raise MailError(f"VookMail: attachment error {status}")
        return data

    @classmethod
    async def domains(cls):
        status, data = await http("GET", cls.BASE + "/domains?lang=en", headers=cls.HEAD)
        if status >= 400:
            cls.fail(status, data)
        return data.get("groups") or [{"name": "Domains", "stars": 0, "domains": data.get("domains", [])}]


class MailTm:
    name = "Mail.tm"
    BASE = "https://api.mail.tm"
    features = "custom username, attachments, delete, long lived, no captcha"

    @classmethod
    def fail(cls, status, data):
        text = (data or {}).get("hydra:description") or (data or {}).get("message") or (data or {}).get("detail") or status
        raise MailError(f"Mail.tm: {clean(text, 140)}")

    @classmethod
    async def login(cls, box):
        status, data = await http("POST", cls.BASE + "/token", json={"address": box["email"], "password": box["password"]})
        if status >= 400 or not data.get("token"):
            cls.fail(status, data)
        box["token"] = data["token"]
        box["id"] = data.get("id", box.get("id"))

    @classmethod
    async def call(cls, box, method, path, raw=False):
        for attempt in range(2):
            status, data = await http(method, cls.BASE + path, headers={"Authorization": "Bearer " + box.get("token", "")}, raw=raw, timeout=90 if raw else 25)
            if status == 401 and attempt == 0:
                await cls.login(box)
                continue
            if status == 429 and attempt == 0:
                await asyncio.sleep(1.5)
                continue
            return status, data

    @classmethod
    async def domains(cls):
        status, data = await http("GET", cls.BASE + "/domains")
        if status >= 400:
            cls.fail(status, data)
        return [d["domain"] for d in data.get("hydra:member", []) if d.get("isActive", True)]

    @classmethod
    async def create(cls, username=None, domain=None):
        domains = await cls.domains()
        if not domains:
            raise MailError("Mail.tm has no active domain right now")
        if domain and domain.lower() not in domains:
            raise MailError("Mail.tm domains: " + ", ".join(domains))
        address = f"{(username or rand_name()).lower()}@{(domain or domains[0]).lower()}"
        password = secrets.token_urlsafe(14)
        status, data = await http("POST", cls.BASE + "/accounts", json={"address": address, "password": password})
        if status >= 400:
            cls.fail(status, data)
        box = {"email": address, "password": password, "id": data.get("id"), "expires": 0}
        await cls.login(box)
        return box

    @classmethod
    async def list(cls, box):
        status, data = await cls.call(box, "GET", "/messages")
        if status >= 400:
            cls.fail(status, data)
        result = []
        for item in data.get("hydra:member", []):
            sender = item.get("from") or {}
            name = sender.get("name") or ""
            who = f"{name} <{sender.get('address', '')}>" if name else sender.get("address", "")
            result.append(message(item["id"], who, item.get("subject"), item.get("createdAt"), item.get("intro"), read=item.get("seen", True)))
        return result

    @classmethod
    async def read(cls, box, mid):
        status, data = await cls.call(box, "GET", f"/messages/{mid}")
        if status >= 400:
            cls.fail(status, data)
        sender = data.get("from") or {}
        who = f"{sender.get('name')} <{sender.get('address', '')}>" if sender.get("name") else sender.get("address", "")
        body = data.get("text") or html_to_text(data.get("html"))
        attachments = [{"id": a.get("downloadUrl", ""), "name": a.get("filename", "file"), "size": a.get("size", 0),
                        "ok": True, "risky": False} for a in data.get("attachments") or []]
        item = message(data.get("id", mid), who, data.get("subject"), data.get("createdAt"))
        item.update(body=body, link="", attachments=attachments, trackers=0)
        return item

    @classmethod
    async def delete_message(cls, box, mid):
        status, data = await cls.call(box, "DELETE", f"/messages/{mid}")
        if status >= 400:
            cls.fail(status, data)

    @classmethod
    async def delete_box(cls, box):
        status, data = await cls.call(box, "DELETE", f"/accounts/{box.get('id')}")
        if status >= 400:
            cls.fail(status, data)

    @classmethod
    async def attachment(cls, box, mid, aid):
        status, data = await cls.call(box, "GET", aid, raw=True)
        if status >= 400:
            raise MailError(f"Mail.tm: attachment error {status}")
        return data


class Guerrilla:
    name = "Guerrilla Mail"
    BASE = "https://api.guerrillamail.com/ajax.php"
    features = "custom username, quick random inbox, delete, about 1h life"

    @classmethod
    async def call(cls, box, function, **params):
        params.update(f=function)
        if box.get("token"):
            params["sid_token"] = box["token"]
        status, data = await http("GET", cls.BASE, params=params)
        if status >= 400 or not isinstance(data, dict):
            raise MailError(f"Guerrilla Mail: error {status}")
        return data

    @classmethod
    async def create(cls, username=None, domain=None):
        if domain:
            raise MailError("Guerrilla Mail picks its own domain")
        data = await cls.call({}, "get_email_address", lang="en")
        if not data.get("email_addr") or not data.get("sid_token"):
            raise MailError("Guerrilla Mail did not return an inbox")
        box = {"email": data["email_addr"], "token": data["sid_token"], "expires": time.time() + 3600}
        if username:
            changed = await cls.call(box, "set_email_user", email_user=username, lang="en")
            if not changed.get("email_addr"):
                raise MailError("Guerrilla Mail refused this username")
            box["email"] = changed["email_addr"]
            box["token"] = changed.get("sid_token", box["token"])
        return box

    @classmethod
    async def list(cls, box):
        data = await cls.call(box, "get_email_list", offset=0)
        return [message(i["mail_id"], i.get("mail_from"), i.get("mail_subject"), i.get("mail_timestamp"), i.get("mail_excerpt"),
                        read=str(i.get("mail_read", "1")) == "1") for i in data.get("list") or []]

    @classmethod
    async def read(cls, box, mid):
        data = await cls.call(box, "fetch_email", email_id=mid)
        if not data.get("mail_id"):
            raise MailError("Guerrilla Mail: message not found")
        item = message(data["mail_id"], data.get("mail_from"), data.get("mail_subject"), data.get("mail_timestamp"))
        item.update(body=html_to_text(data.get("mail_body")), link="", attachments=[], trackers=0)
        return item

    @classmethod
    async def delete_message(cls, box, mid):
        await cls.call(box, "del_email", **{"email_ids[]": mid})

    @classmethod
    async def delete_box(cls, box):
        await cls.call(box, "forget_me", email_addr=box["email"].split("@")[0])


class TenMin:
    name = "10MinuteMail"
    features = "random inbox only, shows the latest message, about 10 min life"

    @classmethod
    async def create(cls, username=None, domain=None):
        if username or domain:
            raise MailError("10MinuteMail does not support a custom address")
        try:
            result = await asyncio.to_thread(client.functions.FakeEmail().Mail)
        except Exception as exc:
            raise MailError("10MinuteMail: " + clean(exc, 100))
        return {"email": result["mail"], "token": result["session"], "expires": time.time() + 600}

    @classmethod
    async def list(cls, box):
        try:
            item = await asyncio.to_thread(client.functions.FakeEmail(box["token"]).inbox)
        except Exception as exc:
            raise MailError("10MinuteMail: " + clean(exc, 100))
        if not item:
            return []
        mid = hashlib.md5(f"{item.get('datetime')}{item.get('topic')}".encode()).hexdigest()[:12]
        return [message(mid, item.get("from"), item.get("topic"), 0, item.get("message"))]

    @classmethod
    async def read(cls, box, mid):
        try:
            item = await asyncio.to_thread(client.functions.FakeEmail(box["token"]).inbox)
        except Exception as exc:
            raise MailError("10MinuteMail: " + clean(exc, 100))
        if not item:
            raise MailError("10MinuteMail: message not found")
        data = message(mid, item.get("from"), item.get("topic"), 0)
        data.update(body=item.get("message", ""), link="", attachments=[], trackers=0)
        return data


SERVICES = {"vook": Vook, "tm": MailTm, "guerrilla": Guerrilla, "10min": TenMin}
ALIASES = {"vook": "vook", "vookmail": "vook", "tm": "tm", "mailtm": "tm", "mail.tm": "tm",
           "guerrilla": "guerrilla", "gm": "guerrilla", "10min": "10min", "10minute": "10min"}
LEGACY = {"1sec": "1secmail is no longer reachable"}


# ------------------------------------------------------------------ storage
def tx(text):
    return text.replace("{STR}", client.STR)


async def reply(event, text):
    await event.edit(tx(text)[:4000])


def get_boxes(db):
    value = db.get_key(BOXES_KEY) or {}
    return value if isinstance(value, dict) else {}


def get_history(db):
    value = db.get_key(HISTORY_KEY) or {}
    return value if isinstance(value, dict) else {}


def ordered(boxes):
    return sorted(boxes.items(), key=lambda item: item[1].get("created", 0), reverse=True)


def find_box(boxes, query):
    query = str(query or "").strip()
    if query in boxes:
        return query, boxes[query]
    for key, box in boxes.items():
        if box.get("email", "").lower() == query.lower():
            return key, box
    if query.isdigit() and 1 <= int(query) <= len(boxes):
        return ordered(boxes)[int(query) - 1]
    return None, None


def service_of(box):
    service = SERVICES.get(box.get("provider"))
    if not service:
        raise MailError(LEGACY.get(box.get("provider"), "This inbox belongs to a service that was removed") + ". Delete it with DelMail")
    return service


def save_box(db, key, box):
    boxes = get_boxes(db)
    boxes[key] = box
    db.set_key(BOXES_KEY, boxes)


async def need_box(event, query):
    boxes = get_boxes(event.client.DB)
    key, box = find_box(boxes, query)
    if not box:
        await reply(event, "**{STR} Inbox Not Found! Use** `Mailboxes`")
        return None, None
    return key, box


async def pull(db, key, box):
    """Refresh the inbox, remember messages in history, return (messages newest first, set of new ids)."""
    service = service_of(box)
    messages = await service.list(box)
    messages.sort(key=lambda m: m["ts"], reverse=True)
    seen = set(box.get("seen", []))
    fresh = {m["id"] for m in messages if m["id"] not in seen}
    history = get_history(db)
    saved = history.setdefault(key, [])
    known = {str(item.get("id")) for item in saved}
    for item in messages:
        if not item["code"]:
            item["code"] = find_code(item["subject"] + " " + item["preview"])
        if item["id"] not in known:
            saved.append({"id": item["id"], "from": item["from"], "subject": item["subject"], "date": fmt_ts(item["ts"]),
                          "body": item["preview"], "code": item["code"], "received_at": int(time.time())})
    history[key] = saved[-MAX_HISTORY:]
    db.set_key(HISTORY_KEY, history)
    box["seen"] = ([m["id"] for m in messages] + list(seen))[:MAX_SEEN]
    box["last"] = [m["id"] for m in messages]
    save_box(db, key, box)
    return messages, fresh


async def resolve_message(db, key, box, number):
    index = int(number or 1)
    if not box.get("last") or index > len(box["last"]):
        await pull(db, key, box)
    last = box.get("last") or []
    if not last:
        raise MailError("The inbox is empty")
    if not 1 <= index <= len(last):
        raise MailError(f"Message number must be between 1 and {len(last)}")
    return last[index - 1]


def render_list(box, messages, fresh):
    lines = [f"**{{STR}} Inbox:** `{box['email']}` ( `{service_of(box).name}` )"]
    if box.get("expires"):
        lines.append(f"**{{STR}} Expires In:** ( `{left_text(box['expires'])}` )")
    lines.append("")
    for number, item in enumerate(messages[:15], 1):
        tag = "**NEW** " if item["id"] in fresh else ""
        code = f"  Code: `{item['code']}`" if item["code"] else ""
        lines.append(f"**{number}.** {tag}`{item['from'] or '-'}`\n      {item['subject']}{code}")
    if len(messages) > 15:
        lines.append(f"... and {len(messages) - 15} more")
    return "\n".join(lines)


def render_message(box, item):
    body = (item.get("body") or "").strip()
    code = item["code"] or find_code(item["subject"] + " " + body)
    link = item.get("link") or find_link(body)
    lines = [f"**{{STR}} From:** `{item['from'] or '-'}`", f"**{{STR}} Subject:** `{item['subject']}`", f"**{{STR}} Date:** `{fmt_ts(item['ts'])}`"]
    if code:
        lines.append(f"**{{STR}} Code:** `{code}`")
    if link:
        lines.append(f"**{{STR}} Link:** {link}")
    if item.get("attachments"):
        lines.append(f"**{{STR}} Attachments:** ( `{len(item['attachments'])}` )")
        for number, att in enumerate(item["attachments"], 1):
            size = f"{att['size'] / 1024:.0f} KB" if att["size"] else "-"
            note = "" if att["ok"] else " ( blocked by the service )"
            note = " ( risky file )" if att["ok"] and att["risky"] else note
            lines.append(f"      **{number}.** `{clean(att['name'], 60)}` {size}{note}")
    if item.get("trackers"):
        lines.append(f"**{{STR}} Trackers Blocked:** ( `{item['trackers']}` )")
    lines.append("")
    lines.append(body[:2200] + ("..." if len(body) > 2200 else "") if body else "(empty message)")
    return "\n".join(lines), code, link


async def failure(event, exc):
    text = clean(exc, 220) if isinstance(exc, MailError) else "Unexpected error: " + clean(exc, 160)
    if not isinstance(exc, MailError):
        client.LOGS.exception("FakeMail failed")
    await reply(event, f"**{{STR}} FakeMail Failed:** `{text}`")


# ------------------------------------------------------------------ create
def parse_create(argument):
    tokens = (argument or "").split()
    provider, username, domain = None, None, None
    if tokens and tokens[0].lower() in ALIASES:
        provider = ALIASES[tokens.pop(0).lower()]
    elif tokens and tokens[0].lower() in LEGACY:
        raise MailError(LEGACY[tokens[0].lower()])
    if tokens:
        first = tokens.pop(0)
        if "@" in first:
            username, domain = first.split("@", 1)
        else:
            username = first
    if tokens and not domain:
        domain = tokens.pop(0).lstrip("@")
    if username and not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", username):
        raise MailError("The username must be 3 to 30 letters, digits, dots, dashes or underscores")
    if domain and not re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}", domain):
        raise MailError("Invalid domain, see FakeMailDomains")
    return provider, username, domain


@client.Command(command=r"FakeMail(?:\s+(.+))?")
async def create_mail(event):
    await event.edit(client.STRINGS["wait"])
    try:
        provider, username, domain = parse_create(event.pattern_match.group(1))
        note = ""
        if provider:
            box = await SERVICES[provider].create(username, domain)
        else:
            try:
                provider, box = "vook", await Vook.create(username, domain)
            except MailError as exc:
                if domain:
                    raise
                note = f"\n\n**{{STR}} VookMail was skipped:** `{clean(exc, 120)}`\n**{{STR}} Created On Mail.tm Instead.**"
                provider, box = "tm", await MailTm.create(username)
    except Exception as exc:
        return await failure(event, exc)
    db = event.client.DB
    boxes = get_boxes(db)
    if len(boxes) >= MAX_BOXES:
        oldest = ordered(boxes)[-1][0]
        boxes.pop(oldest, None)
    key = uuid.uuid4().hex[:8]
    box.update(provider=provider, created=int(time.time()), seen=[], last=[])
    boxes[key] = box
    db.set_key(BOXES_KEY, boxes)
    number = [k for k, _ in ordered(boxes)].index(key) + 1
    life = f"\n**{{STR}} Expires In:** ( `{left_text(box['expires'])}` )" if box.get("expires") else ""
    await reply(event, f"**{{STR}} Disposable Inbox Created!**\n\n**{{STR}} Email:** `{box['email']}`\n**{{STR}} Service:** `{SERVICES[provider].name}`\n"
                       f"**{{STR}} ID:** `{key}`  **Number:** `{number}`{life}{note}\n\n**{{STR}} Next:** `WaitMail {key}` or `GetMail {key}`")


@client.Command(command="FakeMailServices")
async def services(event):
    lines = ["**{STR} FakeMail Services**", ""]
    for alias, service in SERVICES.items():
        lines.append(f"**{{STR}} {service.name}** ( `FakeMail {alias}` )\n      {service.features}")
    lines += ["", "**{STR} Custom:** `FakeMail vook myname lockomail.com`"]
    await reply(event, "\n".join(lines))


@client.Command(command=r"FakeMailDomains(?:\s+(\S+))?")
async def domains(event):
    await event.edit(client.STRINGS["wait"])
    service = ALIASES.get((event.pattern_match.group(1) or "vook").lower())
    try:
        if service == "vook":
            groups = await Vook.domains()
            lines = ["**{STR} VookMail Domains**"]
            for group in groups:
                lines.append(f"\n**{group['name']}** ( {'*' * int(group.get('stars') or 0)} )\n`" + "`, `".join(group["domains"]) + "`")
        elif service == "tm":
            lines = ["**{STR} Mail.tm Domains**", "", "`" + "`, `".join(await MailTm.domains()) + "`"]
        else:
            lines = ["**{STR} This Service Has No Domain Choice! Use** `FakeMailDomains vook` **Or** `tm`"]
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, "\n".join(lines))


# ------------------------------------------------------------------ inbox commands
@client.Command(command="Mailboxes")
async def list_mailboxes(event):
    boxes = get_boxes(event.client.DB)
    if not boxes:
        return await reply(event, "**{STR} You Have No Saved Inboxes Yet! Use** `FakeMail`")
    lines = ["**{STR} Saved Inboxes**", ""]
    for number, (key, box) in enumerate(ordered(boxes), 1):
        service = SERVICES.get(box.get("provider"))
        left = f" - {left_text(box['expires'])}" if box.get("expires") else ""
        lines.append(f"**{number}.** `{box.get('email', '')}`\n      {service.name if service else box.get('provider')} - ID `{key}`{left}")
    await reply(event, "\n".join(lines))


@client.Command(command=r"GetMail\s+(\S+)")
async def refresh_mail(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    try:
        messages, fresh = await pull(event.client.DB, key, box)
    except Exception as exc:
        return await failure(event, exc)
    if not messages:
        return await reply(event, f"**{{STR}} Inbox** `{box['email']}` **Is Empty!**")
    await reply(event, render_list(box, messages, fresh) + "\n\n**{STR} Read:** `ReadMail " + key + " 1`")


@client.Command(command=r"ReadMail\s+(\S+)(?:\s+(\d+))?")
async def read_mail(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    db = event.client.DB
    try:
        mid = await resolve_message(db, key, box, event.pattern_match.group(2))
        item = await service_of(box).read(box, mid)
    except Exception as exc:
        return await failure(event, exc)
    text, code, link = render_message(box, item)
    history = get_history(db)
    for saved in history.get(key, []):
        if str(saved.get("id")) == str(mid):
            saved.update(body=(item.get("body") or "")[:3000], code=code, link=link)
    db.set_key(HISTORY_KEY, history)
    await reply(event, text)


@client.Command(command=r"WaitMail\s+(\S+)(?:\s+(\d+))?")
async def wait_mail(event):
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    seconds = min(max(int(event.pattern_match.group(2) or 90), 10), 300)
    db = event.client.DB
    try:
        service_of(box)
        known = set(box.get("seen", []))
        if not known:
            await pull(db, key, box)
            known = set(box.get("seen", []))
        await reply(event, f"**{{STR}} Waiting Up To** ( `{seconds}` ) **Seconds For A New Mail On** `{box['email']}` **. . .**")
        deadline, delay = time.time() + seconds, 4
        while time.time() < deadline:
            await asyncio.sleep(delay)
            delay = min(delay + 1, 8)
            messages, fresh = await pull(db, key, box)
            fresh = [m for m in messages if m["id"] not in known]
            if fresh:
                item = await service_of(box).read(box, fresh[0]["id"])
                text, code, link = render_message(box, item)
                extra = f"\n\n**{{STR}} New Messages:** ( `{len(fresh)}` )" if len(fresh) > 1 else ""
                return await reply(event, "**{STR} New Mail Arrived!**\n\n" + text + extra)
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, f"**{{STR}} No New Mail Arrived In** ( `{seconds}` ) **Seconds!** Try `WaitMail {key}` again.")


@client.Command(command=r"MailCode\s+(\S+)")
async def mail_code(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    try:
        messages, _ = await pull(event.client.DB, key, box)
        for item in messages[:5]:
            full = await service_of(box).read(box, item["id"])
            text, code, link = render_message(box, full)
            if code or link:
                lines = [f"**{{STR}} From:** `{full['from']}`", f"**{{STR}} Subject:** `{full['subject']}`"]
                if code:
                    lines.append(f"**{{STR}} Code:** `{code}`")
                if link:
                    lines.append(f"**{{STR}} Link:** {link}")
                return await reply(event, "\n".join(lines))
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, "**{STR} No Verification Code Or Link Was Found In The Latest Messages!**")


@client.Command(command=r"MailFile\s+(\S+)\s+(\d+)\s+(\d+)")
async def mail_file(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    db, path = event.client.DB, None
    try:
        service = service_of(box)
        if not hasattr(service, "attachment"):
            raise MailError(f"{service.name} does not support attachments")
        mid = await resolve_message(db, key, box, event.pattern_match.group(2))
        item = await service.read(box, mid)
        number = int(event.pattern_match.group(3))
        if not 1 <= number <= len(item["attachments"]):
            raise MailError(f"This message has {len(item['attachments'])} attachment(s)")
        att = item["attachments"][number - 1]
        if not att["ok"]:
            raise MailError("The service blocked this attachment")
        data = await service.attachment(box, mid, att["id"])
        name = re.sub(r"[^\w.\- ]", "_", att["name"])[:80] or "file"
        path = os.path.join(event.client.PATH, f"{secrets.token_hex(3)}-{name}")
        with open(path, "wb") as handle:
            handle.write(data)
        await event.client.send_document(event.chat_id, path, caption=tx(f"**{{STR}} Attachment Of** `{item['subject'][:60]}`"))
        await event.delete()
    except Exception as exc:
        await failure(event, exc)
    finally:
        if path and os.path.exists(path):
            os.remove(path)


@client.Command(command=r"DelMsg\s+(\S+)\s+(\d+)")
async def delete_message(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    db = event.client.DB
    try:
        service = service_of(box)
        if not hasattr(service, "delete_message"):
            raise MailError(f"{service.name} cannot delete single messages")
        mid = await resolve_message(db, key, box, event.pattern_match.group(2))
        await service.delete_message(box, mid)
        box["last"] = [i for i in box.get("last", []) if i != mid]
        save_box(db, key, box)
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, "**{STR} The Message Was Deleted From The Service!** ( The Local History Copy Is Kept )")


@client.Command(command=r"ExtendMail\s+(\S+)")
async def extend_mail(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    try:
        service = service_of(box)
        if not hasattr(service, "extend"):
            raise MailError(f"{service.name} inboxes cannot be extended")
        expires = await service.extend(box)
        save_box(event.client.DB, key, box)
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, f"**{{STR}} The Inbox Was Extended!** It now expires in ( `{left_text(expires)}` )")


@client.Command(command=r"ShareMail\s+(\S+)")
async def share_mail(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    try:
        service = service_of(box)
        if not hasattr(service, "share"):
            raise MailError(f"{service.name} has no share link")
        url, seconds = await service.share(box)
    except Exception as exc:
        return await failure(event, exc)
    await reply(event, f"**{{STR}} Browser Link For** `{box['email']}`\n\n{url}\n\n**{{STR}} Valid For** ( `{seconds // 60}` ) **Minutes. Anyone With It Can Open The Inbox!**")


@client.Command(command=r"MailInfo\s+(\S+)")
async def mail_info(event):
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    service = SERVICES.get(box.get("provider"))
    saved = len(get_history(event.client.DB).get(key, []))
    expires = left_text(box["expires"]) if box.get("expires") else "unknown"
    await reply(event, f"**{{STR}} Inbox Info**\n\n**{{STR}} Email:** `{box['email']}`\n**{{STR}} Service:** `{service.name if service else box.get('provider')}`\n"
                       f"**{{STR}} ID:** `{key}`\n**{{STR}} Created:** `{fmt_ts(box.get('created'))}`\n**{{STR}} Expires In:** `{expires}`\n"
                       f"**{{STR}} Saved Messages:** ( `{saved}` )")


@client.Command(command=r"MailHistory\s+(\S+)")
async def mail_history(event):
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    history = get_history(event.client.DB).get(key, [])
    if not history:
        return await reply(event, "**{STR} No Saved Messages! Run** `GetMail` **First.**")
    lines = [f"**{{STR}} History:** `{box['email']}`", ""]
    for item in reversed(history[-15:]):
        code = f"  Code: `{item['code']}`" if item.get("code") else ""
        lines.append(f"`{clean(item.get('from'), 60)}`  ( {item.get('date', '-')} )\n      {clean(item.get('subject'), 90)}{code}")
    await reply(event, "\n".join(lines))


@client.Command(command=r"MailSearch\s+(\S+)\s+(.+)")
async def mail_search(event):
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    needle = event.pattern_match.group(2).strip().lower()
    history = get_history(event.client.DB).get(key, [])
    found = [m for m in reversed(history) if needle in (str(m.get("from")) + str(m.get("subject")) + str(m.get("body")) + str(m.get("code"))).lower()]
    if not found:
        return await reply(event, "**{STR} Nothing Was Found In The Saved Messages!**")
    lines = [f"**{{STR}} Found** ( `{len(found)}` ) **In** `{box['email']}`", ""]
    for item in found[:10]:
        code = f"  Code: `{item['code']}`" if item.get("code") else ""
        lines.append(f"`{clean(item.get('from'), 60)}`\n      {clean(item.get('subject'), 90)}{code}")
    await reply(event, "\n".join(lines))


@client.Command(command=r"DelMail\s+(\S+)")
async def delete_mailbox(event):
    await event.edit(client.STRINGS["wait"])
    key, box = await need_box(event, event.pattern_match.group(1))
    if not box:
        return
    remote = ""
    service = SERVICES.get(box.get("provider"))
    if service and hasattr(service, "delete_box"):
        try:
            await service.delete_box(box)
            remote = " ( Also Deleted On The Service )"
        except Exception:
            remote = " ( The Service Copy Could Not Be Deleted )"
    db = event.client.DB
    boxes = get_boxes(db)
    boxes.pop(key, None)
    db.set_key(BOXES_KEY, boxes)
    history = get_history(db)
    history.pop(key, None)
    db.set_key(HISTORY_KEY, history)
    await reply(event, f"**{{STR}} The Inbox And Its Local History Were Deleted:** `{box['email']}`{remote}")
