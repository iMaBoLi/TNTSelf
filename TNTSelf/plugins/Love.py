from TNTSelf import client
from jdatetime import datetime
from .Variebels import add_items
import random

__NAME__ = "Love"
__INFO__ = {
    "Help": "To Manage Users On Love List And Send Love Message!",
    "Commands": {
        "{CMD}AddLove": {
            "Help": "To Add User On Love List",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}DelLove": {
            "Help": "To Delete User From Love List",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}LoveList": {
            "Help": "To Getting Love List"
        },
        "{CMD}CleanLoveList": {
            "Help": "To Clean Love List"
        },
        "{CMD}SetLove": {
            "Help": "To Set Love Message",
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
                "USERNAME"
            ]
        },
        "{CMD}DeleteLove": {
            "Help": "To Delete Love Message"
        },
        "{CMD}GetLove": {
            "Help": "To Getting Love Message"
        },
        "{CMD}AddLoveTime <Time>": {
            "Help": "To Add Time To Love Time List",
            "Input": {
                "<Time>": "Time String Ex -> 23:59"
            }
        },
        "{CMD}DelLoveTime <Time>": {
            "Help": "To Delete Time From Love Time List",
            "Input": {
                "<Time>": "Time String Ex -> 23:59"
            }
        },
        "{CMD}LoveTimeList": {
            "Help": "To Getting Love Time List"
        },
        "{CMD}CleanLoveTimeList": {
            "Help": "To Cleaning Love Time List"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Love Mode Has Been {}!**",
    "notall": "**{STR} The User** ( {} ) **Already In Love List!**",
    "add": "**{STR} The User** ( {} ) **Is Added To Love List!**",
    "notin": "**{STR} The User** ( {} ) **Is Not In Love List!**",
    "del": "**{STR} The User** ( {} ) **Deleted From Love List!**",
    "empty": "**{STR} The Love List Is Empty!**",
    "list": "**{STR} The Love List:**\n\n",
    "aempty": "**{STR} The Love List Is Already Empty**",
    "clean": "**{STR} The Love List Has Been Cleaned!**",
    "setlove": "**{STR} The Love Message Has Been Saved!**",
    "notlove": "**{STR} The Love Message Is Not Saved!**",
    "dellove": "**{STR} The Love Message Has Been Removed!**",
    "newnot": "**{STR} The Time** ( `{}` ) **Already In Love Time List!**",
    "newadd": "**{STR} The Time** ( `{}` ) **Added To Love Time List!**",
    "delnot": "**{STR} The Time** ( `{}` ) **Not In Love Time List!**",
    "deltime": "**{STR} The Time** ( `{}` ) **Deleted From Love Time List!**",
    "emptytime": "**{STR} The Love Time List Is Empty!**",
    "listtime": "**{STR} The Love Time List:**\n\n",
    "aemptytime": "**{STR} The Love Time List Is Already Empty!**",
    "cleantime": "**{STR} The Love Time List Is Cleaned!**"
}

