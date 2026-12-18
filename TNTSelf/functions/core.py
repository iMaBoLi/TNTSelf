from TNTSelf import client
from pyrogram import enums
from pyrogram.types import Message
import asyncio
import re
import random
import time
import os
import shutil


def getstrings(STRINGS, user_id=None):
    localized = STRINGS
    def replace_marker(value):
        if isinstance(value, str):
            return value.replace("{STR}", client.STR)
        if isinstance(value, dict):
            return {key: replace_marker(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace_marker(item) for item in value]
        return value
    return replace_marker(localized)


def checkCmd(text):
    if not text:
        return None
    for command in client.COMMANDS:
        try:
            if re.search(command, text):
                return command
        except re.error:
            client.LOGS.warning("Invalid command regex configured: %r", command)
    return None


def create_font(newtime, timefont):
    newtime = str(newtime)
    fonts_map = client.functions.FONTS
    if str(timefont) == "random2":
        available = [key for key in fonts_map if key not in (0,)]
        output = []
        for char in newtime:
            if char.isdigit() and available:
                selected = random.choice(available)
                available.remove(selected)
                output.append(fonts_map[selected].split(",")[int(char)])
            else:
                output.append(char)
        return "".join(output)
    if str(timefont) == "random":
        timefont = random.choice(list(fonts_map))
    try:
        digits = fonts_map[int(timefont)].split(",")
    except (KeyError, ValueError, TypeError):
        return newtime
    return "".join(digits[int(char)] if char.isdigit() else char for char in newtime)


SPAMS = {}


def checkSpam(event, bantime=30, maxbans=3, maxtime=3, maxmsg=6, block=False):
    mode = event.client.DB.get_key("ANTI_SPAM") or "ON"
    if mode == "OFF" or not getattr(event, "sender_id", None):
        return False

    now = int(time.time())
    user_id = event.sender_id
    state = SPAMS.setdefault(user_id, {
        "window_start": now, "messages": 0, "banned_until": 0, "bancount": 0
    })
    if state["banned_until"] > now:
        return True
    if now - state["window_start"] >= maxtime:
        state["window_start"] = now
        state["messages"] = 0

    state["messages"] += 1
    if state["messages"] < maxmsg:
        return False

    state["banned_until"] = now + bantime
    state["messages"] = 0
    state["bancount"] += 1
    if state["bancount"] >= maxbans:
        if block:
            asyncio.get_running_loop().create_task(event.client.block_user(user_id))
        else:
            blacklist = event.client.DB.get_key("BLACK_LIST") or []
            if user_id not in blacklist:
                blacklist.append(user_id)
                event.client.DB.set_key("BLACK_LIST", blacklist)
        state["bancount"] = 0
    return True


setattr(Message, "checkSpam", checkSpam)


def checkReply(event, medias=None):
    medias = medias or []
    if not getattr(event, "is_reply", False):
        return client.STRINGS["reply"].format("A Message")
    if not medias:
        return None

    reply = getattr(event, "reply_message", None)
    mediatype = client.functions.mediatype(reply)
    if mediatype in medias:
        return None
    if mediatype:
        for expected in medias:
            if expected in ("File", "Photo", "Video") and mediatype.endswith(expected):
                return None
    return client.STRINGS["reply"].format(" Or ".join(medias))


setattr(Message, "checkReply", checkReply)


async def checkAdmin(event, chat_id=None, chat=None, change_info=False, ban_users=False,
                     invite_users=False, add_admins=False, pin_messages=False,
                     delete_messages=False, edit_messages=False):
    chat_id = chat_id or getattr(chat, "id", None) or event.chat_id
    try:
        member = await event.client.get_chat_member(chat_id, "me")
    except Exception:
        return False
    if member.status == enums.ChatMemberStatus.OWNER:
        return True
    if member.status != enums.ChatMemberStatus.ADMINISTRATOR:
        return False
    privileges = member.privileges
    requested = {
        "can_change_info": change_info,
        "can_restrict_members": ban_users,
        "can_invite_users": invite_users,
        "can_promote_members": add_admins,
        "can_pin_messages": pin_messages,
        "can_delete_messages": delete_messages,
        "can_edit_messages": edit_messages,
    }
    for permission, required in requested.items():
        if required and not getattr(privileges, permission, False):
            return False
    return True


setattr(Message, "checkAdmin", checkAdmin)
