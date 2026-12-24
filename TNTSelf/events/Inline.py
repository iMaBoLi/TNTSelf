from traceback import format_exc

from pyrogram import filters
from pyrogram.handlers import InlineQueryHandler
from pyrogram.types import InlineQueryResultArticle, InputTextMessageContent

from TNTSelf.guard import guarded
from TNTSelf import client


def _article(title, text):
    return InlineQueryResultArticle(title=title, input_message_content=InputTextMessageContent(text))


def Inline(pattern=None, onlysudo=True, **kwargs):
    """Register an inline-query handler on the manager bot."""
    def decorator(func):
        async def wrapper(app, event):
            try:
                sender_id = int(event.sender_id or 0)
                record = client.DB.get_key(sender_id)
                if not (isinstance(record, dict) and record.get("PhoneVerified") and record.get("Phone")):
                    text = "🔐 Send /start In The Private Chat And Share Your Phone Using Telegram's Contact Button To Unlock The Bot."
                    return await event.answer([_article("TNTSelf - Contact Required", text)], cache_time=0)
                if sender_id not in client.clients:
                    return await event.answer([_article("TNTSelf - NotForYou", client.STRINGS["OtherInline"])], cache_time=0)
                event.user = client.clients[sender_id]
                if (event.user.DB.get_key("SELFALL") or "ON") == "OFF":
                    return
                event.pattern_match = event.matches[0] if getattr(event, "matches", None) else None
                await guarded(func(event))
            except Exception:
                error = str(format_exc())
                client.LOGS.error(error)
                try:
                    await client.bot.send_message(
                        client.REALM,
                        f"**֍ Error In Inline Requests!**\n\n**֍ UserID:** ( `{event.sender_id}` )\n\n`{error[-3500:]}`",
                    )
                except Exception:
                    client.LOGS.exception("Could not forward inline error")

        flt = filters.regex(pattern) if pattern else None
        client.add_bot_handler(InlineQueryHandler(wrapper, flt))
        return wrapper
    return decorator
