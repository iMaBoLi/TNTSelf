from TNTSelf import client
from telethon import events
from traceback import format_exc
import re

async def checkSender(event):
    userid = str(event.query.user_id)
    ownerid = str(event.query.msg_id.owner_id)
    if userid == ownerid:
        return True
    else:
        if ownerid.startswith("-"):
            chatid = "-100" + ownerid.replace("-", "")
            getmsg = await event.client.user.get_messages(int(chatid), ids=event.message_id)
            client.LOGS.info(str(getmsg))
            client.LOGS.info(str(getmsg.sender_id))
            if int(userid) == getmsg.sender_id:
                return True
    return False

def Callback(
    data=None,
    onlysudo=True,
    **kwargs,
):
    if data:
        data = re.compile(data)
    def decorator(func):
        async def wrapper(event):
            try:
                client.LOGS.info(str(event))
                if event.sender_id not in client.clients:
                    return await event.answer(client.STRINGS["OtherCallback"], alert=True)
                event.client.user = client.clients[event.sender_id]
                check = await checkSender(event)
                if not check:
                    return await event.answer(client.STRINGS["OtherCallback"], alert=True)
                await func(event)
            except:
                await event.answer(client.STRINGS["ErrorCallback"], alert=True)
                client.LOGS.error(format_exc())
        client.bot.add_event_handler(wrapper, events.CallbackQuery(data=data, **kwargs))
        return wrapper
    return decorator
