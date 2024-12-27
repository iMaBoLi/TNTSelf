from . import BOT
from telethon import events, functions, Button
from telethon.errors.common import AlreadyInConversationError
from traceback import format_exc
import re
import asyncio

def Command(
    pattern=None,
    admin_only=False,
    **kwargs,
):
    def decorator(func):
        async def wrapper(event):
            if not event.is_private or event.out:
                return
            if admin_only and event.sender_id != BOT.ADMIN:
                return
            if event.sender_id != BOT.ADMIN:
                vipusers = BOT.DB.get_key("VIP_USERS") or []
                if event.sender_id not in vipusers:
                    INFO = await BOT.get_entity(BOT.ADMIN)
                    mention = BOT.client.functions.mention(INFO)
                    return await event.reply(f"**⛔️ This Bot Is Only For Vip Users!**\n\n**💠 Contact Creator For Vip Added!**\n\n**💡 Creator: {mention}**", buttons=None)
            try:
                await func(event)
            except asyncio.exceptions.TimeoutError:
                await event.reply("**❌ Your Last Request Has Been Canceled, Try Again!**")
            except AlreadyInConversationError:
                return
            except:
                error = format_exc()
                await BOT.send_message(BOT.ADMIN, f"**#Error**\n\n**💡 Error:** ( `{error}` )")
        BOT.add_event_handler(wrapper, events.MessageEdited(pattern=pattern, **kwargs))
        BOT.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator

def Callback(
    data=None,
    **kwargs,
):
    if data:
        data = re.compile(data)
    def decorator(func):
        async def wrapper(event):
            try:
                await func(event)
            except:
                error = format_exc()
                await BOT.send_message(BOT.ADMIN, f"**#Error**\n\n**💡 Error:** ( `{error}` )")
        BOT.add_event_handler(wrapper, events.CallbackQuery(data=data, **kwargs))
        return wrapper
    return decorator