"""Shared helpers for the Telegram manager bot."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from TNTSelf import client, config

DEFAULT_USER = {"Phone": "", "PhoneVerified": False, "PhoneVerifiedAt": 0, "Expires": 0, "Runned": False, "ExTime": 0}


def user_data(user_id: int) -> dict:
    data = client.DB.get_key(int(user_id))
    if not isinstance(data, dict):
        data = DEFAULT_USER.copy()
        client.DB.set_key(int(user_id), data)
    else:
        for key, value in DEFAULT_USER.items():
            data.setdefault(key, value)
    return data


def save_sessions(sessions: dict[str, str]) -> None:
    """Persist sessions in the primary database and update the live config."""
    clean = {str(k): str(v) for k, v in sessions.items() if k and v}
    client.DB.set_key("SESSIONS", clean)
    config.SESSIONS.clear()
    config.SESSIONS.update(clean)
    client.sessions = config.SESSIONS

    # Optional file persistence for non-Railway deployments.
    try:
        path = Path(config.SESDIR)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=path.name, dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(clean, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    except OSError:
        client.LOGS.warning("Could not write optional sessions file; database copy is saved.")


def is_admin(user_id: int) -> bool:
    return int(user_id or 0) in client.ADMINS


def parse_positive_minutes(value: Any) -> int:
    """Parse minutes or a multiplication expression such as 1440*5."""
    raw = str(value or "").strip().replace(",", "").replace(" ", "")
    match = re.fullmatch(r"(\d+)(?:\*(\d+))?", raw)
    if not match:
        raise ValueError("Enter Minutes As A Positive Integer Or Multiplication, e.g. 1440*5.")
    left = int(match.group(1))
    right = int(match.group(2) or 1)
    result = left * right
    if left < 1 or right < 1 or result < 1:
        raise ValueError("The Result Must Be Greater Than Zero.")
    return result


def safe_filename(name: str) -> str:
    return "".join(ch for ch in name if ch.isalnum() or ch in "._-") or "export.json"


def redact_sensitive(value: Any, key: str = "") -> Any:
    sensitive = ("session", "token", "password", "api_hash", "secret", "auth_key", "phone")
    if any(item in str(key).lower() for item in sensitive):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(name): redact_sensitive(item, str(name)) for name, item in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    return value


# ---------------------------------------------------------------------------
# Admin-managed runtime configuration (stored in the global bot database).
# ---------------------------------------------------------------------------
import time as _time

BASE_ADMINS = tuple(config.ADMINS)
BASE_CHANNELS = tuple(config.CHANNELS)

DEFAULT_SETTINGS = {
    "maintenance": False,
    "maintenance_text": "🛠 The Bot Is Under Maintenance. Please Try Again Later.",
    "registration": True,
    "trial_minutes": 0,
    "support": "",
    "prices_text": "",
    "welcome_extra": "",
}
AUDIT_LIMIT = 300


def bot_settings() -> dict:
    stored = client.DB.get_key("BOT_SETTINGS")
    result = dict(DEFAULT_SETTINGS)
    if isinstance(stored, dict):
        result.update({k: v for k, v in stored.items() if k in DEFAULT_SETTINGS})
    return result


def trial_for(user_id) -> int:
    """Free trial minutes this user can still take (0: none). One trial per account, only while unsubscribed."""
    minutes = int(bot_settings().get("trial_minutes") or 0)
    data = user_data(user_id)
    used = data.get("TrialGiven") or int(data.get("Expires", 0)) > 0
    return 0 if used or not data.get("PhoneVerified") else minutes


def give_trial(user_id) -> int:
    """Add the free trial if the user can take it and return the added minutes."""
    minutes = trial_for(user_id)
    if minutes > 0:
        data = user_data(user_id)
        data.update(Expires=minutes, TrialGiven=True, TrialAt=int(_time.time()))
        client.DB.set_key(int(user_id), data)
    return minutes


def save_bot_settings(settings: dict) -> None:
    client.DB.set_key("BOT_SETTINGS", {k: settings.get(k, v) for k, v in DEFAULT_SETTINGS.items()})


def banned_users() -> dict:
    data = client.DB.get_key("BANNED_USERS")
    return data if isinstance(data, dict) else {}


def set_banned(user_id: int, reason: str | None) -> None:
    data = banned_users()
    if reason is None:
        data.pop(str(int(user_id)), None)
    else:
        data[str(int(user_id))] = {"reason": reason, "at": int(_time.time())}
    client.DB.set_key("BANNED_USERS", data)


def is_banned(user_id: int) -> bool:
    return str(int(user_id or 0)) in banned_users()


def access_block_reason(user_id: int) -> str | None:
    """Return a message when a non-admin user must be blocked, else None."""
    user_id = int(user_id or 0)
    if is_admin(user_id):
        return None
    if is_banned(user_id):
        reason = banned_users().get(str(user_id), {}).get("reason") or ""
        return "**֍ You Have Been Banned From This Bot.**" + (f"\n\nReason: {reason}" if reason else "")
    settings = bot_settings()
    if settings["maintenance"]:
        return settings["maintenance_text"]
    return None


def audit(admin_id: int, action: str, target: Any = "") -> None:
    log = client.DB.get_key("ADMIN_AUDIT")
    if not isinstance(log, list):
        log = []
    log.append({"t": int(_time.time()), "admin": int(admin_id or 0), "action": action, "target": str(target)})
    client.DB.set_key("ADMIN_AUDIT", log[-AUDIT_LIMIT:])


def all_users() -> list[tuple[int, dict]]:
    """Every user record stored in the global database: [(user_id, data), ...]."""
    users = []
    for key in list(client.DB.cache):
        if not str(key).isdecimal():
            continue
        value = client.DB.get_key(key)
        if isinstance(value, dict) and ("Expires" in value or "Phone" in value or "Runned" in value):
            users.append((int(key), value))
    return users


def apply_persistent_config() -> None:
    """Merge admin-managed admins and channels into the live config lists."""
    extra = client.DB.get_key("EXTRA_ADMINS")
    if isinstance(extra, list):
        for item in extra:
            try:
                item = int(item)
            except (TypeError, ValueError):
                continue
            if item not in client.ADMINS:
                client.ADMINS.append(item)
    channels = client.DB.get_key("BOT_CHANNELS")
    if isinstance(channels, list):
        config.CHANNELS[:] = [str(c).lstrip("@") for c in channels if str(c).strip()]


try:
    apply_persistent_config()
except Exception:  # database not ready; the admin panel retries on use
    pass


# ------------------------------------------------------- admin permissions ---
ADMIN_PERMS = {
    "users": "👥 Users",
    "broadcast": "📢 Broadcast",
    "bulk": "🧰 Bulk Tools",
    "settings": "⚙️ Settings & Channels",
    "database": "🗂 Database",
    "system": "🖥 System & plugins",
    "admins": "👮 Manage Admins",
}
# Admin console route -> permission needed. Routes not listed are open to every admin.
ROUTE_PERMS = {
    "ul": "users", "ulx": "users", "find": "users", "ud": "users", "ua": "users",
    "bc": "broadcast", "bcgo": "broadcast", "bccancel": "broadcast",
    "bulk": "bulk", "bg": "bulk", "bggo": "bulk", "bstop": "bulk", "bstopok": "bulk",
    "brst": "bulk", "brstok": "bulk", "bunv": "bulk", "bunvok": "bulk",
    "set": "settings", "ch": "settings",
    "db": "database", "k": "database", "kt": "database", "kv": "database", "ke": "database",
    "kn": "database", "kd": "database", "kdo": "database",
    "sys": "system",
    "adm": "admins", "perm": "admins",
}


def admin_permissions() -> dict:
    data = client.DB.get_key("ADMIN_PERMS")
    return data if isinstance(data, dict) else {}


def get_perms(user_id: int) -> list[str]:
    """Permissions of an admin. Environment admins and admins never restricted hold all of them."""
    user_id = int(user_id or 0)
    if user_id in BASE_ADMINS:
        return list(ADMIN_PERMS)
    stored = admin_permissions().get(str(user_id))
    if not isinstance(stored, list):
        return list(ADMIN_PERMS)
    return [p for p in stored if p in ADMIN_PERMS]


def has_perm(user_id: int, perm: str | None) -> bool:
    return perm is None or perm in get_perms(user_id)


def set_perms(user_id: int, perms: list[str]) -> None:
    data = admin_permissions()
    data[str(int(user_id))] = [p for p in ADMIN_PERMS if p in perms]
    client.DB.set_key("ADMIN_PERMS", data)
