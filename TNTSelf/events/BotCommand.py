from TNTSelf import client
from TNTSelf.config import CHANNELS
from telethon import events, Button, errors
from traceback import format_exc
from TNTSelf.functions.i18n import set_current_bot_user, reset_current_bot_user, localize_bot_text, localize_event
import asyncio
import time

async def checksub(event):
    notsubs = []
    for channel in CHANNELS:
        try:
            await client.bot.get_permissions(channel, event.sender_id)
        except:
            notsubs.append(channel)
    if notsubs:
        ssubs = ""
        buttons = []
        for sub in notsubs:
            ssubs += f"**• @{sub}**\n"
            sname = "@" + sub
            surl = f"https://t.me/{sub}"
            buttons.append([Button.url(sname, surl)])
        text = localize_bot_text(client.STRINGS["subscribe"]).format(ssubs[:-1])
        await client.bot.send_message(event.sender_id, text, buttons=buttons)
        return False
    return True

def BotCommand(
    pattern=None,
    onlyadmins=False,
    onlysubs=False,
    **kwargs,
):
    if pattern:
        pattern = f"(?i)^{pattern}$"
    def decorator(func):
        async def wrapper(event):
            token = set_current_bot_user(event.sender_id)
            localize_event(event, event.sender_id)
            try:
                if onlysubs and event.sender_id not in client.clients: return
                if onlyadmins and event.sender_id not in client.ADMINS: return
                if not event.is_private or event.out:
                    return
                if not await checksub(event):
                    return
                event.reply_message = await event.get_reply_message()
                SELFINFO = client.DB.get_key(event.sender_id)
                if not SELFINFO:
                    SELFINFO = {
                        "Expires": 0,
                        "Runned": False,
                        "Phone": 0,
                        "ExTime": time.time()
                    }
                    client.DB.set_key(event.sender_id, SELFINFO)
                await func(event)
            except asyncio.exceptions.TimeoutError:
                await event.reply("**❌ Your Last Request Has Been Canceled, Try Again!**")
            except errors.AlreadyInConversationError:
                return
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Bot Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
            finally:
                reset_current_bot_user(token)
        client.bot.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator