from TNTSelf import client
from TNTSelf.theme import untouched
from .Variebels import add_items
import time

__NAME__ = "Smart Edit"
__INFO__ = {
    "Help": "To Setting Smart Edit Messages In Chats!",
    "Commands": {
        "{CMD}SmartEdit <On-Off>": {
            "Help": "To Turn On-Off Smart Edit Messages"
        },
        "{CMD}AddSmartEdit": {
            "Help": "To Add Message On Smart Edit List",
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
        "{CMD}DelSmartEdit": {
            "Help": "To Delete Message From Smart Edit List",
            "Reply": [
                "Message",
                "Media"
            ],
        },
        "{CMD}SmartEditList": {
            "Help": "To Getting Smart Edit List"
        },
        "{CMD}CleanSmartEditList": {
            "Help": "To Clean Smart Edit List"
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Smart Edit Messages Mode Has Been {}!**",
    "addsmedit": "**{STR} The New Smart Edit Message Was Saved!**",
    "notsmedit": "**{STR} The Repleyed Message Is Not On Smart Edit List!**",
    "delsmedit": "**{STR} The Repleyed Message Was Deleted From Smart Edit List!**",
    "empty": "**{STR} The Smart Edit List Is Empty!**",
    "list": "**{STR} The Smart Edit List:**\n\n",
    "aempty": "**{STR} The Smart Edit List Is Already Empty**",
    "clean": "**{STR} The Smart Edit List Has Been Cleaned!**",
}

@client.Command(command="SmartEdit (On|Off)")
async def smeditmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SMEDIT_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="AddSmartEdit")
async def addsmedit(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_ch and not event.is_group:
        return await event.edit(client.STRINGS["only"]["GrCh"])
    if not event.client.bot:
        return await event.edit(client.STRINGS["notbot"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    send = await event.client.bot.send_message(event.chat_id, event.reply_message)
    smedit = f"{event.chat_id}:{send.id}"
    smmessage = await event.reply_message.save()
    smmessage["LastTime"] = time.time()
    smedits[smedit] = smmessage
    event.client.DB.set_key("SMEDIT_MESSAGES", smedits)
    await event.edit(client.getstrings(STRINGS)["addsmedit"])

@client.Command(command="DelSmartEdit")
async def delsmedit(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_ch and not event.is_group:
        return await event.edit(client.STRINGS["only"]["GrCh"])
    if not event.client.bot:
        return await event.edit(client.STRINGS["notbot"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    smedit = f"{event.reply_message.chat_id}:{event.reply_message.id}"
    if smedit not in smedits:
        return await event.edit(client.getstrings(STRINGS)["notsmedit"])
    del smedits[smedit]
    event.client.DB.set_key("SMEDIT_MESSAGES", smedits)
    await event.edit(client.getstrings(STRINGS)["delsmedit"])
 
@client.Command(command="SmartEditList")
async def smeditlist(event):
    await event.edit(client.STRINGS["wait"])
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    if not smedits:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    text = client.getstrings(STRINGS)["list"]
    for row, smedit in enumerate(smedits):
        ochatid, msgid = smedit.split(":")
        chatid = ochatid.replace("-100", "")
        msglink = f"https://t.me/c/{chatid}/{msgid}"
        text += f"**{row + 1} -** ( [{ochatid} - {msgid}]({msglink}) )\n"
    await event.edit(text)

@client.Command(command="CleanSmartEditList")
async def cleansmeditlist(event):
    await event.edit(client.STRINGS["wait"])
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    if not smedits:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key("SMEDIT_MESSAGES")
    await event.edit(client.getstrings(STRINGS)["clean"])
 
async def smarteditor():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        if not sinclient.bot:
            continue
        smmode = sinclient.DB.get_key("SMEDIT_MODE") or "OFF"
        semessages = sinclient.DB.get_key("SMEDIT_MESSAGES") or {}
        if not semessages:
            continue
        if smmode == "ON":
            for semsg in semessages:
                chatid, msgid = semsg.split(":")
                gmsg = semessages[semsg]
                if round(time.time() - gmsg["LastTime"]) < 59:
                    continue
                getmsg = await sinclient.get_messages(int(gmsg["chat_id"]), ids=int(gmsg["msg_id"]))
                getmsg.text = await add_items(getmsg.text, time=True, event=getmsg, chat=getmsg.chat)
                orgmsg = await sinclient.bot.get_messages(int(chatid), ids=int(msgid))
                with untouched():
                    await orgmsg.edit(getmsg.text, file=getmsg.media)
                semessages[semsg]["LastTime"] = time.time()
                sinclient.DB.set_key("SMEDIT_MESSAGES", semessages)
                
client.scheduler.add_job(smarteditor, "cron", minute="*/1")