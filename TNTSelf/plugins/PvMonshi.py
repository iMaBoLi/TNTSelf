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
            "{CMD}PvMonshi <On-Off>": {
                "Help": "To Turn On-Off Monshi Pv",
            },
            "{CMD}SetPvMonshi": {
                "Help": "To Set Monshi Pv Message",
                "Reply": ["Message", "Media"],
                "Vars": ["TIME", "DATE", "HEART"],
            },
            "{CMD}GetPvMonshi": {
                "Help": "To Getting Saved Monshi Pv Message",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "change": "**{STR} The Monshi Pv Has Been {}!**",
    "savepvmonshi": "**{STR} The PvMonshi Message Was Saved!**",
    "notsave": "**{STR} The Monshi Pv Message Is Not Saved!**",
    "setsleep": "**{STR} The Monshi Pv Sleep Was Set To** ( `{}` ) **Seconds!**",
}

@client.Command(command="PvMonshi (On|Off)")
async def pvmonshimode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("PVMONSHI_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="SetPvMonshi")
async def setpvmonshi(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("PVMONSHI_MESSAGE", info)
    await event.edit(client.getstrings(STRINGS)["savepvmonshi"])
 
@client.Command(command="GetPvMonshi")
async def getpvmonshi(event):
    await event.edit(client.STRINGS["wait"])
    info = event.client.DB.get_key("PVMONSHI_MESSAGE")
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    getmsg = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    await event.respond(getmsg)
    await event.delete()

@client.Command(onlysudo=False)
async def pvmonshisender(event):
    if not event.is_private or event.is_sudo or event.is_bot: return
    pmode = event.client.DB.get_key("PVMONSHI_MODE") or "OFF"
    pmonshi = event.client.DB.get_key("PVMONSHI_MESSAGE") or {}
    if pmode == "ON" and pmonshi:
        messages = await event.client.get_messages(event.sender_id, limit=3)
        if len(messages) == 1 and messages[0].id == event.id:
            getmsg = await event.client.get_messages(int(amessage["chat_id"]), ids=int(amessage["msg_id"]))
            getmsg.text = await add_items(getmsg.text, time=True, event=event, user=event.sender, chat=event.chat)
            await event.client.send_message(chatid, getmsg)