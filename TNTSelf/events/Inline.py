from TNTSelf import client
from telethon import events
from traceback import format_exc

def Inline(
    pattern=None,
    onlysudo=True,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            try:
                if event.sender_id not in client.clients:
                    text = client.STRINGS["OtherInline"]
                    return await event.answer([event.builder.article("TNTSelf - NotForYou", text=text)])
                event.client.user = client.clients[event.sender_id]
                await func(event)
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                lasterror = event.client.user.DB.get_key("ERROR_INLINE") or ""
                if newerror != lasterror:
                    errortext = f"**• Error In Inline Requests!**\n\n**• UserID: ( `{event.sender_id}` )\n\n`{newerror}`"
                    await client.bot.send_message(client.REALM, errortext)
                    event.client.user.DB.set_key("ERROR_INLINE", newerror)
        client.bot.add_event_handler(wrapper, events.InlineQuery(pattern=pattern, **kwargs))
        return wrapper
    return decorator