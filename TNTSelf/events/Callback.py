from TNTSelf import client
from .BotCommand import checksub
from telethon import events
from telethon.errors import MessageNotModifiedError
from traceback import format_exc
import re

async def checkSender(event):
    userid = str(event.query.user_id)
    if type(event.query.msg_id) == int:
        return True
    ownerid = str(event.query.msg_id.owner_id)
    if userid == ownerid:
        return True
    else:
        if ownerid.startswith("-"):
            chatid = "-100" + ownerid.replace("-", "")
            getmsg = await event.client.user.get_messages(int(chatid), ids=event.message_id)
            if int(userid) == getmsg.sender_id or getmsg.out:
                return True
    return False

def Callback(
    data=None,
    onlysudo=True,
    onlysubs=True,
    **kwargs,
):
    if data:
        data = re.compile(data)
    def decorator(func):
        async def wrapper(event):
            try:
                if onlysubs:
                    if event.sender_id not in client.clients:
                        return await event.answer(client.STRINGS["NotAccessCallBack"], alert=True)
                    event.client.user = client.clients[event.sender_id]
                    check = await checkSender(event)
                    if not check:
                        return await event.answer(client.STRINGS["OtherCallback"], alert=True)
                    selfall = event.client.user.DB.get_key("SELFALL") or "ON"
                    if selfall == "OFF": return
                if not onlysubs and not await checksub(event):
                    return
                await func(event)
            except MessageNotModifiedError:
                await event.answer()
            except:
                await event.answer(client.STRINGS["ErrorCallback"], alert=True)
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In CallBack Buttons!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        client.bot.add_event_handler(wrapper, events.CallbackQuery(data=data, **kwargs))
        return wrapper
    return decorator
