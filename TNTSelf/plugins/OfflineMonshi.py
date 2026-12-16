from TNTSelf import client
from pyrogram import enums
from .Variebels import add_items

__NAME__ = "Offline Monshi"
__INFO__ = {
    "Help": "To Setting Offline Monshi Messages!",
    "Commands": {
        "{CMD}OfflineMonshi <On-Off>": {
            "Help": "To Turn On-Off Monshi Pv"
        },
        "{CMD}SetOfflineMonshi": {
            "Help": "To Set Monshi Pv Message",
            "Reply": [
                "Message"
            ]
        },
        "{CMD}GetOfflineMonshi": {
            "Help": "To Getting Saved Monshi Pv Message"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Offline Monshi Has Been {}!**",
    "saveoffmonshi": "**{STR} The Offline Monshi Message Was Saved!**",
    "notsave": "**{STR} The Offline Monshi Message Is Not Saved!**",
}

@client.Command(command="OfflineMonshi (On|Off)")
async def offmonshimode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("OFFLINEMONSHI_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="SetOfflineMonshi")
async def setoffmonshi(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("OFFLINEMONSHI_MESSAGE", info)
    await event.edit(client.getstrings(STRINGS)["saveoffmonshi"])
 
@client.Command(command="GetOfflineMonshi")
async def getoffmonshi(event):
    await event.edit(client.STRINGS["wait"])
    info = event.client.DB.get_key("OFFLINEMONSHI_MESSAGE")
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    getmsg = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    await event.client.send_copy(event.chat_id, getmsg)
    await event.delete()

@client.Command(onlysudo=False)
async def offmonshisender(event):
    if event.is_sudo or event.is_bot: return
    if event.mentioned or event.is_private:
        offmode = event.client.DB.get_key("OFFLINEMONSHI_MODE") or "OFF"
        offmonshi = event.client.DB.get_key("OFFLINEMONSHI_MESSAGE") or {}
        if offmode == "ON" and offmonshi:
            getme = await event.client.get_me()
            if getme.status != enums.UserStatus.ONLINE:
                getmsg = await event.client.get_messages(int(offmonshi["chat_id"]), ids=int(offmonshi["msg_id"]))
                newtext = await add_items(getmsg.text or getmsg.caption or "", time=True, event=event, user=event.sender, chat=event.chat)
                await event.client.send_copy(event.chat_id, getmsg, text=newtext, reply_to=event.id)