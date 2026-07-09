import os
import json
from typing import List, Dict

SESSION_FILE = "../config.json"
MAINPATH = "downloads/"

class Config:
    API_ID = 22881256
    API_HASH = "11c05c7c8eec71bb2c940571dca3cc95"
    BOT_SESSION = "1BJWap1sBuz1CJeoursFEJxlXBWgriTkAQAkrmiCsPxdmVoRDtfTZbcKPGY7f-Z0hrfndbC_66SqlLXrIII3XoZJ_VUFhuvM3DDKCodhjodzvn3Rsk5AP53ma9zoRZkKxHvbotk0Qvg9G-wafJiUFp8Is1V6kruPSDhhItmrPJh9wlKkcvgq0cuJoW83S8UwKK_tW_hvqlO9Z28jLpzXwtMqd2qySifG1MW3gcLNsCWBNeFdPL4RCz3tKzwHWeQ7yb_-ydjtrfZDqcsmenCxl_NqgJphxaJzMnq_GVR4-Y6VXcZj1zCPIk6k1RnBD4VGAp7RSCPHqf6PKcZ6-bnVOOLhQr0dVTGQ="

    REDIS_URL = "redis-11365.c226.eu-west-1-3.ec2.cloud.redislabs.com"
    REDIS_PORT = "11365"
    REDIS_PASS = "BCPyPV5jsoc2ByBJ01FwBLf74CVbnEHp"

    ADMINS: List[int] = [7674936166, 7784093730, 6565468407]
    CHANNELS: List[str] = ["TNT_Self"]
    REALM = -1002491513844
    BACKFILES = -1002856293033

    MAX_SIZE = 1000 * 1048576

    @classmethod
    def load_sessions(cls) -> Dict[str, str]:
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        else:
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump({}, f)
            return {}

SESSIONS = Config.load_sessions()

APIID = Config.API_ID
APIHASH = Config.API_HASH
BOT_SESSION = Config.BOT_SESSION
REDIS_URL = Config.REDIS_URL
REDIS_PORT = Config.REDIS_PORT
REDIS_PASS = Config.REDIS_PASS
ADMINS = Config.ADMINS
CHANNELS = Config.CHANNELS
REALM = Config.REALM
BACKFILES = Config.BACKFILES
MAX_SIZE = Config.MAX_SIZE
MAINPATH = Config.MAINPATH