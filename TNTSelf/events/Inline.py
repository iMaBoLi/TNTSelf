from TNTSelf import client
from telethon import events
from traceback import format_exc
from TNTSelf.functions.i18n import localize_bot_text


def Inline(
    pattern=None,
    onlysudo=True,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            try:
                if event.sender_id not in client.clients:
                    text = localize_bot_text(client.STRINGS["OtherInline"], event.sender_id)
                    return await event.answer([event.builder.article("TNTSelf - NotForYou", text=text)])
                event.client.user = client.clients[event.sender_id]
                selfall = event.client.user.DB.get_key("SELFALL") or "ON"
                if selfall == "OFF":
                    return
                await func(event)
            except Exception:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Inline Requests!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        client.bot.add_event_handler(wrapper, events.InlineQuery(pattern=pattern, **kwargs))
        return wrapper
    return decorator
