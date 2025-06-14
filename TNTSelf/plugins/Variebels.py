from TNTSelf import client
from telethon import functions, types
from datetime import datetime
from jdatetime import datetime as jdatetime
import random
import re

VARIEBELS = {
    "TIME": "Use For Replace With Time String ( Ex: 23:59 )",
    "DATE": "Use For Replace With Date String ( Ex: 2222/22/22 )",
    "DAY": "Use For Replace With Day Name",
    "MONTH": "Use For Replace With Month Name",
    "PART": "Use For Replace With Day Part",
    "HEART": "Use For Replace With Random Heart ( Ex: ❤️ )",
    "RANDOM{ITEMS}": "Use For Replace With Random Item From Items",
    "RANDNUM{FNum-SNum}": "Use For Replace With Random Numbers From Ranges",
    "FULLNAME": "Use For Replace With First Name Of User",
    "MENTION": "Use For Replace With Mention Of User",
    "USERNAME": "Use For Replace With Username Of User",
    "CHATTITLE": "Use For Replace With Chat Title",
    "CHATMEN": "Use For Replace With Mention Of Chat",
    "CHATUSERNAME": "Use For Replace With Chat Username",
    "USERSCOUNT": "Use For Replace With Chat Members Count",
    "WARNS": "Use For Replace With User Warns ( Only For : - AntiSpam Pv - )",
}

for Var in VARIEBELS:
    __INFO__ = {
        "Help": "The Variebel For Use In Messages And Other!",
        "Commands": {
            Var: {
                "Help": VARIEBELS[Var],
            },
        },
    }
    client.HELP.update({Var: __INFO__})

from datetime import datetime

def get_day_part():
    h, m = datetime.now().hour, datetime.now().minute
    t = h * 60 + m
    for start, end, en in [
        (300, 720, "Morning"),
        (720, 900, "Noon"),
        (900, 1110, "AfterNoon"),
        (1110, 1260, "Evening"),
        (1260, 1440, "Night"),
        (0, 300, "MidNight")
    ]:
        if start <= t < end:
            return en
    return "Day"

async def add_items(text, time=False, font=None, event=None, user=None, chat=None):
    VARS = {}
    NEWTEXT = text
    if time:
        dtime = datetime.now()
        jtime = jdatetime.now()
        TIMEVARS = {
            "TIME": dtime.strftime("%H:%M"),
            "DATE": jtime.strftime("%Y") + "/" + jtime.strftime("%m") + "/" + jtime.strftime("%d"),
            "DAY": jtime.strftime("%A"),
            "MONTH": jtime.strftime("%B"),
            "PART": get_day_part(),
            "HEART": random.choice(client.functions.HEARTS),
        }
        if "RANDOM" in text:
            search = re.search("RANDOM\\{(.*)\\}", text)
            try:
                items = search.group(1).split(",")
                TIMEVARS[search.group(0)] = random.choice(items)
            except:
                pass
        if "RANDNUM" in text:
            search = re.search("RANDNUM\\{(\\d*)\\-(\\d*)\\}", text)
            try:
                firstnum = int(search.group(1))
                secondnum = int(search.group(2))
                TIMEVARS[search.group(0)] = str(random.randint(firstnum, secondnum))
            except:
                pass
        if font:
            for tvar in TIMEVARS:
                TIMEVARS[tvar] = client.functions.create_font(TIMEVARS[tvar], font)
        VARS.update(TIMEVARS)
    if user:
        USERVARS = {
            "FULLNAME": (f"{user.first_name} {user.last_name}" if user.last_name else user.first_name),
            "MENTION": client.functions.mention(user),
            "USERNAME": (f"@{user.username}" if user.username else "---"),
        }
        VARS.update(USERVARS)
    if chat and event:
        if isinstance(chat, types.Channel):
            info = await event.client(functions.channels.GetFullChannelRequest(chat.id))
        else:
            info = await event.client(functions.messages.GetFullChatRequest(chat.id))
        fullinfo = info.full_chat
        CHATVARS = {
            "CHATTITLE": chat.title,
            "CHATMEN": client.functions.mention(chat),
            "CHATUSERNAME": (f"@{chat.username}" if chat.username else "---"),
            "USERSCOUNT": getattr(fullinfo, "participants_count", None) or "---",
        }
        VARS.update(CHATVARS)
    if VARS:
        for var in VARS:
            NEWTEXT = NEWTEXT.replace(str(var), str(VARS[var]))
    return NEWTEXT