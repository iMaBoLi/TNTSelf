from TNTSelf import client
from .Variebels import add_items
import random
import aiocron
import time
import asyncio

__INFO__ = {
    "Category": "Manage",
    "Name": "Pv Monshi",
    "Info": {
        "Help": "To Setting Monshi Pv Messages!",
        "Commands": {
            "{CMD}MonshiPv <On-Off>": {
                "Help": "To Turn On-Off Monshi Pv",
            },
            "{CMD}SetMonshiPv": {
                "Help": "To Set Monshi Pv Message",
                "Reply": ["Message", "Media"],
                "Vars": ["TIME", "DATE", "HEART"],
            },
            "{CMD}GetMonshiPv": {
                "Help": "To Getting Saved Monshi Pv Message",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "change": "**{STR} The Monshi Pv Has Been {}!**",
    "savemonshipv": "**{STR} The MonshiPv Message Was Saved!**",
    "notsave": "**{STR} The Monshi Pv Message Is Not Saved!**",
    "setsleep": "**{STR} The Monshi Pv Sleep Was Set To** ( `{}` ) **Seconds!**",
}

@client.Command(command="MonshiPv (On|Off)")
async def monshipvmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("MONSHIPV_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="SetMonshiPv")
async def setmonshipv(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("MONSHIPV_MESSAGE", info)
    await event.edit(client.getstrings(STRINGS)["savemonshipv"])
 
@client.Command(command="GetMonshiPv")
async def getmonshipv(event):
    await event.edit(client.STRINGS["wait"])
    info = event.client.DB.get_key("MONSHIPV_MESSAGE")
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    getmsg = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    await event.respond(getmsg)
    await event.delete()

@client.Command(onlysudo=False)
async def monshipvsender(event):
    if not event.is_private or event.is_sudo or event.is_bot: return
    pmode = event.client.DB.get_key("MONSHIPV_MODE") or "OFF"
    pmonshi = event.client.DB.get_key("MONSHIPV_MESSAGE") or {}
    if pmode == "ON" and pmonshi:
        messages = await event.client.get_messages(event.sender_id, limit=5)
        if len(messages) == 1 or messages.total == 1:
            getmsg = await event.client.get_messages(int(pmonshi["chat_id"]), ids=int(pmonshi["msg_id"]))
            getmsg.text = await add_items(getmsg.text, time=True, event=event, user=event.sender, chat=event.chat)
            await event.respond(getmsg)