@client.Command(command="Love (On|Off)")
async def lovemode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("LOVE_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(command="AddLove", userid=True)
async def addlove(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    loves = event.client.DB.get_key("LOVE_LIST") or []
    info = await event.client.get_entity(event.userid)
    mention = client.functions.mention(info)
    if event.userid in loves:
        return await event.edit(client.getstrings(STRINGS)["notall"].format(mention))
    loves.append(event.userid)
    event.client.DB.set_key("LOVE_LIST", loves)
    await event.edit(client.getstrings(STRINGS)["add"].format(mention))
    
@client.Command(command="DelLove", userid=True)
async def dellove(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    loves = event.client.DB.get_key("LOVE_LIST") or []
    info = await event.client.get_entity(event.userid)
    mention = client.functions.mention(info)
    if event.userid not in loves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(mention))  
    loves.remove(event.userid)
    event.client.DB.set_key("LOVE_LIST", loves)
    await event.edit(client.getstrings(STRINGS)["del"].format(mention))
    
@client.Command(command="LoveList")
async def lovelist(event):
    await event.edit(client.STRINGS["wait"])
    loves = event.client.DB.get_key("LOVE_LIST") or []
    if not loves:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    text = client.getstrings(STRINGS)["list"]
    row = 1
    for love in loves:
        text += f"**{row} -** `{love}`\n"
        row += 1
    await event.edit(text)

@client.Command(command="CleanLoveList")
async def cleanlovelist(event):
    await event.edit(client.STRINGS["wait"])
    loves = event.client.DB.get_key("LOVE_LIST") or []
    if not loves:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key("LOVE_LIST")
    await event.edit(client.getstrings(STRINGS)["clean"])

@client.Command(command="SetLove")
async def savelove(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply():
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("LOVE_MESSAGE", info)
    await event.edit(client.getstrings(STRINGS)["setlove"])

@client.Command(command="DeleteLove")
async def deletelove(event):
    await event.edit(client.STRINGS["wait"])
    mlove = event.client.DB.get_key("LOVE_MESSAGE") or {}
    if not mlove:
        return await event.edit(client.getstrings(STRINGS)["notlove"])
    event.client.DB.del_key("LOVE_MESSAGE")
    await event.edit(client.getstrings(STRINGS)["dellove"])

@client.Command(command="GetLove")
async def getlove(event):
    await event.edit(client.STRINGS["wait"])
    mlove = event.client.DB.get_key("LOVE_MESSAGE") or {}
    if not mlove:
        return await event.edit(client.getstrings(STRINGS)["notlove"])
    getmsg = await event.client.get_messages(int(mlove["chat_id"]), ids=int(mlove["msg_id"]))
    if not getmsg or getattr(getmsg, "empty", False):
        return await event.edit(client.getstrings(STRINGS)["notlove"])
    await event.client.send_copy(event.chat_id, getmsg)
    await event.delete()

@client.Command(command="AddLoveTime (.*)")
async def addlovetime(event):
    await event.edit(client.STRINGS["wait"])
    times = event.client.DB.get_key("LOVETIME_LIST") or []
    newtime = str(event.pattern_match.group(1))
    if newtime in times:
        return await event.edit(client.getstrings(STRINGS)["newnot"].format(newtime))  
    times.append(newtime)
    event.client.DB.set_key("LOVETIME_LIST", times)
    await event.edit(client.getstrings(STRINGS)["newadd"].format(newtime))
    
@client.Command(command="DelLoveTime (.*)")
async def dellovetime(event):
    await event.edit(client.STRINGS["wait"])
    times = event.client.DB.get_key("LOVETIME_LIST") or []
    newtime = str(event.pattern_match.group(1))
    if newtime not in times:
        return await event.edit(client.getstrings(STRINGS)["delnot"].format(newtime))  
    times.remove(newtime)
    event.client.DB.set_key("LOVETIME_LIST", times)
    await event.edit(client.getstrings(STRINGS)["deltime"].format(newtime))

@client.Command(command="LoveTimeList")
async def lovetimelist(event):
    await event.edit(client.STRINGS["wait"])
    times = event.client.DB.get_key("LOVETIME_LIST") or []
    if not times:
        return await event.edit(client.getstrings(STRINGS)["emptytime"])
    text = client.getstrings(STRINGS)["listtime"]
    row = 1
    for repeat in times:
        text += f"**{row} -** `{repeat}`\n"
        row += 1
    await event.edit(text)

@client.Command(command="CleanLoveTimeList")
async def cleanlovetimes(event):
    await event.edit(client.STRINGS["wait"])
    times = event.client.DB.get_key("LOVETIME_LIST") or []
    if not times:
        return await event.edit(client.getstrings(STRINGS)["aemptytime"])
    event.client.DB.del_key("LOVETIME_LIST")
    await event.edit(client.getstrings(STRINGS)["cleantime"])

def _markdown(message):
    """Text or caption of a saved message, keeping its formatting."""
    value = message.text or message.caption or ""
    return getattr(value, "markdown", value)

async def autolove():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        jtime = datetime.now()
        times = sinclient.DB.get_key("LOVETIME_LIST") or []
        if jtime.strftime("%H:%M") not in times: continue
        lmode = sinclient.DB.get_key("LOVE_MODE") or "OFF"
        if lmode != "ON": continue
        mlove = sinclient.DB.get_key("LOVE_MESSAGE") or {}
        loves = sinclient.DB.get_key("LOVE_LIST") or []
        if not mlove: continue
        getmsg = await sinclient.get_messages(int(mlove["chat_id"]), ids=int(mlove["msg_id"]))
        if not getmsg or getattr(getmsg, "empty", False): continue
        for love in loves:
            try:
                info = await sinclient.get_entity(int(love))
                text = await add_items(_markdown(getmsg), time=True, user=info)
                await sinclient.send_copy(int(love), getmsg, text=text)
            except Exception as error:
                client.LOGS.warning("Love send to %s failed: %s", love, error)

client.scheduler.add_job(autolove, "cron", minute="*/1")