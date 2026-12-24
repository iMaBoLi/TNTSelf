import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _json_env(name, default):
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{name} Must Contain Valid JSON") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"{name} Must Be A JSON Object")
    return value


SESDIR = Path(os.getenv("SESSIONS_FILE", str(BASE_DIR / "config.json")))
SESSIONS = _json_env("SESSIONS_JSON", {})
if not SESSIONS and SESDIR.is_file():
    try:
        loaded = json.loads(SESDIR.read_text(encoding="utf-8"))
        SESSIONS = loaded if isinstance(loaded, dict) else {}
    except (json.JSONDecodeError, OSError):
        SESSIONS = {}

def _int_env(name, default):
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} Must Be An Integer") from exc


APIID = _int_env("API_ID", 0)
APIHASH = os.getenv("API_HASH", "")
BOT_SESSION = os.getenv("BOT_SESSION", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

def validate():
    missing = [name for name, value in (("API_ID", APIID), ("API_HASH", APIHASH)) if not value]
    if not (BOT_TOKEN or BOT_SESSION):
        missing.append("BOT_TOKEN (or BOT_SESSION)")
    if missing:
        raise RuntimeError("Missing Required Environment Variables: " + ", ".join(missing))


def _int_list(value, default):
    if not value:
        return default
    try:
        return [int(item.strip()) for item in value.split(",") if item.strip()]
    except ValueError as exc:
        raise RuntimeError("ADMINS Must Be Comma-separated Integers") from exc


ADMINS = _int_list(os.getenv("ADMINS"), [7674936166, 7784093730, 6565468407])
CHANNELS = [item.strip() for item in os.getenv("CHANNELS", "TNT_Self").split(",") if item.strip()]
REALM = _int_env("REALM", -1002491513844)
LOG_GROUP_ID = _int_env("LOG_GROUP_ID", REALM)
BACKFILES = _int_env("BACKFILES", -1002856293033)
MAX_SIZE = _int_env("MAX_SIZE", 1000 * 1048576)
MAINPATH = os.getenv("MAINPATH", "downloads/")
# FloodWait answers up to this many seconds are waited out and retried automatically by the client.
FLOOD_SLEEP_THRESHOLD = int(os.getenv("FLOOD_SLEEP_THRESHOLD", "120"))
DB_SSLMODE = os.getenv("DB_SSLMODE", "require")
