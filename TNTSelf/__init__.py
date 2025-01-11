from TNTSelf.Clients import MultiClients
from TNTSelf.config import SESSIONS
from telethon import TelegramClient
from telethon.sessions import StringSession
from TNTSelf import config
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

client.bot = TelegramClient(
    session=StringSession(config.BOT_SESSION),
    api_id=config.BOT_APIID,
    api_hash=config.BOT_APIHASH,
).start()

LOGS.info("• Logins To Bot Was Completed!")

client.ADMINS = config.ADMINS
client.LOGS = LOGS
client.PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
client.bot.PLUGINS = sorted(glob.glob(f"TNTSelf/bot/*.py"))
client.__version__ = __version__
client.START_TIME = time.time()
