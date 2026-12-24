import time

from pyrogram import errors

from TNTSelf import client
from TNTSelf.theme import untouched
from .Variebels import add_items

__NAME__ = "Smart Edit"
__INFO__ = {
    "Help": "To Post Messages Whose Variables Are Refreshed Every Minute!",
    "Commands": {
        "{CMD}SmartEdit <On-Off>": {
            "Help": "To Turn On-Off Smart Edit Messages"
        },
        "{CMD}AddSmartEdit": {
            "Help": "To Post The Replied Message As A Smart Edit Message In This Chat",
            "Reply": [
                "Message",
                "Media"
            ],
            "Vars": [
                "TIME",
                "TIME12",
                "DATE",
                "DAY",
                "HEART",
                "CHATTITLE",
                "CHATUSERNAME",
                "USERSCOUNT"
            ]
        },
        "{CMD}DelSmartEdit": {
            "Help": "To Delete Message From Smart Edit List",
            "Reply": [
                "Smart Edit Message"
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
    "notext": "**{STR} The Replied Message Has No Text!**",
    "notsmedit": "**{STR} The Repleyed Message Is Not On Smart Edit List!**",
    "delsmedit": "**{STR} The Repleyed Message Was Deleted From Smart Edit List!**",
    "empty": "**{STR} The Smart Edit List Is Empty!**",
    "list": "**{STR} The Smart Edit List:**\n\n",
    "aempty": "**{STR} The Smart Edit List Is Already Empty**",
    "clean": "**{STR} The Smart Edit List Has Been Cleaned!**",
}


def _markdown(message):
    text = message.text or message.caption or ""
    return getattr(text, "markdown", text)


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
    if reply := event.checkReply():
        return await event.edit(reply)
    source = event.reply_message
    template = _markdown(source)
    if not template:
        return await event.edit(client.getstrings(STRINGS)["notext"])
    text = await add_items(template, time=True, event=source, chat=source.chat)
    with untouched():
        sent = await event.client.send_copy(event.chat_id, source, text=text)
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    smedits[f"{event.chat_id}:{sent.id}"] = {"text": template, "LastTime": time.time()}
    event.client.DB.set_key("SMEDIT_MESSAGES", smedits)
    await event.edit(client.getstrings(STRINGS)["addsmedit"])


@client.Command(command="DelSmartEdit")
async def delsmedit(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply():
        return await event.edit(reply)
    smedits = event.client.DB.get_key("SMEDIT_MESSAGES") or {}
    smedit = f"{event.chat_id}:{event.reply_message.id}"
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


async def _refresh(app, key, item):
    """Edit one posted message; returns False when it can no longer be edited."""
    chatid, msgid = (int(part) for part in key.split(":"))
    message = await app.get_messages(chatid, ids=msgid)
    if not message or getattr(message, "empty", False):
        return False
    text = await add_items(item["text"], time=True, event=message, chat=message.chat)
    try:
        with untouched():
            await message.edit(text)
    except errors.MessageNotModified:
        pass
    return True


async def smarteditor():
    for app in list(client.clients.values()):
        if (app.DB.get_key("SMEDIT_MODE") or "OFF") != "ON":
            continue
        for key, item in list((app.DB.get_key("SMEDIT_MESSAGES") or {}).items()):
            if "text" not in item or time.time() - item.get("LastTime", 0) < 59:
                continue
            try:
                alive = await _refresh(app, key, item)
            except Exception as exc:
                client.LOGS.warning("Smart edit failed for %s: %s", key, type(exc).__name__)
                continue
            # read again, so a change made while editing is not overwritten
            current = app.DB.get_key("SMEDIT_MESSAGES") or {}
            if key in current:
                if alive:
                    current[key]["LastTime"] = time.time()
                else:
                    del current[key]
                app.DB.set_key("SMEDIT_MESSAGES", current)


client.scheduler.add_job(smarteditor, "cron", minute="*/1")
