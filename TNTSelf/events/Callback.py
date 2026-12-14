from TNTSelf import client, config
from .BotCommand import checksub
from telethon import events
from telethon.errors import MessageNotModifiedError
from traceback import format_exc
import re


async def checkSender(event):
    userid = str(event.query.user_id)
    # Panel callbacks carry the inline-query owner's ID. Telegram inline
    # messages are authored by the bot, so checking message.sender_id/out
    # incorrectly rejects every legitimate panel click.
    raw_data = getattr(event, "data", b"") or b""
    if isinstance(raw_data, str):
        raw_data = raw_data.encode("utf-8")
    panel_owner = re.match(rb"^TP:(\d+):", raw_data)
    if panel_owner:
        return int(panel_owner.group(1)) == int(userid) and int(userid) in client.clients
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
                from TNTSelf.bot.common import access_block_reason
                blocked = access_block_reason(sender_id)
                if blocked:
                    return await event.answer(blocked.replace("*", ""), alert=True)
                user_record = client.DB.get_key(sender_id)
                if not (
                    isinstance(user_record, dict)
                    and user_record.get("PhoneVerified")
                    and user_record.get("Phone")
                ):
                    await event.answer("🔐 Send /start in the private chat and share your phone using Telegram's contact button to unlock the bot.", alert=True)
                    return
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
                        config.LOG_GROUP_ID or client.REALM,
                        f"TNTSelf callback error | user={getattr(event, 'sender_id', 'unknown')}\n{error[-3000:]}",
                        parse_mode=None,
                    )
                except Exception:
                    client.LOGS.exception("Could not forward callback error")
        client.bot.add_event_handler(wrapper, events.CallbackQuery(data=pattern, **kwargs))
        return wrapper
    return decorator
