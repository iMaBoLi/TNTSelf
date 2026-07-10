import json
from pathlib import Path

CONFIG_FILE = Path("../config.json")

if not CONFIG_FILE.exists():
    CONFIG_FILE.write_text("{}", encoding="utf-8")

try:
    SESSIONS = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
except (json.JSONDecodeError, OSError):
    SESSIONS = {}

API_ID = 22881256
API_HASH = "11c05c7c8eec71bb2c940571dca3cc95"

BOT_SESSION =  "1BJWap1sBuz1CJeoursFEJxlXBWgriTkAQAkrmiCsPxdmVoRDtfTZbcKPGY7f-Z0hrfndbC_66SqlLXrIII3XoZJ_VUFhuvM3DDKCodhjodzvn3Rsk5AP53ma9zoRZkKxHvbotk0Qvg9G-wafJiUFp8Is1V6kruPSDhhItmrPJh9wlKkcvgq0cuJoW83S8UwKK_tW_hvqlO9Z28jLpzXwtMqd2qySifG1MW3gcLNsCWBNeFdPL4RCz3tKzwHWeQ7yb_-ydjtrfZDqcsmenCxl_NqgJphxaJzMnq_GVR4-Y6VXcZj1zCPIk6k1RnBD4VGAp7RSCPHqf6PKcZ6-bnVOOLhQr0dVTGQ="

REDIS_HOST = "redis-11365.c226.eu-west-1-3.ec2.cloud.redislabs.com"
REDIS_PORT = 11365
REDIS_PASSWORD = "BCPyPV5jsoc2ByBJ01FwBLf74CVbnEHp"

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

MAX_SIZE = 1000 * 1024 * 1024  # 1000 MB
DOWNLOAD_PATH = Path("downloads")