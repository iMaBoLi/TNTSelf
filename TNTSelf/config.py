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
        return value if isinstance(value, dict) else default
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{name} must contain valid JSON") from exc

SESDIR = Path(os.getenv("SESSIONS_FILE", str(BASE_DIR / "config.json")))
SESSIONS = _json_env("SESSIONS_JSON", {})
if not SESSIONS and SESDIR.is_file():
    try:
        loaded = json.loads(SESDIR.read_text(encoding="utf-8"))
        SESSIONS = loaded if isinstance(loaded, dict) else {}
    except (json.JSONDecodeError, OSError):
        SESSIONS = {}

APIID = int(os.getenv("API_ID", "0"))
APIHASH = os.getenv("API_HASH", "")
BOT_SESSION = os.getenv("BOT_SESSION", "")
if not APIID or not APIHASH or not BOT_SESSION:
    raise RuntimeError("Set API_ID, API_HASH and BOT_SESSION in the environment")

REDIS_URL = os.getenv("REDIS_URL", "")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASS = os.getenv("REDIS_PASS", "")

def _int_list(value, default):
    if not value:
        return default
    return [int(item.strip()) for item in value.split(",") if item.strip()]

ADMINS = _int_list(os.getenv("ADMINS"), [7674936166, 7784093730, 6565468407])
CHANNELS = [item.strip() for item in os.getenv("CHANNELS", "TNT_Self").split(",") if item.strip()]
REALM = int(os.getenv("REALM", "-1002491513844"))
BACKFILES = int(os.getenv("BACKFILES", "-1002856293033"))
MAX_SIZE = int(os.getenv("MAX_SIZE", str(1000 * 1048576)))
MAINPATH = os.getenv("MAINPATH", "downloads/")
