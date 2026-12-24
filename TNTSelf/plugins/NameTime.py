from TNTSelf import client
from .ManageTime import namechanger, load_cfg, save_cfg, render, too_long, MAX_ITEMS

__NAME__ = "Name Time"
__INFO__ = {
    "Help": "To Setting Your Name Times",
    "Commands": {
        "{CMD}Name <On-Off>": {
            "Help": "To Turn On-Off Name Mode"
        },
        "{CMD}NewName <Text>": {
            "Help": "To Add Name",
            "Input": {
                "<Text>": "Text For Add"
            },
            "Note": "Use ( / ) To Split First And Last Name. Variables Like TIME, DATE, TIME12, GDATE, HEART And RANDOM{a,b} Are Replaced On Every Update. Maximum 50 Items."
        },
        "{CMD}DelName <Text-Number>": {
            "Help": "To Delete Name By Its Text Or Its Number In The List",
            "Input": {
                "<Text-Number>": "Text Or Number For Delete"
            }
        },
        "{CMD}NameList": {
            "Help": "To Get Name List With Live Preview"
        },
        "{CMD}CleanNameList": {
            "Help": "To Clean Name List"
        },
        "{CMD}NameNext": {
            "Help": "To Apply The Next Name Right Now",
            "Note": "More Controls (Interval, Order, Quiet Hours, Restore): See The Manage Time Plugin."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Name Mode Has Been {}!**",
    "newnot": "**{STR} The Name** ( `{}` ) **Already In Name List!**",
    "newadd": "**{STR} The Name** ( `{}` ) **Added To Name List!**",
    "full": "**{STR} The Name List Is Full!**",
    "long": "**{STR} The Name Is Too Long!** Each Part May Have At Most 64 Characters.",
    "delnot": "**{STR} The Name** ( `{}` ) **Not In Name List!**",
    "del": "**{STR} The Name** ( `{}` ) **Deleted From Name List!**",
    "empty": "**{STR} The Name List Is Empty!**",
    "list": "**{STR} The Name List:**\n\n",
    "aempty": "**{STR} The Name List Is Already Empty!**",
    "clean": "**{STR} The Name List Is Cleaned!**",
    "next": "**{STR} The Name Was Updated:**\n\n{}",
    "nonext": "**{STR} The Name Was Not Updated:** `{}`",
}

KEY = "NAME_LIST"
KIND = "name"


@client.Command(command="Name (On|Off)")
async def namemode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("NAME_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))
    cfg = load_cfg(event.client.DB)
    cfg[KIND]["next"] = 0
    save_cfg(event.client.DB, cfg)
    await namechanger(only=event.client.me.id)


@client.Command(command="NewName (.*)")
async def addname(event):
    await event.edit(client.STRINGS["wait"])
    items = event.client.DB.get_key(KEY) or []
    new = str(event.pattern_match.group(1)).strip()
    if new in items:
        return await event.edit(client.getstrings(STRINGS)["newnot"].format(new))
    if len(items) >= MAX_ITEMS:
        return await event.edit(client.getstrings(STRINGS)["full"])
    cfg = load_cfg(event.client.DB)
    sample = await render(event.client.DB, event.client.me.id, cfg, new)
    if too_long(KIND, sample, event.client):
        return await event.edit(client.getstrings(STRINGS)["long"])
    items.append(new)
    event.client.DB.set_key(KEY, items)
    await event.edit(client.getstrings(STRINGS)["newadd"].format(new) + "\n\n" + sample)
    await namechanger(only=event.client.me.id)


@client.Command(command="DelName (.*)")
async def delname(event):
    await event.edit(client.STRINGS["wait"])
    items = event.client.DB.get_key(KEY) or []
    target = str(event.pattern_match.group(1)).strip()
    if target not in items and target.isdigit() and 1 <= int(target) <= len(items):
        target = items[int(target) - 1]
    if target not in items:
        return await event.edit(client.getstrings(STRINGS)["delnot"].format(target))
    items.remove(target)
    event.client.DB.set_key(KEY, items)
    await event.edit(client.getstrings(STRINGS)["del"].format(target))
    await namechanger(only=event.client.me.id)


@client.Command(command="NameList")
async def namelist(event):
    await event.edit(client.STRINGS["wait"])
    items = event.client.DB.get_key(KEY) or []
    if not items:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    cfg = load_cfg(event.client.DB)
    current = cfg[KIND].get("index", -1)
    text = client.getstrings(STRINGS)["list"]
    for row, item in enumerate(items):
        marker = "▶️ " if row == current else ""
        preview = await render(event.client.DB, event.client.me.id, cfg, item)
        text += f"**{row + 1} -** {marker}`{item}`\n    ↳ {preview}\n"
    await event.edit(text[:4000])


@client.Command(command="CleanNameList")
async def cleannames(event):
    await event.edit(client.STRINGS["wait"])
    items = event.client.DB.get_key(KEY) or []
    if not items:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key(KEY)
    cfg = load_cfg(event.client.DB)
    cfg[KIND]["index"] = -1
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["clean"])


@client.Command(command="NameNext")
async def namenext(event):
    await event.edit(client.STRINGS["wait"])
    result = await namechanger(only=event.client.me.id, force=True)
    status, detail = result.get(event.client.me.id, ("empty", ""))
    if status in ("updated", "same"):
        return await event.edit(client.getstrings(STRINGS)["next"].format(detail))
    reason = {"empty": "the list is empty", "flood": f"flood wait {detail}s"}.get(status, detail or status)
    await event.edit(client.getstrings(STRINGS)["nonext"].format(reason))
