import time

from TNTSelf import client


def _kind(message):
    for attr in ("photo", "video", "voice", "audio", "document", "sticker", "animation", "video_note", "poll", "location", "contact"):
        if getattr(message, attr, None):
            return attr
    return "text"

__NAME__ = "Save"
__INFO__ = {
    "Help": "To Save Your Contents In Backup Channel!",
    "Commands": {
        "{CMD}Save <Name>": {
            "Help": "To Save Your Content White Name",
            "Input": {
                "<Name>": "Name For Content"
            }
        },
        "{CMD}Delete <Name>": {
            "Help": "To Delete Your Saved Content White Name",
            "Input": {
                "<Name>": "Name For Content"
            }
        },
        "{CMD}Get <Name>": {
            "Help": "To Get Your Saved Content White Name",
            "Input": {
                "<Name>": "Name For Content"
            }
        },
        "{CMD}SaveRename <Old>|<New>": {"Help": "Rename A Saved Content"},
        "{CMD}SaveSearch <Text>": {"Help": "Search Saved Contents By Name"},
        "{CMD}SaveInfo <Name>": {"Help": "Show Type / Date / Source Of A Saved Content"},
        "{CMD}SaveSend <Name> [Chat]": {"Help": "Send A Saved Content To Another Chat (ID / @username). Default: This Chat"},
        "{CMD}SaveList": {
            "Help": "To Getting Saved Content List"
        },
        "{CMD}CleanSaveList": {
            "Help": "To Clean Saved Content List"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notall": "**{STR} The Message White Name** ( `{}` ) **Already In Saves List!**",
    "save": "**{STR} The Message White Name** ( `{}` ) **Is Saved!**",
    "notin": "**{STR} The Message White Name** ( `{}` ) **Is Not In Saves List!**",
    "del": "**{STR} The Message White Name** ( `{}` ) **Deleted From Saves List!**",
    "notav": "**{STR} The Message White Name** ( `{}` ) **Is Not Available!**",
    "empty": "**{STR} The Saves List Is Empty!**",
    "list": "**{STR} The List Of Your Saves:**\n\n",
    "aempty": "**{STR} The Saves List Is Already Empty!**",
    "clean": "**{STR} The Saves List Has Been Cleaned!**"
}

@client.Command(command="Save(?: (.*))?")
async def savesaves(event):
    await event.edit(client.STRINGS["wait"])
    name = (event.pattern_match.group(1) or "").strip()
    if reply:= event.checkReply():
        return await event.edit(reply)
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if not name:  # auto name
        n = len(saves) + 1
        while f"Save{n}" in saves:
            n += 1
        name = f"Save{n}"
    if name in saves:
        return await event.edit(client.getstrings(STRINGS)["notall"].format(name))
    info = await event.reply_message.save()
    if isinstance(info, dict):
        info = dict(info)
        info["date"] = int(time.time())
        info["type"] = _kind(event.reply_message)
    saves.update({name: info})
    event.client.DB.set_key("SAVED_LIST", saves)
    await event.edit(client.getstrings(STRINGS)["save"].format(name))

@client.Command(command="Delete (.*)$")
async def delsaves(event):
    await event.edit(client.STRINGS["wait"])
    name = event.pattern_match.group(1)
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if name not in saves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(name))
    del saves[name]
    event.client.DB.set_key("SAVED_LIST", saves)
    await event.edit(client.getstrings(STRINGS)["del"].format(name))

@client.Command(command="Get (.*)$")
async def getsaves(event):
    await event.edit(client.STRINGS["wait"])
    name = event.pattern_match.group(1)
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if name not in saves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(name))
    info = saves[name]
    try:
        message = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        if not message or getattr(message, "empty", False):
            raise LookupError("Saved Message Is Gone")
        await event.client.send_copy(event.chat_id, message)
        await event.delete()
    except Exception:
        await event.edit(client.getstrings(STRINGS)["notav"].format(name))
        
@client.Command(command="SaveList")
async def savelist(event):
    await event.edit(client.STRINGS["wait"])
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if not saves:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    text = client.getstrings(STRINGS)["list"]
    row = 1
    for save in saves:
        text += f"**{row} -** `{save}`\n"
        row += 1
    await event.edit(text)

@client.Command(command="CleanSaveList")
async def cleansaves(event):
    await event.edit(client.STRINGS["wait"])
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if not saves:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key("SAVED_LIST")
    await event.edit(client.getstrings(STRINGS)["clean"])


async def _fetch(event, info):
    message = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    if not message or getattr(message, "empty", False):
        raise LookupError("gone")
    return message


@client.Command(command=r"SaveRename (.+)\|(.+)")
async def saverename(event):
    old, new = event.pattern_match.group(1).strip(), event.pattern_match.group(2).strip()
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if old not in saves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(old))
    if new in saves:
        return await event.edit(client.getstrings(STRINGS)["notall"].format(new))
    saves[new] = saves.pop(old)
    event.client.DB.set_key("SAVED_LIST", saves)
    await event.edit(f"**֍ Renamed** `{old}` → `{new}`")


@client.Command(command=r"SaveSearch (.+)")
async def savesearch(event):
    query = event.pattern_match.group(1).strip().lower()
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    found = [n for n in saves if query in str(n).lower()]
    await event.edit(("**֍ Results:**\n\n" + "\n".join(f"• `{n}`" for n in found[:60])) if found else "**֍ Nothing Found.**")


@client.Command(command=r"SaveInfo (.+)")
async def saveinfo(event):
    name = event.pattern_match.group(1).strip()
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if name not in saves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(name))
    info = saves[name] if isinstance(saves[name], dict) else {}
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(info["date"])) if info.get("date") else "?"
    await event.edit(f"**֍ {name}**\n\n**֍ Type:** `{info.get('type', '?')}`\n**֍ Saved:** `{when}`\n"
                     f"**Chat:** `{info.get('chat_id', '?')}`  **Msg:** `{info.get('msg_id', '?')}`")


@client.Command(command=r"SaveSend (\S+)(?: (\S+))?")
async def savesend(event):
    await event.edit(client.STRINGS["wait"])
    name, target = event.pattern_match.group(1), event.pattern_match.group(2)
    saves = event.client.DB.get_key("SAVED_LIST") or {}
    if name not in saves:
        return await event.edit(client.getstrings(STRINGS)["notin"].format(name))
    try:
        if target and target.lstrip("-").isdigit():
            target = int(target)
        message = await _fetch(event, saves[name])
        await event.client.send_copy(target or event.chat_id, message)
        await event.delete() if not target else await event.edit(f"**֍ Sent** `{name}` → `{target}`")
    except Exception:
        await event.edit(client.getstrings(STRINGS)["notav"].format(name))
