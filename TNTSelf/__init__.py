from TNTSelf.Clients import MultiClients
from TNTSelf.config import SESSIONS
from telethon import TelegramClient
from telethon.sessions import StringSession
from TNTSelf import config
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from logging import INFO, WARNING, getLogger, basicConfig, FileHandler, StreamHandler
from traceback import format_exc
import sys
import glob
import os

__version__ = "3.8.6"

if os.path.exists("TNT.log"):
    os.remove("TNT.log")

LOGS = getLogger("TNTSelf")
basicConfig(
    format="%(asctime)s | %(message)s",
    level=INFO,
    datefmt="%H:%M",
    handlers=[FileHandler("TNT.log"), StreamHandler()],
)

from telethon.network import MTProxy

PROXY = MTProxy(
    'tg.capycore.ru',
    443,
    '27ebe852539fb8ec5f327c73262bb721'
)

LOGS.info("• Login To Accounts ...")

client = MultiClients(sessions=SESSIONS, logger=LOGS, proxy=PROXY)

if not client.clients:
    LOGS.error("• Sorry, Nothing Account For Setup!")

LOGS.info("• Logins To Accounts Was Completed!")

LOGS.info("• Login To Bot ...")

client.bot = TelegramClient(
    session=StringSession(config.BOT_SESSION),
    api_id=config.APIID,
    api_hash=config.APIHASH,
    proxy=PROXY
).start()

LOGS.info("• Logins To Bot Was Completed!")

client.scheduler = AsyncIOScheduler(event_loop=client.bot.loop)
getLogger("apscheduler").setLevel(WARNING)
client.ADMINS = config.ADMINS
client.BACKFILES = config.BACKFILES
client.LOGS = LOGS
client.PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
client.PLUGINS += sorted(glob.glob(f"TNTSelf/plugins/games/*.py"))
client.bot.PLUGINS = sorted(glob.glob(f"TNTSelf/bot/*.py"))
client.__version__ = __version__
