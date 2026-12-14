from TNTSelf import client
from .Variebels import add_items
import random
import time
import asyncio

__NAME__ = "Auto"
__INFO__ = {
    "Help": "To Setting Send Auto Messages To Chats!",
    "Commands": {
        "{CMD}Auto <On-Off>": {
            "Help": "To Turn On-Off Auto Message"
        },
        "{CMD}AddAuto": {
            "Help": "To Add Chat On Auto List",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        },
        "{CMD}DelAuto": {
            "Help": "To Add Chat On Auto List",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        },
        "{CMD}AutoList": {
            "Help": "To Getting Auto List"
        },
        "{CMD}CleanAutoList": {
            "Help": "To Clean Auto List"
        },
        "{CMD}SetAuto": {
            "Help": "To Set Auto Message",
            "Reply": [
                "Message",
                "Media"
            ],
            "Vars": [
                "TIME",
                "DATE",
                "HEART",
                "NAME",
                "MENTION",
                "USERNAME",
                "TITLE",
                "CHATUSERNAME",
                "COUNT"
            ]
        },
        "{CMD}GetAuto": {
            "Help": "To Getting Saved Auto Message"
        },
        "{CMD}SetAutoSleep <Time>": {
            "Help": "To Set Sleep For Auto Message",
            "Input": {
                "<Time>": "Sleep Time ( 1-30 Minutes )"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Send Auto Message Has Been {}!**",
    "notall": "**{STR} The Chat** ( `{}` ) **Already In Auto List!**",
    "addchat": "**{STR} The Chat** ( `{}` ) **Is Added To Auto List!**",
    "notin": "**{STR} The Chat** ( `{}` ) **Is Not In Auto List!**",
    "delchat": "**{STR} The Chat** ( `{}` ) **Deleted From Auto List!**",
    "empty": "**{STR} The Auto List Is Empty!**",
    "list": "**{STR} The Auto List:**\n\n",
    "aempty": "**{STR} The Auto List Is Already Empty**",
    "clean": "**{STR} The Auto List Has Been Cleaned!**",
    "setsleep": "**{STR} The Auto Sleep Was Set To** ( `{}` ) **Minutes!**",
    "saveauto": "**{STR} The Auto Message Was Saved!**",
    "notsave": "**{STR} The Auto Message Is Not Saved!**"
}

@client.Command(command="Auto (On|Off)")
async def automode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("AUTO_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="AddAuto", chatid=True)
async def addauto(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    autos = event.client.DB.get_key("AUTO_CHATS") or {}
    info = await event.client.get_entity(event.chatid)
    if event.chatid in autos:
        return await event.edit(client.getstrings(STRINGS)["notall"].format(info.title))
    autos.update({event.chatid: time.time()})
    event.client.DB.set_key("AUTO_CHATS", autos)
    await event.edit(client.getstrings(STRINGS)["addchat"].format(info.title))
    
@client.Command(command="DelAuto", chatid=True)
async def delauto(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    autos = event.client.DB.get_key("AUTO_CHATS") or {}
    info = await event.client.get_entity(event.chatid)
    if event.chatid not in autos:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(info.title))  
    del autos[event.chatid]
    event.client.DB.set_key("AUTO_CHATS", autos)
    await event.edit(client.getstrings(STRINGS)["delchat"].format(info.title))
    
@client.Command(command="AutoList")
async def autolist(event):
    await event.edit(client.STRINGS["wait"])
    autos = event.client.DB.get_key("AUTO_CHATS") or []
    if not autos:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    text = client.getstrings(STRINGS)["list"]
    row = 1
    for auto in autos:
        text += f"**{row} -** `{auto}`\n"
        row += 1
    await event.edit(text)

@client.Command(command="CleanAutoList")
async def cleanautolist(event):
    await event.edit(client.STRINGS["wait"])
    autos = event.client.DB.get_key("AUTO_CHATS") or []
    if not autos:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key("AUTO_CHATS")
    await event.edit(client.getstrings(STRINGS)["clean"])

@client.Command(command="SetAuto")
async def setauto(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("AUTO_MESSAGE", info)
    await event.edit(client.getstrings(STRINGS)["saveauto"])
 
@client.Command(command="GetAuto")
async def getauto(event):
    await event.edit(client.STRINGS["wait"])
    info = event.client.DB.get_key("AUTO_MESSAGE")
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    getmsg = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    if not getmsg or getattr(getmsg, "empty", False):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    await event.client.send_copy(event.chat_id, getmsg)
    await event.delete()
    
@client.Command(command="SetAutoSleep (\\d*)")
async def setautosleep(event):
    await event.edit(client.STRINGS["wait"])
    minsleep = int(event.pattern_match.group(1))
    minsleep = minsleep if minsleep <= 30 else 30
    sleep = minsleep * 60
    event.client.DB.set_key("AUTO_SLEEP", sleep)
    await event.edit(client.getstrings(STRINGS)["setsleep"].format(minsleep))

def _markdown(message):
    """Text or caption of a saved message, keeping its formatting."""
    value = message.text or message.caption or ""
    return getattr(value, "markdown", value)

async def autosender():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        amode = sinclient.DB.get_key("AUTO_MODE") or "OFF"
        achats = sinclient.DB.get_key("AUTO_CHATS") or []
        amessage = sinclient.DB.get_key("AUTO_MESSAGE") or {}
        if not amessage or amode != "ON": continue
        for chatid in list(achats):
            ltime = achats[chatid]
            sleep = sinclient.DB.get_key("AUTO_SLEEP") or 600
            if time.time() < (ltime + int(sleep)): continue
            try:
                getmsg = await sinclient.get_messages(int(amessage["chat_id"]), ids=int(amessage["msg_id"]))
                if not getmsg or getattr(getmsg, "empty", False): break
                chat = await sinclient.get_chat(int(chatid))
                text = await add_items(_markdown(getmsg), time=True, event=getmsg, chat=chat)
                await sinclient.send_copy(int(chatid), getmsg, text=text)
            except Exception as error:
                client.LOGS.warning("Auto send to %s failed: %s", chatid, error)
            achats[chatid] = time.time()
            sinclient.DB.set_key("AUTO_CHATS", achats)
            await asyncio.sleep(0.5)

client.scheduler.add_job(autosender, "cron", minute="*/1")