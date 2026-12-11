from TNTSelf import client
from .BotCommand import checksub
from telethon import events
from telethon.errors import MessageNotModifiedError
from traceback import format_exc
import re


async def checkSender(event):
    userid = str(event.query.user_id)
    if isinstance(event.query.msg_id, int):
        return True
    ownerid = str(event.query.msg_id.owner_id)
    if userid == ownerid:
        return True
    if ownerid.startswith("-"):
        chatid = "-100" + ownerid.replace("-", "")
        message = await event.client.user.get_messages(int(chatid), ids=event.message_id)
        return bool(message and (int(userid) == message.sender_id or message.out))
    return False


def Callback(data=None, onlysudo=True, onlysubs=True, onlyadmins=False, **kwargs):
    pattern = re.compile(data) if data else None

    def decorator(func):
        async def wrapper(event):
            try:
                sender_id = int(event.sender_id or 0)
                if onlyadmins and sender_id not in client.ADMINS:
                    return await event.answer("This action is restricted to administrators.", alert=True)
                if onlysubs:
                    if sender_id not in client.clients:
                        return await event.answer(client.STRINGS["NotAccessCallBack"], alert=True)
                    event.client.user = client.clients[sender_id]
                    if not await checkSender(event):
                        return await event.answer(client.STRINGS["OtherCallback"], alert=True)
                    if event.client.user.DB.get_key("SELFALL") == "OFF":
                        return
                elif not await checksub(event):
                    return
                await func(event)
            except MessageNotModifiedError:
                await event.answer()
            except Exception:
                error = format_exc()
                client.LOGS.error("Callback handler failed:\n%s", error)
                try:
                    await event.answer(client.STRINGS["ErrorCallback"], alert=True)
                except Exception:
                    pass
                try:
                    await client.bot.send_message(
                        client.LOGS_CHAT_ID if hasattr(client, "LOGS_CHAT_ID") else client.REALM,
                        f"TNTSelf callback error | user={getattr(event, 'sender_id', 'unknown')}\n{error[-3000:]}",
                        parse_mode=None,
                    )
                except Exception:
                    client.LOGS.exception("Could not forward callback error")
        client.bot.add_event_handler(wrapper, events.CallbackQuery(data=pattern, **kwargs))
        return wrapper
    return decorator
