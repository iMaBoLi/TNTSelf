from TNTSelf import client
from telethon import events, types
from traceback import format_exc
from datetime import datetime
import re

def getCommand(event, text):
    for command in event.client.COMMANDS:
        search = re.search(command, text)
        if search:
            return command
    return False

def Command(
    command=None,
    custom=False,
    onlysudo=True,
    onlyadmins=False,
    allowedits=True,
    active=True,
    userid=False,
    chatid=False,
    checkCmd=False,
    limitCmd=0,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            try:
                if onlyadmins and event.sender_id not in client.ADMINS: return
                if active:
                    selfall = event.client.DB.get_key("SELFALL") or "ON"
                    selfchats = event.client.DB.get_key("SELFCHATS") or []
                    if selfall == "OFF" or event.chat_id in selfchats: return
                event.is_sudo = True if event.sender_id == event.client.me.id else False
                event.is_ch = True if event.is_channel and not event.is_group else False
                if onlysudo and not (event.is_sudo or event.out): return
                event.reply_message = await event.get_reply_message()
                event.is_bot = event.sender.bot if isinstance(event.sender, types.User) else False
                event.userid = await client.functions.getuserid(event) if userid else 0
                event.chatid = await client.functions.getchatid(event) if chatid else 0
                getCmd = getCommand(event, event.text)
                if limitCmd:
                    last = event.client.COMMANDS[getCmd]["last"]
                    nowtime = datetime.now()
                    if last and last + limitCmd <= nowtime:
                        waittime = nowtime - (last + limitCmd)
                        waittime = client.functions.convert_time(waittime)
                        return await event.edit(client.STRINGS["limitcommand"].format(waittime))
                    else:
                        event.client.COMMANDS[getCmd]["last"] = datetime.now()
                newcmd = {
                    getCmd: {
                        "command": event.client.COMMANDS[getCmd]["command"],
                        "count": event.client.COMMANDS[getCmd]["command"] + 1,
                        "last": datetime.now(),
                    }
                }
                event.client.COMMANDS.update(newcmd)
                if checkCmd and event.text and getCmd: return
                blacks = event.client.DB.get_key("BLACK_LIST") or []
                event.is_black = True if event.sender_id in blacks else False
                whites = event.client.DB.get_key("WHITE_LIST") or []
                event.is_white = True if event.sender_id in whites else False
                if not event.is_sudo and event.is_black: return
                if event.via_bot_id: return
                await func(event)
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        for sinclient in client.clients:
            sinclient = client.clients[sinclient]
            pattern = None
            if command:
                if not custom:
                    CMD = sinclient.CMD
                    pattern = f"(?i)^\\{CMD}{command}" if (userid or chatid) else f"(?i)^\\{CMD}{command}$"
                else:
                    pattern = command
            if pattern and pattern not in sinclient.COMMANDS:
                newcmd = {
                    pattern: {
                        "command": command,
                        "count": 0,
                        "last": 0,
                    }
                }
                sinclient.COMMANDS.update(newcmd)
            sinclient.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
            if allowedits:
                sinclient.add_event_handler(wrapper, events.MessageEdited(pattern=pattern, **kwargs))
        return wrapper
    return decorator