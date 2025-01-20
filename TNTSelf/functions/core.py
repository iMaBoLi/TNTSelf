from TNTSelf import client
from telethon import TelegramClient, functions
from telethon.types import Message
import re
import time
import os
import shutil

def getstrings(STRINGS):
    NEWSTR = {}
    for element in STRINGS:
        text = STRINGS[element]
        text = text.replace("{STR}", client.STR)
        NEWSTR.update({element: text})
    return NEWSTR
    
def GET_STRINGS(langcl, STRINGS):
    STRINGS = STRINGS[langcl.LANG]
    NEWSTR = {}
    for element in STRINGS:
        text = STRINGS[element]
        text = text.replace("{STR}", client.STR)
        NEWSTR[element] = text
    return NEWSTR

setattr(TelegramClient, "GET_STRINGS", GET_STRINGS)

def checkCmd(text):
    for command in client.COMMANDS:
        search = re.search(command, text)
        if search:
            return command
    return None

def create_font(newtime, timefont):
    newtime = str(newtime)
    if str(timefont) == "random2":
        for par in newtime:
            fonts = [1,3,4,5,6,7,8,9,10,11,12]
            rfont = random.choice(fonts)
            if par.isdigit():
                nfont = client.functions.FONTS[int(rfont)].split(",")[int(par)]
                newtime = newtime.replace(par, nfont)
            fonts.remove(rfont)
    else:
        if str(timefont) == "random":
            fonts = list(range(1, len(client.functions.FONTS)+2))
            timefont = random.choice(fonts)
        for par in newtime:
            if par.isdigit():
                nfont = client.functions.FONTS[int(timefont)].split(",")[int(par)]
                newtime = newtime.replace(par, nfont)
    return newtime

SPAMS = {}
def checkSpam(event, bantime=30, maxbans=3, maxtime=3, maxmsg=6, block=False):
    antimode = event.client.DB.get_key("ANTI_SPAM") or "ON"
    if antimode == "OFF":
        return False
    if event.sender_id not in SPAMS:
        SPAMS[event.sender_id] = {"next_time": int(time.time()) + maxtime, "messages": 0, "banned": 0, "bancount": 0}
        uspam = SPAMS[event.sender_id]
    else:
        uspam = SPAMS[event.sender_id]
        uspam["messages"] += 1
    if uspam["banned"] >= int(time.time()):
        return True
    else:
        if uspam["next_time"] >= int(time.time()):
            if uspam["messages"] >= maxmsg:
                SPAMS[event.sender_id]["banned"] = int(time.time()) + bantime
                SPAMS[event.sender_id]["bancount"] += 1
                if SPAMS[event.sender_id]["bancount"] >= maxbans:
                    if block:
                        event.client.loop.create_task(event.client(functions.contacts.BlockRequest(event.sender_id)))
                    else:
                        blacks = event.client.DB.get_key("BLACK_LIST") or []
                        blacks.append(event.sender_id)
                        event.client.DB.set_key("BLACK_LIST", blacks)
                    SPAMS[event.sender_id]["bancount"] = 0
                return True
        else:
            SPAMS[event.sender_id]["messages"] = 0
            SPAMS[event.sender_id]["next_time"] = int(time.time()) + maxtime
            return False

setattr(Message, "checkSpam", checkSpam)

def checkReply(event, medias=[]):
    message = None
    mediatype = client.functions.mediatype(event.reply_message)
    if event.is_reply:
        if not medias:
            return message
        if mediatype not in medias:
            if "File" in medias and mediatype and mediatype.endswith("File"):
                return message
            elif "Photo" in medias and mediatype and mediatype.endswith("Photo"):
                return message
            elif "Video" in medias and mediatype and mediatype.endswith("Video"):
                return message
            message = ""
            for media in medias:
                message += media + " Or "
            message = message[:-4]
            message = client.STRINGS["reply"].format(message)
    else:
        message = "A Message"
        message = client.STRINGS["reply"].format(message)
    return message

setattr(Message, "checkReply", checkReply)

async def checkAdmin(event, chat_id=None, change_info=False, ban_users=False, invite_users=False, add_admins=False, pin_messages=False, delete_messages=False, edit_messages=False):
    if not chat_id:
        chat_id = event.chat_id
    try:
        permissions = await event.client.get_permissions(chat_id, "me")
    except:
        return False
    if permissions.is_creator:
        return True
    if permissions.is_admin:
        if change_info:
            return permissions.change_info
        if ban_users:
            return permissions.ban_users
        if invite_users:
            return permissions.invite_users
        if add_admins:
            return permissions.add_admins
        if pin_messages:
            return permissions.pin_messages
        if delete_messages:
            return permissions.delete_messages
        if edit_messages:
            return permissions.edit_messages
        return True
    return False

setattr(Message, "checkAdmin", checkAdmin)