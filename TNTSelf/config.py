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

BOT_SESSION = "1BJWap1sBu2L8WUUzR22qKf2959mwdiMuvriqn1tnhw6ncYgX0PiTSbFJc8EWySMU64gZp8KvMHO1hsGw-fjJ-W75eNrM-x7d4hpidGyIHpnHurx3LSpfMc9yRgzG2PpluOGDiNEiob_gZbzrGc7fJ0DnxiIL-YeznF0d96ML8cvR8podphdZwvfvRlV_hN3PskmQrbLfI_uvDxt2KqhnfgrC-m8z97Y7xQAu_6vQq4tjRYSGNEmNsC11Hfzzn4Baa_OfRitT5pBRVeiv4qG2gF9kHMteKUBcljX6MS-IMDVd1nOfWqmf3f9jf8TvxXnp2plW3aMnm8f611sS7KvYrWKL29aSFDs="

REDIS_URL = "redis-11365.c226.eu-west-1-3.ec2.cloud.redislabs.com"
REDIS_PORT = "11365"
REDIS_PASS = "BCPyPV5jsoc2ByBJ01FwBLf74CVbnEHp"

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
