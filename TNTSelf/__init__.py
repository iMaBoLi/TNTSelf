import asyncio
import glob
import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telethon import TelegramClient
from telethon.sessions import StringSession

from TNTSelf import config
from TNTSelf.Clients import MultiClients

_VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"
try:
    __version__ = _VERSION_FILE.read_text(encoding="utf-8").strip()
except OSError:
    __version__ = (os.getenv("TNTSELF_VERSION") or "1.13.1").strip()

LOGS = logging.getLogger("TNTSelf")
LOGS.setLevel(logging.INFO)
LOGS.propagate = False
if not LOGS.handlers:
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    file_handler = RotatingFileHandler("TNT.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    stream_handler = logging.StreamHandler()
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)
    LOGS.addHandler(file_handler)
    LOGS.addHandler(stream_handler)

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

config.validate()

client = MultiClients(sessions=config.SESSIONS, logger=LOGS, loop=loop)
client.bot = TelegramClient(
    StringSession(config.BOT_SESSION),
    config.APIID,
    config.APIHASH,
    loop=loop,
)

client.LOOP = loop
client.scheduler = AsyncIOScheduler(event_loop=loop, timezone="Asia/Tehran")
logging.getLogger("apscheduler").setLevel(logging.WARNING)
client.ADMINS = config.ADMINS
client.BACKFILES = config.BACKFILES
client.REALM = config.REALM
client.LOGS = LOGS
client.PLUGINS = sorted(glob.glob("TNTSelf/plugins/*.py"))
client.PLUGINS += sorted(glob.glob("TNTSelf/plugins/games/*.py"))
client.bot.PLUGINS = sorted(glob.glob("TNTSelf/bot/*.py"))
client.__version__ = __version__
