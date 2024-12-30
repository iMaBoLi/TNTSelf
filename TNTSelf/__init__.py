from TNTSelf.Clients import MultiClients
from TNTSelf.config import SESSIONS
from telethon import TelegramClient
from telethon.sessions import StringSession
from logging import INFO, getLogger, basicConfig, FileHandler, StreamHandler
from traceback import format_exc
import time
import sys
import glob
import os

__version__ = "3.10.6"

if os.path.exists("TNT.log"):
    os.remove("TNT.log")

LOGS = getLogger("TNTSelf")
basicConfig(
    format="%(asctime)s | %(message)s",
    level=INFO,
    datefmt="%H:%M",
    handlers=[FileHandler("TNT.log"), StreamHandler()],
)

LOGS.info("• Login To Accounts ...")

client = MultiClients(sessions=SESSIONS, logger=LOGS)
if not client.clients:
    LOGS.error("• Sorry, Nothing Account For Setup!")
    sys.exit()

LOGS.info("• Logins To Accounts Was Completed!")

LOGS.info("• Login To Bot ...")

BOT_APIID = 22881256
BOT_APIHASH = "11c05c7c8eec71bb2c940571dca3cc95"
BOT_SESSION = "1BJWap1sBuxP2r0SM2jDNr8YPpRq9HseMFKYxNiSj3jH4wJvp31hvE8rAdDOqHqhll10aXDwW6DS1bb-HUpIpcygZ4F7oByMBp7-E_Mvr_7zxvIwCuThILiT_4UbMT7uigJ4tvNwRJHlV9P-bflH2ST93meIzuwx61dGB18Ls9tIUyo-coaKbN0KuXexJLUUHWqLcCSEeKry990kKVDsgrg65ic_wZnL53sjswlXVRXdsz5__8IUCytV0uotNCcqdPDVPFBDDkymjhCOiC5G1XDgD55Mu8OxqOkVWB9LAk_MlciRpjPQe-B2BEsskiFuDyspuGlzx68QG-9EK95NIyGMZRK1FEUQ="
client.bot = TelegramClient(
    session=StringSession(BOT_SESSION),
    api_id=BOT_APIID,
    api_hash=BOT_APIHASH,
).start()

LOGS.info("• Logins To Bot Was Completed!")

client.LOGS = LOGS
client.PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
client.__version__ = __version__
client.START_TIME = time.time()
