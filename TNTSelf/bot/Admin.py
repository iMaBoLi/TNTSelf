"""TNT Self administration console (bot, admins only).

Everything is driven by one callback router (``AD:<section>:<args>``) so the
whole console fits Telegram's 64-byte callback-data limit.

Sections: statistics, users, selfs (runtime control + per-self settings and
database browser), broadcast, bulk tools, bot settings (maintenance,
registration, trial, texts, channels, admins), database (export / backup /
restore / key browser), system (resources, logs, plugins, scheduler, reload,
restart, cleanup), command statistics and an audit log.
"""
from __future__ import annotations

import asyncio
import contextlib
import io
import json
import os
import platform
import shutil
import sys
import time
from collections import deque
from pathlib import Path

from pyrogram import errors

from TNTSelf import client, config, conversation
from TNTSelf.Clients import shutdown
from TNTSelf.compat import Button
from .Menus import convert_expire
from .common import (
    ADMIN_PERMS, BASE_ADMINS, BASE_CHANNELS, ROUTE_PERMS, all_users, apply_persistent_config, audit,
    banned_users, bot_settings, get_perms, has_perm, is_admin, parse_positive_minutes, redact_sensitive,
    save_bot_settings, set_banned, set_perms, user_data,
)
from .Uninstall import uninstall_self

PAGE = 8
KEY_PAGE = 10
PENDING: dict[int, dict] = {}          # admin id -> pending broadcast / bulk action
PROTECTED_KEYS = {"BOTSESSION", "REALM_CHAT", "BACKUP_CH"}

AUDIENCES = {
    "all": "All users",
    "ver": "Verified users",
    "act": "Active subscriptions",
    "run": "Running selfs",
    "exp": "Expired subscriptions",
    "unv": "Unverified users",
    "ban": "Banned users",
}


# ---------------------------------------------------------------- helpers ---
def _fmt_ts(value) -> str:
    try:
        value = int(value)
    except (TypeError, ValueError):
        return "-"
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(value)) if value > 0 else "-"


def _fmt_dur(seconds) -> str:
    seconds = max(0, int(seconds))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes = seconds // 60
    return f"{days}d {hours}h {minutes}m" if days else f"{hours}h {minutes}m"


