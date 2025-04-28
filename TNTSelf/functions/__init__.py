from TNTSelf import client
from TNTSelf import config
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
import os
import time
import jdatetime
import random
from telethon.extensions.markdown import DEFAULT_DELIMITERS
from telethon.tl.types import MessageEntityUnderline
from telethon.tl.types import MessageEntityBlockquote
from telethon.tl.types import MessageEntitySpoiler

def add_vars():
    setattr(client, "DB", DATABASE(0))
    setattr(client, "REALM", config.REALM)
    setattr(client, "STRINGS", STRINGS)
    setattr(client, "getstrings", getstrings)
    setattr(client, "HELP", {})
    setattr(client, "COMMANDS", {})
    setattr(client, "MAX_SIZE", config.MAX_SIZE)

    setattr(client, "MAINPATH", config.MAINPATH)
    if not os.path.exists(config.MAINPATH):
        os.mkdir(config.MAINPATH)

    setattr(client, "CMD", ".")
    setattr(client, "STR", "֍")
    
    FFMPEG = f"/home/uxxphnao/ffmpeg/bin/ffmpeg"
    FFPROBE = f"/home/uxxphnao/ffmpeg/bin/ffprobe"
    FFPLAY = f"/home/uxxphnao/ffmpeg/bin/ffplay"
    setattr(client, "FFMPEG", FFMPEG)
    setattr(client, "FFPROBE", FFPROBE)
    setattr(client, "FFPLAY", FFPLAY)
    
    setattr(client, "Command", Command)
    setattr(client, "Callback", Callback)
    setattr(client, "Inline", Inline)
    setattr(client, "BotCommand", BotCommand)
    def UAGS():
        UAGS = open("TNTSelf/functions/UserAgents.txt", "r").readlines()
        UAG = random.choice(UAGS)
        UAG = UAG.replace("\n", "")
        return UAG
    setattr(client, "UAGS", UAGS)

    os.environ["TZ"] = "Asia/Tehran"
    time.tzset()
    jdatetime.set_locale("fa_IR")
    
    DEFAULT_DELIMITERS["///"] = MessageEntityUnderline
    DEFAULT_DELIMITERS["%%"] = MessageEntityBlockquote
    DEFAULT_DELIMITERS["||"] = MessageEntitySpoiler
