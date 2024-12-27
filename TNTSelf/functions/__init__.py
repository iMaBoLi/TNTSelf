from TNTSelf import client
from TNTSelf.events.Command import Command
from TNTSelf.events.Callback import Callback
from TNTSelf.events.Inline import Inline
from TNTSelf.functions.database import *
from TNTSelf.functions.helper import *
from TNTSelf.functions.utils import *
from TNTSelf.functions.core import *
from TNTSelf.functions.tools import *
from TNTSelf.functions.youtube import *
from TNTSelf.functions.strings import *
from TNTSelf.functions.data import *
import os
import time
import jdatetime
from telethon.extensions.markdown import DEFAULT_DELIMITERS
from telethon.tl.types import MessageEntityUnderline
from telethon.tl.types import MessageEntityBlockquote
from telethon.tl.types import MessageEntitySpoiler

def add_vars():
    setattr(client, "DB", DATABASE(0))
    setattr(client, "STRINGS", STRINGS)
    setattr(client, "getstrings", getstrings)
    setattr(client, "COMMANDS", [])
    setattr(client, "HELP", {})
    MAX_SIZE = 500 * 1048576
    setattr(client, "MAX_SIZE", MAX_SIZE)

    MAINPATH = "downloads/"
    if not os.path.exists(MAINPATH):
        os.mkdir(MAINPATH)
    setattr(client, "MAINPATH", MAINPATH)

    setattr(client, "CMD", ".")
    setattr(client, "STR", "֍")
    
    setattr(client, "Command", Command)
    setattr(client, "Callback", Callback)
    setattr(client, "Inline", Inline)

    os.environ["TZ"] = "Asia/Tehran"
    time.tzset()
    jdatetime.set_locale("fa_IR")
    
    DEFAULT_DELIMITERS["//"] = MessageEntityUnderline
    DEFAULT_DELIMITERS["%%"] = MessageEntityBlockquote
    DEFAULT_DELIMITERS["||"] = MessageEntitySpoiler