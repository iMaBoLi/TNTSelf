from TNTSelf import client
from telethon import events, errors
from traceback import format_exc
import asyncio
import time

def BotCommand(
    pattern=None,
    onlyadmins=False,
    **kwargs,
):
    if pattern:
        pattern = f"(?i)^{pattern}$"
    def decorator(func):
        async def wrapper(event):
            try:
                if onlyadmins and event.sender_id not in client.ADMINS: return
                if not event.is_private or event.out:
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
        client.bot.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator