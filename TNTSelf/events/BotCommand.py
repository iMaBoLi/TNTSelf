from TNTSelf import client
from telethon import events
from traceback import format_exc

def BotCommand(
    command=None,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            try:
                event.reply_message = await event.get_reply_message()
                if event.via_bot_id: return
                await func(event)
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Bot Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
            pattern = f"(?i)^\\/{command}$"
            client.bot.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator
