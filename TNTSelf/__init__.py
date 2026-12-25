import asyncio
import glob
import logging
import os

# uvloop must be the event loop policy before any library creates a loop, so every
# loop of the project (the main one and those in worker threads) is a uvloop loop.
try:
    import uvloop
except ImportError:  # not available on Windows
    uvloop = None
else:
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
# The main loop exists before the libraries are imported: Python 3.14+ no longer
# creates one on demand in asyncio.get_event_loop().
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
from pathlib import Path
from logging.handlers import RotatingFileHandler

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pyrogram import Client, enums

from TNTSelf import config, compat  # noqa: F401  (compat installs the Kurigram helpers)
from TNTSelf import conversation
from TNTSelf.Clients import MultiClients
from TNTSelf.migrated import MIGRATED_PLUGINS
from TNTSelf.sessions import to_pyrogram

_VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"
try:
    __version__ = _VERSION_FILE.read_text(encoding="utf-8").strip()
except OSError:
    __version__ = (os.getenv("TNTSELF_VERSION") or "3.10.1").strip()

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

LOGS.info("Event loop: %s", "uvloop" if uvloop else "asyncio")

config.validate()

client = MultiClients(sessions=config.SESSIONS, logger=LOGS, loop=loop)
_bot_options = dict(
    api_id=config.APIID,
    api_hash=config.APIHASH,
    in_memory=True,
    parse_mode=enums.ParseMode.MARKDOWN,
    workers=64,   # prompts keep a worker busy while they wait for an answer
    skip_updates=True,
    sleep_threshold=config.FLOOD_SLEEP_THRESHOLD,
)
if config.BOT_TOKEN:
    client.bot = Client("tntbot", bot_token=config.BOT_TOKEN, **_bot_options)
else:
    client.bot = Client(
        "tntbot", session_string=to_pyrogram(config.BOT_SESSION, config.APIID, is_bot=True), **_bot_options
    )
conversation.install(client.bot)

client.LOOP = loop
client.scheduler = AsyncIOScheduler(event_loop=loop, timezone="Asia/Tehran")
logging.getLogger("apscheduler").setLevel(logging.WARNING)
client.ADMINS = config.ADMINS
client.BACKFILES = config.BACKFILES
client.REALM = config.REALM
client.LOGS = LOGS
def _plugin_path(name):
    for sub in ("", "games/", "ai/", "llm/"):
        if os.path.exists(f"TNTSelf/plugins/{sub}{name}.py"):
            return f"TNTSelf/plugins/{sub}{name}.py"
    return f"TNTSelf/plugins/{name}.py"


client.PLUGINS = [_plugin_path(name) for name in MIGRATED_PLUGINS]
client.bot.PLUGINS = sorted(glob.glob("TNTSelf/bot/*.py"))
client.__version__ = __version__