def _fmt_size(num) -> str:
    num = float(num or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024 or unit == "TB":
            return f"{int(num)} B" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return "-"


def _code(value, limit=3000) -> str:
    text = str(value).replace("```", "'''")
    if len(text) > limit:
        text = text[:limit] + "\n… (Truncated)"
    return f"```\n{text}\n```"


def _clip(text: str, limit=4000) -> str:
    return text if len(text) <= limit else text[: limit - 20] + "\n… (truncated)"


def _btn(label, route):
    return Button.inline(label, data=f"AD:{route}")


def _home_btn():
    return [_btn("🏠 Main menu", "home")]


def _paginate(items, page, size):
    pages = max(1, (len(items) + size - 1) // size)
    page = min(max(0, page), pages - 1)
    return items[page * size:(page + 1) * size], page, pages


def _pager(route_prefix, page, pages):
    if pages <= 1:
        return []
    row = []
    if page > 0:
        row.append(_btn("⬅️ Prev", f"{route_prefix}:{page - 1}"))
    row.append(Button.inline(f"{page + 1}/{pages}", data="BotEmpty:page"))
    if page < pages - 1:
        row.append(_btn("Next ➡️", f"{route_prefix}:{page + 1}"))
    return [row]


def _is_running(uid) -> bool:
    telegram_client = client.clients.get(int(uid))
    return bool(telegram_client and telegram_client.is_connected)


def _audience(name: str) -> list[int]:
    result = []
    banned = banned_users()
    for uid, data in all_users():
        verified = bool(data.get("PhoneVerified") and data.get("Phone"))
        expires = int(data.get("Expires", 0) or 0)
        ok = {
            "all": True,
            "ver": verified,
            "act": expires > 0,
            "run": _is_running(uid),
            "exp": verified and expires <= 0,
            "unv": not verified,
            "ban": str(uid) in banned,
        }.get(name, False)
        if ok:
            result.append(uid)
    return sorted(result)


def _status_icon(uid, data) -> str:
    if str(uid) in banned_users():
        return "🚫"
    if _is_running(uid):
        return "🟢"
    if int(data.get("Expires", 0) or 0) > 0:
        return "🟡"
    return "⚪️" if data.get("PhoneVerified") else "❔"


@contextlib.contextmanager
def _open_db(uid):
    """Yield the database for uid (0 = bot DB, running self DB, or a temporary handle)."""
    uid = int(uid)
    if uid == 0:
        yield client.DB
        return
    telegram_client = client.clients.get(uid)
    if telegram_client is not None and hasattr(telegram_client, "DB"):
        yield telegram_client.DB
        return
    from TNTSelf.functions import DATABASE
    db = DATABASE(uid)
    try:
        yield db
    finally:
        db.close()


async def _show(event, text, buttons=None):
    try:
        await event.edit(_clip(text), buttons=buttons)
    except errors.MessageNotModified:
        pass


async def _ask(event, prompt, timeout=180):
    """Ask the admin for one reply. Returns the reply message or None (cancel/timeout)."""
    try:
        await event.answer()
    except Exception:
        pass
    try:
        response = await conversation.ask(
            client.bot, event.chat_id, prompt + "\n\nSend /cancel to abort.", timeout=timeout
        )
    except asyncio.TimeoutError:
        await event.respond("**֍ ⌛ Timed Out. Nothing Was Changed.**")
        return None
    except conversation.AlreadyWaiting:
        await event.respond("**֍ ⚠️ Another Prompt Is Already Waiting For Your Answer. Send /cancel First.**")
        return None
    if (response.raw_text or "").strip().lower() == "/cancel":
        await event.respond("**֍ ↩️ Cancelled.**")
        return None
    return response


async def _ask_text(event, prompt, timeout=180):
    response = await _ask(event, prompt, timeout)
    return None if response is None else (response.raw_text or "").strip()


async def _ask_int(event, prompt, minimum=None):
    raw = await _ask_text(event, prompt)
    if raw is None:
        return None
    try:
        value = int(raw)
    except ValueError:
        await event.respond("**֍ ❌ A Number Is Required.**")
        return None
    if minimum is not None and value < minimum:
        await event.respond(f"**֍ ❌ The Value Must Be At Least {minimum}.**")
        return None
    return value


async def _ask_minutes(event, prompt):
    raw = await _ask_text(event, prompt + "\nMultiplication works, e.g. `1440*30` = 30 days.")
    if raw is None:
        return None
    try:
        return parse_positive_minutes(raw)
    except ValueError as exc:
        await event.respond(f"❌ {exc}")
        return None


async def _send_bytes(event, name, payload, caption=None):
    data = payload if isinstance(payload, bytes) else str(payload).encode("utf-8")
    stream = io.BytesIO(data)
    stream.name = name
    await event.respond(caption or name, file=stream, force_document=True)


def _json_bytes(data) -> bytes:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def _need_private(event) -> bool:
    return bool(event.is_private)


# ------------------------------------------------------------------ home ---
def _home_view():
    settings = bot_settings()
    users = all_users()
    running = sum(1 for uid, _ in users if _is_running(uid))
    flags = []
    if settings["maintenance"]:
        flags.append("🛠 maintenance ON")
    if not settings["registration"]:
        flags.append("🔒 registration CLOSED")
    text = (
        "🛡 **TNT SELF ・ ADMIN CONSOLE**\n\n"
        f"👥 Users: `{len(users)}`   🟢 Running: `{running}`\n"
        f"🚫 Banned: `{len(banned_users())}`   ⏱ Uptime: `{_fmt_dur(time.time() - client.START_TIME)}`\n"
        f"🔖 Version: `{client.__version__}`"
    )
    if flags:
        text += "\n\n⚠️ " + " · ".join(flags)
    def _ad2(label, route):
        return Button.inline(label, data=f"AD2:{route}")

    buttons = [
        [_btn("📊 Statistics", "stats"), _ad2("🩺 Health check", "hc")],
        [_btn("👥 Users", "ul:all:0"), _btn("🤖 Running selfs", "ul:run:0")],
        [_ad2("⏳ Expiring soon", "ex:72"), _btn("🔍 Find user", "find")],
        [_ad2("🆕 Latest updates", "up"), _ad2("🔌 Plugins", "pl")],
        [_ad2("✅ Added plugins", "pa:0"), _ad2("➕ Not added plugins", "pn:0")],
        [_btn("📢 Broadcast", "bc"), _btn("🧰 Bulk tools", "bulk")],
        [_btn("⚙️ Bot settings", "set"), _btn("👮 Admins & access", "adm")],
        [_btn("📡 Required channels", "ch"), _btn("🚫 Banned list", "ul:ban:0")],
        [_btn("🗂 Database", "db"), _btn("🖥 System", "sys")],
        [_btn("⭐ Command stats", "cmd:0"), _btn("🧾 Audit log", "aud:0")],
        [Button.inline("↩️ Back", data="BackBotMenu")],
    ]
    return text, buttons


async def r_home(event):
    text, buttons = _home_view()
    await _show(event, text, buttons)


# ----------------------------------------------------------------- stats ---
def _db_counts():
    db = client.DB
    with db._lock:
        cursor = db._execute("SELECT COUNT(*), COUNT(DISTINCT userid) FROM TNTDB")
        rows, owners = cursor.fetchone()
        cursor.close()
    return int(rows), int(owners)


async def r_stats(event):
    users = all_users()
    now_active = [d for _, d in users if int(d.get("Expires", 0) or 0) > 0]
    verified = [d for _, d in users if d.get("PhoneVerified")]
    total_minutes = sum(int(d.get("Expires", 0) or 0) for d in now_active)
    expired = len([1 for _, d in users if d.get("PhoneVerified") and int(d.get("Expires", 0) or 0) <= 0])
    rows, owners = _db_counts()
    lines = [
        "📊 **Statistics**",
        "",
        f"👥 Total Users: `{len(users)}`",
        f"✅ Verified: `{len(verified)}`   ❔ Unverified: `{len(users) - len(verified)}`",
        f"🟡 Active Subscriptions: `{len(now_active)}`",
        f"🟢 Running Selfs: `{sum(1 for uid, _ in users if _is_running(uid))}` (connected sessions: `{len(client.clients)}`)",
        f"⚪️ Expired: `{expired}`",
        f"🚫 Banned: `{len(banned_users())}`",
        f"🕒 Total Remaining Time: `{convert_expire(total_minutes)}`",
        f"👮 Admins: `{len(client.ADMINS)}`   📡 Channels: `{len(config.CHANNELS)}`",
        "",
        "**Runtime**",
        f"⏱ Uptime: `{_fmt_dur(time.time() - client.START_TIME)}`",
        f"🐍 Python `{platform.python_version()}` · TNTSelf `{client.__version__}`",
        f"🗄 DB: `{'PostgreSQL' if client.DB.is_postgres else 'SQLite'}` · schema `{client.DB.schema_version()}` · rows `{rows}` · owners `{owners}`",
        f"🔌 Plugins: `{len(client.PLUGINS)}` user / `{len(client.bot.PLUGINS)}` Bot",
        f"⌨️ Registered Commands: `{len(client.COMMANDS)}`",
    ]
    try:
        import psutil
        process = psutil.Process()
        memory = psutil.virtual_memory()
        lines += [
            f"💾 RAM (Bot): `{_fmt_size(process.memory_info().rss)}` · system `{memory.percent}%`",
            f"🧠 CPU: `{psutil.cpu_percent(interval=None)}%` · threads `{process.num_threads()}`",
        ]
    except Exception:
        pass
    await _show(event, "\n".join(lines), [[_btn("🔄 Refresh", "stats")], _home_btn()])


# ----------------------------------------------------------------- users ---
async def r_ul(event, flt="all", page="0"):
    if flt not in AUDIENCES:
        flt = "all"
    ids = _audience(flt)
    chunk, page, pages = _paginate(ids, int(page), PAGE)
    data_map = dict(all_users())
    buttons = []
    for uid in chunk:
        data = data_map.get(uid, {})
        label = f"{_status_icon(uid, data)} {uid} · {convert_expire(data.get('Expires', 0))}"
        buttons.append([_btn(label, f"ud:{uid}")])
    buttons += _pager(f"ul:{flt}", page, pages)
    buttons.append([
        _btn(("• " if flt == key else "") + label, f"ul:{key}:0")
        for key, label in (("all", "All"), ("act", "Active"), ("run", "Running"), ("exp", "Expired"))
    ])
    buttons.append([
        _btn(("• " if flt == "ver" else "") + "Verified", "ul:ver:0"),
        _btn(("• " if flt == "unv" else "") + "Unverified", "ul:unv:0"),
        _btn(("• " if flt == "ban" else "") + "Banned", "ul:ban:0"),
    ])
    buttons.append([_btn("🔍 Find user", "find"), _btn("📤 Export list", f"ulx:{flt}")])
    buttons.append(_home_btn())
    text = f"👥 **{AUDIENCES[flt]}** — `{len(ids)}` User(s)\n🟢 Running · 🟡 Subscribed · ⚪️ Expired · ❔ Unverified · 🚫 Banned"
    await _show(event, text, buttons)


async def r_ulx(event, flt="all"):
    data_map = dict(all_users())
    rows = []
    for uid in _audience(flt):
        data = data_map.get(uid, {})
        rows.append({
            "id": uid, "phone": data.get("Phone", ""), "verified": bool(data.get("PhoneVerified")),
            "expires_minutes": int(data.get("Expires", 0) or 0), "running": _is_running(uid),
            "banned": str(uid) in banned_users(),
        })
    await _send_bytes(event, f"users-{flt}.json", _json_bytes(rows), f"📤 {AUDIENCES.get(flt, flt)}: {len(rows)} user(s)")
    await event.answer()


async def r_find(event):
    raw = await _ask_text(event, "🔍 Send a numeric user ID, or part of a phone number:")
    if not raw:
        return
    if raw.isdecimal() and len(raw) >= 5:
        user_data(int(raw))
        return await _user_card(event, int(raw), new_message=True)
    needle = "".join(ch for ch in raw if ch.isdigit())
    matches = [uid for uid, d in all_users()
               if needle and needle in "".join(ch for ch in str(d.get("Phone", "")) if ch.isdigit())]
    if not matches:
        return await event.respond("**֍ ❌ No Matching User.**", buttons=[_home_btn()])
    buttons = [[_btn(f"👤 {uid}", f"ud:{uid}")] for uid in matches[:15]]
    buttons.append(_home_btn())
    await event.respond(f"🔍 `{len(matches)}` Match(Es):", buttons=buttons)


async def _user_card(event, uid, new_message=False):
    uid = int(uid)
    data = user_data(uid)
    try:
        entity = await client.bot.get_users(uid)
        name = client.functions.mention(entity)
        username = f"@{entity.username}" if getattr(entity, "username", None) else "-"
    except Exception:
        name, username = f"`{uid}`", "-"
    banned = banned_users().get(str(uid))
    running = _is_running(uid)
    has_session = f"User-{uid}" in (client.DB.get_key("SESSIONS") or {})
    text = (
        f"👤 **User** {name}\n"
        f"🆔 `{uid}` · {username}\n"
        f"📱 Phone: `{data.get('Phone') or '-'}` ({'verified' if data.get('PhoneVerified') else 'unverified'})\n"
        f"🗓 Verified At: `{_fmt_ts(data.get('PhoneVerifiedAt'))}`\n"
        f"🕒 Remaining: `{convert_expire(data.get('Expires', 0))}`\n"
        f"⚙️ Self: {'🟢 Running' if running else '⚪️ Stopped'} · Session Stored: `{'yes' if has_session else 'no'}`\n"
        f"👮 Admin: `{'yes' if is_admin(uid) else 'no'}`"
    )
    if banned:
        text += f"\n🚫 **Banned** — {banned.get('reason') or 'No Reason'} (`{_fmt_ts(banned.get('at'))}`)"
    buttons = [
        [_btn("➕ Add time", f"ua:{uid}:add"), _btn("➖ Remove time", f"ua:{uid}:del")],
        [_btn("✏️ Set time", f"ua:{uid}:set"), _btn("0️⃣ Zero time", f"ua:{uid}:zero")],
        [_btn("✅ Unban" if banned else "🚫 Ban", f"ua:{uid}:{'unban' if banned else 'ban'}"),
         _btn("💬 Message", f"ua:{uid}:msg")],
    ]
    if running:
        buttons.append([_btn("🔄 Restart self", f"ua:{uid}:restart"), _btn("⏹ Stop self", f"ua:{uid}:stop")])
    elif has_session:
        buttons.append([_btn("▶️ Start self", f"ua:{uid}:start")])
    buttons += [
        [_btn("🔐 User session", f"ua:{uid}:sess"), _btn("🤖 Bot session", f"ua:{uid}:bsess")],
        [_btn("⚙️ Self modes", f"k:{uid}:0:m"), _btn("🔑 All settings", f"k:{uid}:0:a")],
        [_btn("🗂 Export self DB", f"ua:{uid}:sdb"), _btn("♻️ Reset self data", f"ua:{uid}:reset")],
        [_btn("🗑 Delete user", f"ua:{uid}:delete"), _btn("🔄 Refresh", f"ud:{uid}")],
        [_btn("⬅️ Users", "ul:all:0"), *_home_btn()],
    ]
    if new_message:
        await event.respond(_clip(text), buttons=buttons)
    else:
        await _show(event, text, buttons)


async def r_ud(event, uid):
    await _user_card(event, uid)


async def _stop_runtime(uid):
    telegram_client = client.clients.pop(int(uid), None)
    if not telegram_client:
        return
    custom_bot = getattr(telegram_client, "bot", None)
    if custom_bot and custom_bot in client._extra_clients:
        client._extra_clients.remove(custom_bot)
    for item in (custom_bot, telegram_client):
        if item is not None:
            try:
                await shutdown(item)
            except Exception:
                client.LOGS.exception("Could not disconnect session for %s", uid)


async def _start_runtime(uid):
    sessions = client.DB.get_key("SESSIONS") or {}
    session = sessions.get(f"User-{uid}")
    if not session:
        return None
    telegram_client = await client.create_client(f"User-{uid}", session)
    if telegram_client:
        data = user_data(uid)
        data["Runned"] = True
        data["ExTime"] = time.time()
        client.DB.set_key(uid, data)
    return telegram_client


async def _notify(uid, text):
    try:
        await client.bot.send_message(int(uid), text)
        return True
    except Exception:
        return False


async def _confirm(event, yes_route, no_route, question, target=""):
    await _show(event, f"⚠️ **Confirm**\n\n{question} `{target}`?\n\nThis Cannot Be Undone.",
                [[_btn("✅ Yes, do it", yes_route), _btn("❌ No", no_route)]])


async def r_ua(event, uid, action):
    uid = int(uid)
    admin = event.sender_id
    data = user_data(uid)

    if action in ("add", "del", "set"):
        if action == "set":
            raw = await _ask_text(event, f"✏️ New remaining minutes for `{uid}` (0 allowed, multiplication works):")
            if raw is None:
                return
            try:
                left, _, right = raw.replace(" ", "").partition("*")
                minutes = int(left) * (int(right) if right else 1)
                if minutes < 0:
                    raise ValueError
            except ValueError:
                return await event.respond("**֍ ❌ Invalid Number.**")
        else:
            label = "➕ Minutes to ADD" if action == "add" else "➖ Minutes to REMOVE"
            minutes = await _ask_minutes(event, f"{label} for `{uid}`:")
            if minutes is None:
                return
        current = max(0, int(data.get("Expires", 0)))
        data["Expires"] = {"add": current + minutes, "del": max(0, current - minutes), "set": minutes}[action]
        client.DB.set_key(uid, data)
        audit(admin, f"time_{action}", f"{uid}:{minutes}")
        await _notify(uid, f"🕒 Your subscription was updated by an administrator.\nRemaining: `{convert_expire(data['Expires'])}`")
        await event.respond(f"✅ `{uid}` now has `{convert_expire(data['Expires'])}`.")
        return await _user_card(event, uid)

    if action == "zero":
        data["Expires"] = 0
        client.DB.set_key(uid, data)
        audit(admin, "time_zero", uid)
    elif action == "ban":
        if is_admin(uid):
            return await event.answer("Admins Cannot Be Banned.", show_alert=True)
        reason = await _ask_text(event, f"🚫 Reason for banning `{uid}` (send `-` for none):")
        if reason is None:
            return
        set_banned(uid, "" if reason == "-" else reason)
        await _stop_runtime(uid)
        audit(admin, "ban", uid)
    elif action == "unban":
        set_banned(uid, None)
        audit(admin, "unban", uid)
        await _notify(uid, "✅ Your access to the bot has been restored.")
    elif action == "msg":
        response = await _ask(event, f"💬 Send the message for `{uid}` (text or media):")
        if response is None:
            return
        try:
            await response.copy(uid)
            await event.respond("**֍ ✅ Sent.**")
            audit(admin, "message", uid)
        except Exception as exc:
            await event.respond(f"❌ Could Not Send: `{type(exc).__name__}`")
        return
    elif action == "stop":
        await uninstall_self(uid, revoke_session=False)
        audit(admin, "stop_self", uid)
        await _notify(uid, "⏹ Your Self was stopped by an administrator.")
    elif action == "start":
        if not await _start_runtime(uid):
            return await event.answer("Could Not Start: Session Missing Or Invalid.", show_alert=True)
        audit(admin, "start_self", uid)
    elif action == "restart":
        await _stop_runtime(uid)
        if not await _start_runtime(uid):
            return await event.answer("Restart Failed. Check The Logs.", show_alert=True)
        audit(admin, "restart_self", uid)
    elif action in ("sess", "bsess"):
        if not _need_private(event):
            return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
        if action == "sess":
            value = (client.DB.get_key("SESSIONS") or {}).get(f"User-{uid}")
        else:
            with _open_db(uid) as db:
                value = db.get_key("BOTSESSION")
        if not value:
            return await event.answer("Nothing Stored.", show_alert=True)
        audit(admin, f"view_{action}", uid)
        return await event.respond(f"🔐 `{uid}`\n\n`{value}`")
    elif action == "sdb":
        if not _need_private(event):
            return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
        with _open_db(uid) as db:
            payload = redact_sensitive({k: db.get_key(k) for k in sorted(db.cache)})
        await _send_bytes(event, f"self-{uid}.json", _json_bytes(payload), f"🗂 Self data `{uid}` (secrets redacted)")
        return await event.answer()
    elif action in ("reset", "delete"):
        return await _confirm(event, f"ua:{uid}:{action}ok", f"ud:{uid}",
                              "♻️ Reset all self settings of" if action == "reset" else "🗑 Permanently delete all data of", uid)
    elif action == "resetok":
        with _open_db(uid) as db:
            for key in [k for k in list(db.cache) if k not in PROTECTED_KEYS and k != str(uid)]:
                db.del_key(key)
        audit(admin, "reset_self", uid)
        await event.answer("Self Settings Reset.", show_alert=True)
    elif action == "deleteok":
        await uninstall_self(uid, revoke_session=False)
        with _open_db(uid) as db:
            db.flushall()
        client.DB.del_key(uid)
        set_banned(uid, None)
        audit(admin, "delete_user", uid)
        await event.answer("User Deleted.", show_alert=True)
        return await r_ul(event, "all", "0")
    await _user_card(event, uid)


# ------------------------------------------------- self DB / key browser ---
def _visible_keys(db, uid, flt):
    keys = sorted(db.cache)
    indexed = list(enumerate(keys))
    if uid == 0:
        indexed = [(i, k) for i, k in indexed if not str(k).isdecimal()]
    if flt == "m":
        indexed = [(i, k) for i, k in indexed if str(db.get_key(k)) in ("ON", "OFF")]
    elif flt == "l":
        indexed = [(i, k) for i, k in indexed if isinstance(db.get_key(k), (list, dict))]
    return indexed


async def r_k(event, uid, page="0", flt="a"):
    uid = int(uid)
    with _open_db(uid) as db:
        chunk, page, pages = _paginate(_visible_keys(db, uid, flt), int(page), KEY_PAGE)
        total = len(_visible_keys(db, uid, flt))
        buttons = []
        for index, key in chunk:
            if flt == "m":
                icon = "✅" if str(db.get_key(key)) == "ON" else "⛔️"
                buttons.append([_btn(f"{icon} {key}", f"kt:{uid}:{index}:{page}:{flt}"),
                                _btn("🔎", f"kv:{uid}:{index}:{flt}")])
            else:
                buttons.append([_btn(f"🔑 {key}", f"kv:{uid}:{index}:{flt}")])
    buttons += _pager_k(uid, page, pages, flt)
    buttons.append([
        _btn("➕ New key", f"kn:{uid}"),
        _btn("🔎 Modes" if flt != "m" else "🔑 All", f"k:{uid}:0:{'m' if flt != 'm' else 'a'}"),
        _btn("📋 Lists" if flt != "l" else "🔑 All", f"k:{uid}:0:{'l' if flt != 'l' else 'a'}"),
    ])
    buttons.append([_btn("⬅️ Back", f"ud:{uid}" if uid else "db"), *_home_btn()])
    title = "Bot Database" if uid == 0 else f"Self `{uid}`"
    kind = {"m": "ON/OFF modes", "l": "lists", "a": "all keys"}.get(flt, "all keys")
    await _show(event, f"🔑 **{title}** — {kind} (`{total}`)\nTap A Key To View/Edit. In Modes View, Tap To Toggle.", buttons)


def _pager_k(uid, page, pages, flt):
    if pages <= 1:
        return []
    row = []
    if page > 0:
        row.append(_btn("⬅️", f"k:{uid}:{page - 1}:{flt}"))
    row.append(Button.inline(f"{page + 1}/{pages}", data="BotEmpty:page"))
    if page < pages - 1:
        row.append(_btn("➡️", f"k:{uid}:{page + 1}:{flt}"))
    return [row]


def _key_by_index(db, index):
    keys = sorted(db.cache)
    index = int(index)
    return keys[index] if 0 <= index < len(keys) else None


async def r_kt(event, uid, index, page, flt):
    with _open_db(uid) as db:
        key = _key_by_index(db, index)
        if key is None:
            return await event.answer("Key No Longer Exists.", show_alert=True)
        new = "OFF" if str(db.get_key(key)) == "ON" else "ON"
        db.set_key(key, new)
    audit(event.sender_id, "toggle", f"{uid}:{key}={new}")
    await r_k(event, uid, page, flt)


async def r_kv(event, uid, index, flt="a"):
    uid = int(uid)
    with _open_db(uid) as db:
        key = _key_by_index(db, index)
        if key is None:
            return await event.answer("Key No Longer Exists.", show_alert=True)
        value = redact_sensitive(db.get_key(key), key)
        shown = json.dumps(value, ensure_ascii=False, indent=1) if isinstance(value, (dict, list)) else str(value)
    buttons = [[_btn("✏️ Edit", f"ke:{uid}:{index}"), _btn("🗑 Delete", f"kd:{uid}:{index}")]]
    if shown in ("ON", "OFF"):
        buttons.insert(0, [_btn("🔁 Toggle", f"kt:{uid}:{index}:0:{flt}")])
    buttons.append([_btn("⬅️ Back", f"k:{uid}:0:{flt}"), *_home_btn()])
    await _show(event, f"🔑 **{key}**\n{_code(shown, 3200)}", buttons)


def _parse_value(raw: str):
    try:
        return json.loads(raw)
    except ValueError:
        return raw


async def r_ke(event, uid, index):
    with _open_db(uid) as db:
        key = _key_by_index(db, index)
    if key is None:
        return await event.answer("Key No Longer Exists.", show_alert=True)
    raw = await _ask_text(event, f"✏️ New value for `{key}` (JSON for lists/objects/numbers, otherwise plain text):")
    if raw is None:
        return
    with _open_db(uid) as db:
        db.set_key(key, _parse_value(raw))
    audit(event.sender_id, "edit_key", f"{uid}:{key}")
    await event.respond("**֍ ✅ Saved.**", buttons=[[_btn("🔑 Back to key", f"kv:{uid}:{index}:a")]])


async def r_kn(event, uid):
    key = await _ask_text(event, "➕ New key name:")
    if not key:
        return
    raw = await _ask_text(event, f"Value for `{key}` (JSON or plain text):")
    if raw is None:
        return
    with _open_db(uid) as db:
        db.set_key(key, _parse_value(raw))
    audit(event.sender_id, "new_key", f"{uid}:{key}")
    await event.respond("**֍ ✅ Saved.**", buttons=[[_btn("🔑 Keys", f"k:{uid}:0:a")]])


async def r_kd(event, uid, index):
    with _open_db(uid) as db:
        key = _key_by_index(db, index)
    if key is None:
        return await event.answer("Key No Longer Exists.", show_alert=True)
    await _confirm(event, f"kdo:{uid}:{index}", f"kv:{uid}:{index}:a", "🗑 Delete key", key)


async def r_kdo(event, uid, index):
    with _open_db(uid) as db:
        key = _key_by_index(db, index)
        if key is None:
            return await event.answer("Key No Longer Exists.", show_alert=True)
        db.del_key(key)
    audit(event.sender_id, "del_key", f"{uid}:{key}")
    await r_k(event, uid, "0", "a")


# ------------------------------------------------------------- broadcast ---
async def r_bc(event, audience=None):
    if audience is None:
        buttons = [[_btn(f"{name} ({len(_audience(key))})", f"bc:{key}")] for key, name in AUDIENCES.items()]
        buttons.append(_home_btn())
        return await _show(event, "📢 **Broadcast**\n\nChoose The Audience:", buttons)
    ids = _audience(audience)
    if not ids:
        return await event.answer("This Audience Is Empty.", show_alert=True)
    response = await _ask(event, f"📢 Send The Message To Broadcast To **{AUDIENCES[audience]}** (`{len(ids)}` Users). Text, Photo, File… Anything Works:")
    if response is None:
        return
    PENDING[event.sender_id] = {"type": "bc", "message": response, "ids": ids, "audience": audience}
    await event.respond(
        f"**֍ 📢 Ready To Send To `{len(ids)}` User(s) ({AUDIENCES[audience]}).**\nThe Message You Just Sent Is Exactly What They Will Receive.",
        buttons=[[_btn("🚀 Send now", "bcgo"), _btn("❌ Cancel", "bccancel")]],
    )


async def r_bccancel(event):
    PENDING.pop(event.sender_id, None)
    await _show(event, "↩️ Cancelled.", [_home_btn()])


async def r_bcgo(event):
    job = PENDING.pop(event.sender_id, None)
    if not job or job.get("type") != "bc":
        return await event.answer("Nothing Pending.", show_alert=True)
    await event.answer("Broadcast Started.")
    status = await event.edit(f"**֍ 📢 Sending… 0/{len(job['ids'])}**")
    audit(event.sender_id, "broadcast", f"{job['audience']}:{len(job['ids'])}")

    async def run():
        sent = failed = 0
        for position, uid in enumerate(job["ids"], 1):
            try:
                await job["message"].copy(uid)
                sent += 1
            except errors.FloodWait as exc:
                await asyncio.sleep(int(exc.value) + 1)
                try:
                    await job["message"].copy(uid)
                    sent += 1
                except Exception:
                    failed += 1
            except Exception:
                failed += 1
            await asyncio.sleep(0.06)
            if position % 25 == 0:
                try:
                    await status.edit(f"**֍ 📢 Sending… {position}/{len(job['ids'])}**")
                except Exception:
                    pass
        try:
            await status.edit(f"✅ **Broadcast Finished**\n\nSent: `{sent}`\nFailed: `{failed}`", buttons=[_home_btn()])
        except Exception:
            pass

    asyncio.create_task(run())


# ------------------------------------------------------------ bulk tools ---
async def r_bulk(event):
    await _show(event, "🧰 **Bulk Tools**\n\nActions That Affect Many Users At Once.", [
        [_btn("🎁 Gift time to a group", "bg")],
        [_btn("🔄 Restart all running selfs", "brst")],
        [_btn("⏹ Stop all running selfs", "bstop")],
        [_btn("🧹 Delete unverified records", "bunv")],
        _home_btn(),
    ])


async def r_bg(event, audience=None):
    if audience is None:
        buttons = [[_btn(f"{name} ({len(_audience(key))})", f"bg:{key}")] for key, name in AUDIENCES.items()]
        buttons.append([_btn("⬅️ Back", "bulk")])
        return await _show(event, "🎁 **Gift Time**\n\nChoose Who Receives It:", buttons)
    ids = _audience(audience)
    if not ids:
        return await event.answer("This Audience Is Empty.", show_alert=True)
    minutes = await _ask_minutes(event, f"🎁 Minutes To Add For **{AUDIENCES[audience]}** (`{len(ids)}` Users):")
    if minutes is None:
        return
    PENDING[event.sender_id] = {"type": "gift", "ids": ids, "minutes": minutes}
    await event.respond(f"**֍ 🎁 Add `{convert_expire(minutes)}` to `{len(ids)}` User(s)?**",
                        buttons=[[_btn("✅ Confirm", "bggo"), _btn("❌ Cancel", "bccancel")]])


async def r_bggo(event):
    job = PENDING.pop(event.sender_id, None)
    if not job or job.get("type") != "gift":
        return await event.answer("Nothing Pending.", show_alert=True)
    for uid in job["ids"]:
        data = user_data(uid)
        data["Expires"] = max(0, int(data.get("Expires", 0))) + job["minutes"]
        client.DB.set_key(uid, data)
    audit(event.sender_id, "gift_time", f"{len(job['ids'])}:{job['minutes']}")
    await _show(event, f"✅ Added `{convert_expire(job['minutes'])}` to `{len(job['ids'])}` user(s).", [[_btn("⬅️ Bulk tools", "bulk")]])


async def r_bstop(event):
    await _confirm(event, "bstopok", "bulk", "⏹ Stop all running selfs:", len(client.clients))


async def r_bstopok(event):
    count = 0
    for uid in list(client.clients):
        await uninstall_self(uid, revoke_session=False)
        count += 1
    audit(event.sender_id, "stop_all", count)
    await _show(event, f"✅ Stopped `{count}` self(s).", [[_btn("⬅️ Bulk tools", "bulk")]])


async def r_brst(event):
    await _confirm(event, "brstok", "bulk", "🔄 Restart all running selfs:", len(client.clients))


async def r_brstok(event):
    await event.answer("Restarting…")
    ok = bad = 0
    for uid in list(client.clients):
        await _stop_runtime(uid)
        if await _start_runtime(uid):
            ok += 1
        else:
            bad += 1
    audit(event.sender_id, "restart_all", f"{ok}/{bad}")
    await _show(event, f"✅ Restarted: `{ok}` · failed: `{bad}`", [[_btn("⬅️ Bulk tools", "bulk")]])


async def r_bunv(event):
    await _confirm(event, "bunvok", "bulk", "🧹 Delete unverified user records:", len(_audience("unv")))


async def r_bunvok(event):
    ids = _audience("unv")
    for uid in ids:
        client.DB.del_key(uid)
    audit(event.sender_id, "purge_unverified", len(ids))
    await _show(event, f"✅ Removed `{len(ids)}` record(s).", [[_btn("⬅️ Bulk tools", "bulk")]])


# -------------------------------------------------------------- settings ---
def _on(value) -> str:
    return "✅ ON" if value else "⛔️ OFF"


async def r_set(event, action=None):
    settings = bot_settings()
    admin = event.sender_id
    if action == "maint":
        settings["maintenance"] = not settings["maintenance"]
        audit(admin, "maintenance", settings["maintenance"])
    elif action == "reg":
        settings["registration"] = not settings["registration"]
        audit(admin, "registration", settings["registration"])
    elif action in ("trial", "mtext", "support", "prices", "welcome"):
        prompts = {
            "trial": "🎁 Free trial minutes for newly verified users (0 = disabled; `1440*3` works):",
            "mtext": "🛠 Message shown to users during maintenance (`-` = default):",
            "support": "👤 Support username (without @) used by the Buy button (`-` = first admin):",
            "prices": "💎 Text of the Plans & Pricing page (`-` = default text):",
            "welcome": "👋 Extra text appended to the welcome message (`-` = none):",
        }
        raw = await _ask_text(event, prompts[action])
        if raw is None:
            return
        if action == "trial":
            try:
                settings["trial_minutes"] = 0 if raw == "0" else parse_positive_minutes(raw)
            except ValueError as exc:
                return await event.respond(f"❌ {exc}")
        else:
            key = {"mtext": "maintenance_text", "support": "support", "prices": "prices_text", "welcome": "welcome_extra"}[action]
            settings[key] = "" if raw == "-" else raw
            if action == "mtext" and raw == "-":
                settings[key] = "🛠 The bot is under maintenance. Please try again later."
        audit(admin, f"setting_{action}")
    if action:
        save_bot_settings(settings)
    text = (
        "⚙️ **Bot Settings**\n\n"
        f"🛠 Maintenance: {_on(settings['maintenance'])}\n"
        f"🔓 Registration Open: {_on(settings['registration'])}\n"
        f"🎁 Trial For New Users: `{convert_expire(settings['trial_minutes'])}`\n"
        f"👤 Support: `{settings['support'] or 'First Admin'}`\n"
        f"💎 Custom Prices Text: `{'set' if settings['prices_text'] else 'default'}`\n"
        f"👋 Welcome Extra: `{'set' if settings['welcome_extra'] else 'none'}`"
    )
    buttons = [
        [_btn(f"🛠 Maintenance: {_on(settings['maintenance'])}", "set:maint")],
        [_btn(f"🔓 Registration: {_on(settings['registration'])}", "set:reg")],
        [_btn("🎁 Trial time", "set:trial"), _btn("🛠 Maintenance text", "set:mtext")],
        [_btn("👤 Support contact", "set:support"), _btn("💎 Prices text", "set:prices")],
        [_btn("👋 Welcome extra", "set:welcome")],
        _home_btn(),
    ]
    await _show(event, text, buttons)


# -------------------------------------------------- admins and channels ---
def _extra_admins() -> list[int]:
    value = client.DB.get_key("EXTRA_ADMINS")
    return [int(x) for x in value] if isinstance(value, list) else []


async def r_adm(event, action=None, target=None, perm=None):
    admin = event.sender_id
    if action == "add":
        value = await _ask_int(event, "👮 Numeric ID of the new admin:", 1)
        if value is None:
            return
        extra = _extra_admins()
        if value not in extra and value not in BASE_ADMINS:
            extra.append(value)
            client.DB.set_key("EXTRA_ADMINS", extra)
        apply_persistent_config()
        audit(admin, "admin_add", value)
    elif action == "del":
        value = int(target)
        if value in BASE_ADMINS:
            return await event.answer("Environment Admins Can Only Be Changed Via The ADMINS Variable.", show_alert=True)
        client.DB.set_key("EXTRA_ADMINS", [x for x in _extra_admins() if x != value])
        if value in client.ADMINS:
            client.ADMINS.remove(value)
        data = client.DB.get_key("ADMIN_PERMS")
        if isinstance(data, dict) and data.pop(str(value), None) is not None:
            client.DB.set_key("ADMIN_PERMS", data)
        audit(admin, "admin_del", value)
    elif action == "perm":
        return await _admin_perm_card(event, int(target), perm)
    buttons = []
    for uid in client.ADMINS:
        if uid in BASE_ADMINS:
            buttons.append([Button.inline(f"🔒 {uid} (Env · Full Access)", data="BotEmpty:env")])
        else:
            count = len(get_perms(uid))
            buttons.append([_btn(f"🔑 {uid} · {count}/{len(ADMIN_PERMS)} access", f"adm:perm:{uid}"),
                            _btn("🗑", f"adm:del:{uid}")])
    buttons.append([_btn("➕ Add admin", "adm:add")])
    buttons.append(_home_btn())
    await _show(event, "👮 **Admins & Access**\n\nEnvironment Admins Always Have Full Access And Are Protected. "
                       "Tap An Extra Admin To Choose Which Sections They May Open.", buttons)


async def _admin_perm_card(event, uid, toggle=None):
    if uid in BASE_ADMINS:
        return await event.answer("Environment Admins Always Have Full Access.", show_alert=True)
    current = get_perms(uid)
    if toggle in ADMIN_PERMS:
        current = [p for p in current if p != toggle] if toggle in current else current + [toggle]
        set_perms(uid, current)
        audit(event.sender_id, "admin_perm", f"{uid}:{toggle}")
    elif toggle in ("all", "none"):
        current = list(ADMIN_PERMS) if toggle == "all" else []
        set_perms(uid, current)
        audit(event.sender_id, "admin_perm", f"{uid}:{toggle}")
    buttons = [[_btn(("✅ " if key in current else "⬜️ ") + label, f"adm:perm:{uid}:{key}")]
               for key, label in ADMIN_PERMS.items()]
    buttons.append([_btn("✅ All", f"adm:perm:{uid}:all"), _btn("⬜️ None", f"adm:perm:{uid}:none")])
    buttons.append([_btn("⬅️ Admins", "adm"), *_home_btn()])
    await _show(event, f"🔑 **Access Of Admin** `{uid}`\n\nOnly The Ticked Sections Can Be Opened By This Admin.", buttons)


async def r_ch(event, action=None, target=None):
    channels = list(config.CHANNELS)
    if action == "add":
        raw = await _ask_text(event, "📡 Channel username to require (without @):")
        if not raw:
            return
        raw = raw.replace("https://t.me/", "").lstrip("@")
        if raw not in channels:
            channels.append(raw)
    elif action == "del":
        channels = [c for c in channels if c != target]
    elif action == "reset":
        channels = list(BASE_CHANNELS)
    if action:
        client.DB.set_key("BOT_CHANNELS", channels)
        config.CHANNELS[:] = channels
        audit(event.sender_id, f"channel_{action}", target or "")
    buttons = [[_btn(f"🗑 @{c}", f"ch:del:{c}")] for c in config.CHANNELS]
    buttons.append([_btn("➕ Add channel", "ch:add"), _btn("↩️ Reset to default", "ch:reset")])
    buttons.append(_home_btn())
    await _show(event, "📡 **Required Channels** (Users Must Join To Use The Bot)\n\nThe Bot Must Be Able To Read The Channel Membership.", buttons)


# -------------------------------------------------------------- database ---
async def r_db(event, action=None, arg=None):
    admin = event.sender_id
    if action in ("exp", "expfull"):
        if not _need_private(event):
            return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
        data = client.DB.export_db()
        if action == "exp":
            data = redact_sensitive(data)
        audit(admin, "db_export", action)
        await _send_bytes(event, "database.json" if action == "exp" else "database-FULL.json", _json_bytes(data),
                          "🗂 Database export" + (" (secrets redacted)" if action == "exp" else " ⚠️ CONTAINS SESSIONS — keep it private"))
        return await event.answer()
    if action == "bk":
        if not _need_private(event):
            return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
        path = await asyncio.get_running_loop().run_in_executor(None, client.DB.backup)
        audit(admin, "db_backup", path.name)
        await event.client.send_file(event.chat_id, str(path), caption=f"💾 `{path.name}` — Contains Sessions, Keep It Private")
        return await event.answer()
    if action == "ls":
        names = client.DB.list_backups()[::-1]
        chunk, page, pages = _paginate(names, int(arg or 0), PAGE)
        buttons = [[_btn(f"📄 {name}", f"db:one:{names.index(name)}")] for name in chunk]
        buttons += _pager("db:ls", page, pages)
        buttons.append([_btn("⬅️ Back", "db"), *_home_btn()])
        return await _show(event, f"📂 **Backups** (`{len(names)}`)", buttons)
    if action in ("one", "get", "rst", "rstok", "del", "delok"):
        names = client.DB.list_backups()[::-1]
        index = int(arg)
        if not 0 <= index < len(names):
            return await event.answer("Backup Not Found.", show_alert=True)
        name = names[index]
        if action == "one":
            size = client.DB._safe_backup_path(name).stat().st_size
            return await _show(event, f"📄 **{name}**\nSize: `{_fmt_size(size)}`", [
                [_btn("📥 Download", f"db:get:{index}"), _btn("♻️ Restore", f"db:rst:{index}")],
                [_btn("🗑 Delete", f"db:del:{index}")],
                [_btn("⬅️ Back", "db:ls:0")],
            ])
        if action == "get":
            if not _need_private(event):
                return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
            await event.client.send_file(event.chat_id, str(client.DB._safe_backup_path(name)), caption=name)
            return await event.answer()
        if action == "rst":
            return await _confirm(event, f"db:rstok:{index}", f"db:one:{index}", "♻️ Restore (overwrites existing keys) from", name)
        if action == "rstok":
            return await _restore(event, name)
        if action == "del":
            return await _confirm(event, f"db:delok:{index}", f"db:one:{index}", "🗑 Delete backup", name)
        client.DB._safe_backup_path(name).unlink(missing_ok=True)
        audit(admin, "backup_delete", name)
        return await r_db(event, "ls", "0")
    if action == "up":
        response = await _ask(event, "📥 Upload a backup `.json` file created by this bot:")
        if response is None:
            return
        if not response.document or int(response.document.file_size or 0) > 50 * 1048576:
            return await event.respond("**֍ ❌ Send A JSON Backup File (Max 50 MB).**")
        target = client.DB._safe_backup_path(f"uploaded-{int(time.time())}.json")
        await response.download(file_name=str(target))
        return await event.respond(f"✅ Stored As `{target.name}`. Open **Backups** To Restore It.",
                                   buttons=[[_btn("📂 Backups", "db:ls:0")]])
    rows, owners = _db_counts()
    text = (
        "🗂 **Database**\n\n"
        f"Engine: `{'PostgreSQL' if client.DB.is_postgres else 'SQLite'}`\n"
        f"Schema: `{client.DB.schema_version()}` · rows `{rows}` · owners `{owners}`\n"
        f"Backups: `{len(client.DB.list_backups())}` in `{client.DB.backup_dir()}`"
    )
    await _show(event, text, [
        [_btn("📤 Export (redacted)", "db:exp"), _btn("🔓 Export FULL", "db:expfull")],
        [_btn("💾 Backup now", "db:bk"), _btn("📂 Backups", "db:ls:0")],
        [_btn("📥 Upload backup", "db:up"), _btn("🔑 Bot keys", "k:0:0:a")],
        _home_btn(),
    ])


async def _restore(event, name):
    loop = asyncio.get_running_loop()
    try:
        applied = await loop.run_in_executor(None, client.DB.restore, name, True)
    except Exception as exc:
        return await _show(event, f"❌ Restore failed: `{type(exc).__name__}: {exc}`", [[_btn("⬅️ Back", "db")]])
    for telegram_client in client.clients.values():
        db = getattr(telegram_client, "DB", None)
        if db:
            db.load_cache()
    apply_persistent_config()
    audit(event.sender_id, "db_restore", name)
    await _show(event, f"✅ Restored `{applied}` row(s) from `{name}`.\nRestart running selfs for full effect.", [[_btn("⬅️ Database", "db")]])


# ---------------------------------------------------------------- system ---
def _tail(path, lines=40):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as stream:
            return "".join(deque(stream, maxlen=lines))
    except OSError:
        return ""


async def r_sys(event, action=None, arg=None):
    admin = event.sender_id
    back = [[_btn("⬅️ System", "sys")]]
    if action == "reload":
        from .Reload import reload_plugins
        await event.answer("Reloading…")
        failures = await reload_plugins()
        audit(admin, "reload", len(failures))
        return await _show(event, f"♻️ Reloaded. Failed modules: `{len(failures)}`\n" + "\n".join(f"• `{k}`" for k in failures), back)
    if action == "logs":
        text = _tail("TNT.log", 25) or "No Log Output."
        return await _show(event, "📜 **Last Log Lines**\n" + _code(text[-3300:]),
                           [[_btn("📥 Download log", "sys:logfile"), _btn("🔄 Refresh", "sys:logs")], *back])
    if action == "logfile":
        if not _need_private(event):
            return await event.answer("Use This In A Private Chat With The Bot.", show_alert=True)
        if not Path("TNT.log").is_file():
            return await event.answer("No Log File.", show_alert=True)
        await event.client.send_file(event.chat_id, "TNT.log", caption="**֍ 📜 TNT.log**")
        return await event.answer()
    if action == "plugins":
        from TNTSelf.functions.registry import REGISTRY
        summary = REGISTRY.summary()
        failed = [r for r in REGISTRY.records.values() if r.status == "failed"]
        erroring = sorted((r for r in REGISTRY.records.values() if r.runtime_errors), key=lambda r: -r.runtime_errors)[:8]
        lines = [f"🔌 **Plugins**\n\nTotal `{summary['total']}` · loaded `{summary['loaded']}` · failed `{summary['failed']}` · duplicate cmds `{summary['duplicates']}` · runtime errors `{summary['runtime_errors']}`"]
        for record in failed:
            lines.append(f"\n❌ `{record.name}`: {record.error[:150]}")
        for record in erroring:
            lines.append(f"\n⚠️ `{record.name}` ×{record.runtime_errors}: {record.last_runtime_error[-120:]}")
        return await _show(event, "\n".join(lines), back)
    if action == "jobs":
        jobs = client.scheduler.get_jobs()
        lines = [f"⏰ **Scheduler** — `{len(jobs)}` Job(s)\n"]
        for job in jobs[:40]:
            nxt = job.next_run_time.strftime("%H:%M:%S") if job.next_run_time else "paused"
            lines.append(f"• `{job.id}` → {nxt}")
        return await _show(event, "\n".join(lines), back)
    if action == "ping":
        start = time.perf_counter()
        await client.bot.get_me()
        lines = [f"🏓 Bot API: `{(time.perf_counter() - start) * 1000:.0f} ms`"]
        for uid, telegram_client in list(client.clients.items())[:15]:
            start = time.perf_counter()
            try:
                await telegram_client.get_me()
                lines.append(f"• `{uid}`: `{(time.perf_counter() - start) * 1000:.0f} ms`")
            except Exception as exc:
                lines.append(f"• `{uid}`: ❌ {type(exc).__name__}")
        return await _show(event, "\n".join(lines), [[_btn("🔄 Again", "sys:ping")], *back])
    if action == "disk":
        total_size, files = 0, 0
        base = Path(config.MAINPATH)
        if base.exists():
            for item in base.rglob("*"):
                if item.is_file():
                    files += 1
                    total_size += item.stat().st_size
        try:
            usage = shutil.disk_usage(str(base if base.exists() else "."))
            disk = f"\nDisk: `{_fmt_size(usage.used)}` / `{_fmt_size(usage.total)}`"
        except OSError:
            disk = ""
        return await _show(event, f"🧹 **Downloads Folder**\n\nFiles: `{files}` · size `{_fmt_size(total_size)}`{disk}",
                           [[_btn("🧹 Delete files older than 1 day", "sys:cleanok")], *back])
    if action == "cleanok":
        cutoff = time.time() - 86400
        removed = freed = 0
        base = Path(config.MAINPATH)
        for item in (list(base.rglob("*")) if base.exists() else []):
            try:
                if item.is_file() and item.stat().st_mtime < cutoff:
                    freed += item.stat().st_size
                    item.unlink()
                    removed += 1
            except OSError:
                continue
        audit(admin, "cleanup", removed)
        return await _show(event, f"✅ Removed `{removed}` file(s), freed `{_fmt_size(freed)}`.", back)
    if action == "restart":
        return await _confirm(event, "sys:restartok", "sys", "🔁 Restart the whole bot process", "now")
    if action == "restartok":
        audit(admin, "restart_process")
        await _show(event, "🔁 Restarting… the bot will be back in a few seconds.")
        await asyncio.sleep(1)
        try:
            if client.scheduler.running:
                client.scheduler.shutdown(wait=False)
            await client.close()
        finally:
            os.execv(sys.executable, [sys.executable, "-m", "TNTSelf"])
    if action == "sessions":
        lines = [f"🔌 **Connected Sessions** — `{len(client.clients)}`\n"]
        for uid, telegram_client in client.clients.items():
            me = getattr(telegram_client, "me", None)
            name = getattr(me, "first_name", "") or ""
            lines.append(f"• `{uid}` {name} — {'🟢' if telegram_client.is_connected else '🔴'}"
                         f"{' 🤖' if getattr(telegram_client, 'bot', None) else ''}")
        return await _show(event, "\n".join(lines), back)
    await _show(event, "🖥 **System**", [
        [_btn("♻️ Reload plugins", "sys:reload"), _btn("🔁 Restart bot", "sys:restart")],
        [_btn("📜 Logs", "sys:logs"), _btn("🔌 Plugins", "sys:plugins")],
        [_btn("⏰ Scheduler", "sys:jobs"), _btn("🏓 Ping", "sys:ping")],
        [_btn("🔌 Sessions", "sys:sessions"), _btn("🧹 Downloads", "sys:disk")],
        _home_btn(),
    ])


# ----------------------------------------------------- commands + audit ---
async def r_cmd(event, page="0", action=None):
    if action == "reset":
        for item in client.COMMANDS.values():
            item["count"] = 0
        audit(event.sender_id, "reset_command_stats")
    ranked = sorted(client.COMMANDS.values(), key=lambda i: int(i.get("count", 0) or 0), reverse=True)
    ranked = [i for i in ranked if i.get("count")]
    chunk, page, pages = _paginate(ranked, int(page), 15)
    lines = [f"⭐ **Command Usage** (Since Last Restart) — `{sum(int(i['count']) for i in ranked)}` Calls\n"]
    for position, item in enumerate(chunk, page * 15 + 1):
        lines.append(f"`{position:>2}.` `{item.get('command')}` — **{item['count']}**")
    if not chunk:
        lines.append("No Commands Recorded Yet.")
    buttons = _pager("cmd", page, pages)
    buttons.append([_btn("🧹 Reset counters", "cmd:0:reset")])
    buttons.append(_home_btn())
    await _show(event, "\n".join(lines), buttons)


async def r_aud(event, page="0"):
    log = client.DB.get_key("ADMIN_AUDIT")
    log = list(reversed(log)) if isinstance(log, list) else []
    chunk, page, pages = _paginate(log, int(page), 12)
    lines = [f"🧾 **Audit Log** — `{len(log)}` Entries\n"]
    for item in chunk:
        lines.append(f"`{_fmt_ts(item.get('t'))}` `{item.get('admin')}` **{item.get('action')}** {item.get('target')}")
    if not chunk:
        lines.append("Empty.")
    buttons = _pager("aud", page, pages)
    buttons.append(_home_btn())
    await _show(event, "\n".join(lines), buttons)


# ---------------------------------------------------------------- router ---
ROUTES = {
    "home": r_home, "stats": r_stats, "ul": r_ul, "ulx": r_ulx, "find": r_find, "ud": r_ud, "ua": r_ua,
    "k": r_k, "kt": r_kt, "kv": r_kv, "ke": r_ke, "kn": r_kn, "kd": r_kd, "kdo": r_kdo,
    "bc": r_bc, "bcgo": r_bcgo, "bccancel": r_bccancel,
    "bulk": r_bulk, "bg": r_bg, "bggo": r_bggo, "bstop": r_bstop, "bstopok": r_bstopok,
    "brst": r_brst, "brstok": r_brstok, "bunv": r_bunv, "bunvok": r_bunvok,
    "set": r_set, "adm": r_adm, "ch": r_ch, "db": r_db, "sys": r_sys, "cmd": r_cmd, "aud": r_aud,
}


@client.Callback(data=r"AD:(.+)", onlysubs=False, onlyadmins=True)
async def admin_router(event):
    parts = event.data_match.group(1).split(":")
    handler = ROUTES.get(parts[0])
    if handler is None:
        return await event.answer("Unknown Action.", show_alert=True)
    if not has_perm(event.sender_id, ROUTE_PERMS.get(parts[0])):
        return await event.answer("⛔ You Do Not Have Access To This Section.", show_alert=True)
    await handler(event, *parts[1:])


@client.BotCommand(pattern=r"/panel", onlyadmins=True)
async def open_panel(event):
    text, buttons = _home_view()
    await event.reply(text, buttons=buttons)


@client.Callback(data="OpenAdminPanel", onlysubs=False, onlyadmins=True)
async def open_panel_callback(event):
    text, buttons = _home_view()
    await _show(event, text, buttons)


@client.BotCommand(pattern=r"/user(?:\s+(\d+))?", onlyadmins=True)
async def user_command(event):
    match = event.pattern_match.group(1)
    if not match:
        try:
            response = await conversation.ask(
                client.bot, event.chat_id, "Send the user's numeric Telegram ID (or /cancel):", timeout=120
            )
        except (asyncio.TimeoutError, conversation.AlreadyWaiting):
            return
        match = (response.raw_text or "").strip()
        if not match.isdecimal():
            return await event.reply("**֍ ↩️ Cancelled.**")
    uid = int(match)
    user_data(uid)
    await _user_card(event, uid, new_message=True)
