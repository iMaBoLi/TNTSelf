from TNTSelf import client
from telethon import events
from traceback import format_exc

def BotCommand(
    pattern=None,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            try:
                if not event.is_private or event.out:
                    return
                event.reply_message = await event.get_reply_message()
                await func(event)
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Bot Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        if pattern:
            pattern = f"(?i)^{pattern}$"
        client.bot.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator