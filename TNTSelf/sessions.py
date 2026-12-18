"""Session-string helpers (pure Python, no Telegram imports).

Kurigram (Pyrogram) and the former Telethon backend use different StringSession
formats. Stored Telethon sessions are converted on the fly so nobody has to log
in again.
"""
from __future__ import annotations

import base64
import struct

PYROGRAM_FORMAT = ">BI?256sQ?"          # dc_id, api_id, test_mode, auth_key, user_id, is_bot
PYROGRAM_SIZE = struct.calcsize(PYROGRAM_FORMAT)


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def parse_telethon(value: str):
    """Return (dc_id, auth_key) from a Telethon StringSession or None."""
    value = (value or "").strip()
    if len(value) < 300 or value[0] != "1":
        return None
    try:
        raw = _b64decode(value[1:])
    except Exception:
        return None
    for ip_len in (4, 16):
        fmt = f">B{ip_len}sH256s"
        if len(raw) == struct.calcsize(fmt):
            dc_id, _ip, _port, key = struct.unpack(fmt, raw)
            return dc_id, key
    return None


def parse_pyrogram(value: str):
    """Return (dc_id, api_id, test_mode, auth_key, user_id, is_bot) or None."""
    value = (value or "").strip()
    try:
        raw = _b64decode(value)
    except Exception:
        return None
    if len(raw) != PYROGRAM_SIZE:
        return None
    return struct.unpack(PYROGRAM_FORMAT, raw)


def build_pyrogram(dc_id: int, api_id: int, auth_key: bytes, user_id: int = 0,
                   is_bot: bool = False, test_mode: bool = False) -> str:
    packed = struct.pack(PYROGRAM_FORMAT, dc_id, int(api_id), test_mode, auth_key, int(user_id), is_bot)
    return base64.urlsafe_b64encode(packed).decode().rstrip("=")


def to_pyrogram(value: str, api_id: int, is_bot: bool = False) -> str:
    """Accept a Pyrogram or Telethon session string and return a Pyrogram one.

    Telethon strings carry no user id; 0 is used and the runtime fixes it from
    get_me() right after connecting.
    """
    value = (value or "").strip()
    if parse_pyrogram(value):
        return value
    parsed = parse_telethon(value)
    if not parsed:
        raise ValueError("Unrecognized session string")
    dc_id, key = parsed
    return build_pyrogram(dc_id, api_id, key, 0, is_bot)


def is_valid(value: str) -> bool:
    return bool(parse_pyrogram(value) or parse_telethon(value))
