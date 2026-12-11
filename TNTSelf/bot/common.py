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
        raise ValueError("Enter minutes as a positive integer or multiplication, e.g. 1440*5.")
    left = int(match.group(1))
    right = int(match.group(2) or 1)
    result = left * right
    if left < 1 or right < 1 or result < 1:
        raise ValueError("The result must be greater than zero.")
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
