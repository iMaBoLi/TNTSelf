from TNTSelf import client, config
from TNTSelf.events.Command import Command
from TNTSelf.events.Callback import Callback
from TNTSelf.events.Inline import Inline
from TNTSelf.events.BotCommand import BotCommand
from TNTSelf.functions.database import *
from TNTSelf.functions.helper import *
from TNTSelf.functions.utils import *
from TNTSelf.functions.core import *
from TNTSelf.functions.tools import *
from TNTSelf.functions.youtube import *
from TNTSelf.functions.strings import *
from TNTSelf.functions.data import *
from TNTSelf.functions.collage import *
import os
import time
import jdatetime
import random
from pathlib import Path
from telethon.extensions.markdown import DEFAULT_DELIMITERS
from telethon.tl.types import MessageEntityUnderline, MessageEntityBlockquote, MessageEntitySpoiler


_USER_AGENTS = None


def add_vars():
    global _USER_AGENTS
    client.DB = DATABASE(0)
    client.REALM = config.REALM
    client.STRINGS = STRINGS
    client.getstrings = getstrings
    client.HELP = {}
    client.COMMANDS = {}
    client.MAX_SIZE = config.MAX_SIZE
    client.START_TIME = time.time()
    client.MAINPATH = config.MAINPATH
    Path(config.MAINPATH).mkdir(parents=True, exist_ok=True)

    client.CMD = "."
    client.STR = "֍"
    client.Command = Command
    client.Callback = Callback
    client.Inline = Inline
    client.BotCommand = BotCommand

    agents_path = Path(__file__).with_name("UserAgents.txt")
    try:
        _USER_AGENTS = [
            line.strip() for line in agents_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except OSError:
        _USER_AGENTS = []

    def UAGS():
        return random.choice(_USER_AGENTS) if _USER_AGENTS else "Mozilla/5.0"

    client.UAGS = UAGS

    os.environ["TZ"] = "Asia/Tehran"
    if hasattr(time, "tzset"):
        time.tzset()
    jdatetime.set_locale("fa_IR")

    DEFAULT_DELIMITERS["///"] = MessageEntityUnderline
    DEFAULT_DELIMITERS["%%"] = MessageEntityBlockquote
    DEFAULT_DELIMITERS["||"] = MessageEntitySpoiler
