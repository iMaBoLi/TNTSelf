from TNTSelf import client
from telethon import events, types
from TNTSelf.functions.registry import REGISTRY
from traceback import format_exc
from collections import OrderedDict
import time
import re

MCIDS = OrderedDict()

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
    pattern = None
    if command:
        if not custom:
            CMD = client.CMD
            pattern = f"(?i)^\\{CMD}{command}" if (userid or chatid) else f"(?i)^\\{CMD}{command}$"
        else:
            pattern = command
    if pattern and pattern not in client.COMMANDS:
        newcmd = {
            pattern: {
                "command": command,
                "count": 0,
                "last": 0,
                }
            }
        client.COMMANDS.update(newcmd)
    def decorator(func):
        plugin_name = func.__module__.rsplit(".", 1)[-1]
        REGISTRY.register_command(plugin_name, pattern)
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
                getCmd = client.functions.checkCmd(event.text)
                if getCmd:
                    mcid = str(event.chat_id) + "|" + str(event.id) + getCmd
                    if mcid not in MCIDS:
                        client.COMMANDS[getCmd]["count"] += 1
                        MCIDS[mcid] = None
                        if len(MCIDS) > 10000:
                            MCIDS.popitem(last=False)
                if getCmd and limitCmd and event.sender_id not in client.ADMINS:
                    last = client.COMMANDS[getCmd]["last"]
                    nowtime = time.time()
                    if last and (last + limitCmd >= nowtime):
                        waittime = round((last + limitCmd) - nowtime)
                        return await event.edit(client.STRINGS["limitcommand"].format(waittime))
                    else:
                        client.COMMANDS[getCmd]["last"] = time.time()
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
                REGISTRY.record_runtime_error(plugin_name, newerror)
                errortext = f"**• Error In Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        key = (func.__module__, func.__qualname__)
        client._command_handlers[key] = (wrapper, pattern, kwargs, allowedits)
        for sinclient in client.clients.values():
            sinclient.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
            if allowedits:
                sinclient.add_event_handler(wrapper, events.MessageEdited(pattern=pattern, **kwargs))
        return wrapper
    return decorator