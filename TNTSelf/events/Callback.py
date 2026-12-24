import re
from traceback import format_exc

from pyrogram import filters
from pyrogram.errors import MessageNotModified
from pyrogram.handlers import CallbackQueryHandler

from TNTSelf.functions.registry import REGISTRY
from TNTSelf.guard import guarded
from TNTSelf import client, config
from .BotCommand import checksub
from TNTSelf.functions.strings import hbold
from TNTSelf.functions import economy


async def checkSender(event):
    """Inline control panels carry their owner in the payload (``TP:<owner>:``)."""
    userid = int(event.sender_id)
    data = event.data or ""
    if isinstance(data, bytes):
        data = data.decode("utf-8", "replace")
    owner = re.match(r"^TP:(\d+):", data)
    if owner:
        return int(owner.group(1)) == userid and userid in client.clients
    # Messages sent by the self's custom bot are only reachable by the self's owner.
    return True


def Callback(data=None, onlysudo=True, onlysubs=True, onlyadmins=False, **kwargs):
    """Register an inline-button handler on the manager bot."""
    pattern = re.compile(data) if data else None

    def decorator(func):
        async def wrapper(app, event):
            try:
                sender_id = int(event.sender_id or 0)
                economy.remember(event.from_user)
                from TNTSelf.bot.common import access_block_reason
                blocked = access_block_reason(sender_id)
                if blocked:
                    return await event.answer(blocked.replace("*", ""), show_alert=True)
                record = client.DB.get_key(sender_id)
                if not (isinstance(record, dict) and record.get("PhoneVerified") and record.get("Phone")):
                    return await event.answer(
                        "🔐 Send /start In The Private Chat And Share Your Phone Using Telegram's Contact Button To Unlock The Bot.",
                        show_alert=True,
                    )
                if onlyadmins and sender_id not in client.ADMINS:
                    return await event.answer("This Action Is Restricted To Administrators.", show_alert=True)
                if onlysubs:
                    if sender_id not in client.clients:
                        return await event.answer(client.STRINGS["NotAccessCallBack"], show_alert=True)
                    event.user = client.clients[sender_id]
                    if not await checkSender(event):
                        return await event.answer(client.STRINGS["OtherCallback"], show_alert=True)
                    if event.user.DB.get_key("SELFALL") == "OFF":
                        return
                elif not await checksub(event):
                    return
                event.pattern_match = event.data_match
                await guarded(func(event))
            except MessageNotModified:
                await event.answer()
            except Exception:
                error = format_exc()
                client.LOGS.error("Callback Handler Failed:\n%s", error)
                REGISTRY.record_runtime_error("callback:" + getattr(func, "__module__", "?").rsplit(".", 1)[-1], error)
                try:
                    await event.answer(client.STRINGS["ErrorCallback"], show_alert=True)
                except Exception:
                    pass
                try:
                    await client.bot.send_message(
                        config.LOG_GROUP_ID or client.REALM,
                        hbold(f"TNTSelf Callback Error | User={getattr(event, 'sender_id', 'unknown')}\n{error[-3000:]}"),
                        parse_mode="html",
                    )
                except Exception:
                    client.LOGS.exception("Could not forward callback error")

        client.add_bot_handler(CallbackQueryHandler(wrapper, filters.regex(pattern) if pattern else None))
        return wrapper
    return decorator
