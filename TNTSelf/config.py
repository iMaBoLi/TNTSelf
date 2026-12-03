import json
from pathlib import Path

SESDIR = Path("../config.json")

if not SESDIR.exists():
    SESDIR.write_text("{}", encoding="utf-8")

try:
    SESSIONS = json.loads(SESDIR.read_text(encoding="utf-8"))
except (json.JSONDecodeError, OSError):
    SESSIONS = {}

APIID = 22881256
APIHASH = "11c05c7c8eec71bb2c940571dca3cc95"

BOT_SESSION = "1BJWap1sBu59r6Wu3a29i9GnGGBAn4p8YCSgTIZJdfvY1jEHdv1hBpgkd7revWPuvB72XWF-GNKgKqbh4eFmVb42Nbq6b478GRoc_AZqNoOBKSQyz4NTirEpUXI5OoJCMneGV7amJv7VkRwvLKQUl9XZrSGO9ADsQe8SONFBE5hsWiQIO0CBvo6QZf9KDqMXK82-TxQCIq5N3h-bWZOpw-CJPh2KZn_W9YksDPJ0ZwUSdVktFS4i7bcE-ADb4LXwF8TxSsMIY0O5qLlt0ZiJsjKoJXSS45VQnNleqyuhCxPmYO8Lo5BLNDsKBeB51St3ixExnHBBQARDu2fI5iI3qgQ7LHwFucdw="

REDIS_URL = "redis://default:FXNBXYqmYzIiwKJJBZzPdHIbopasVixs@redis.railway.internal"
REDIS_PORT = "6379"
REDIS_PASS = "FXNBXYqmYzIiwKJJBZzPdHIbopasVixs"

ADMINS = [
    7674936166,
    7784093730,
    6565468407,
]

CHANNELS = [
    "TNT_Self",
]

REALM = -1002491513844
BACKFILES = -1002856293033

MAX_SIZE = 1000 * 1048576

MAINPATH = "downloads/"
