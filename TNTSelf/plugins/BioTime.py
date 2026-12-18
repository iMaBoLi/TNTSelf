from TNTSelf import client
from .ManageTime import biochanger, load_cfg, save_cfg, render, too_long, MAX_ITEMS

__NAME__ = "Bio Time"
__INFO__ = {
    "Help": "To Setting Your Bio Times",
    "Commands": {
        "{CMD}Bio <On-Off>": {
            "Help": "To Turn On-Off Bio Mode"
        },
        "{CMD}NewBio <Text>": {
            "Help": "To Add Bio",
            "Input": {
                "<Text>": "Text For Add"
            },
            "Note": "Variables like TIME, DATE, TIME12, GDATE, HEART and RANDOM{a,b} are replaced on every update. Maximum 50 items."
        },
        "{CMD}DelBio <Text-Number>": {
            "Help": "To Delete Bio By Its Text Or Its Number In The List",
            "Input": {
                "<Text-Number>": "Text Or Number For Delete"
            }
        },
        "{CMD}BioList": {
            "Help": "To Get Bio List With Live Preview"
        },
        "{CMD}CleanBioList": {
            "Help": "To Clean Bio List"
        },
        "{CMD}BioNext": {
            "Help": "To Apply The Next Bio Right Now",
            "Note": "More controls (interval, order, quiet hours, restore): see the Manage Time plugin."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Bio Mode Has Been {}!**",
    "newnot": "**{STR} The Bio** ( `{}` ) **Already In Bio List!**",
    "newadd": "**{STR} The Bio** ( `{}` ) **Added To Bio List!**",
    "full": "**{STR} The Bio List Is Full!**",
    "long": "**{STR} The Bio Is Too Long!** The limit is 70 characters (140 with Telegram Premium).",
    "delnot": "**{STR} The Bio** ( `{}` ) **Not In Bio List!**",
    "del": "**{STR} The Bio** ( `{}` ) **Deleted From Bio List!**",
    "empty": "**{STR} The Bio List Is Empty!**",
    "list": "**{STR} The Bio List:**\n\n",
    "aempty": "**{STR} The Bio List Is Already Empty!**",
    "clean": "**{STR} The Bio List Is Cleaned!**",
    "next": "**{STR} The Bio Was Updated:**\n\n{}",
    "nonext": "**{STR} The Bio Was Not Updated:** `{}`",
}

KEY = "BIO_LIST"
KIND = "bio"


@client.Command(command="Bio (On|Off)")
async def biomode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("BIO_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))
    cfg = load_cfg(event.client.DB)
    cfg[KIND]["next"] = 0
    save_cfg(event.client.DB, cfg)
    await biochanger(only=event.client.me.id)


@client.Command(command="NewBio (.*)")
async def addbio(event):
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
    await biochanger(only=event.client.me.id)


@client.Command(command="DelBio (.*)")
async def delbio(event):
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
    await biochanger(only=event.client.me.id)


@client.Command(command="BioList")
async def biolist(event):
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


@client.Command(command="CleanBioList")
async def cleanbios(event):
    await event.edit(client.STRINGS["wait"])
    items = event.client.DB.get_key(KEY) or []
    if not items:
        return await event.edit(client.getstrings(STRINGS)["aempty"])
    event.client.DB.del_key(KEY)
    cfg = load_cfg(event.client.DB)
    cfg[KIND]["index"] = -1
    save_cfg(event.client.DB, cfg)
    await event.edit(client.getstrings(STRINGS)["clean"])


@client.Command(command="BioNext")
async def bionext(event):
    await event.edit(client.STRINGS["wait"])
    result = await biochanger(only=event.client.me.id, force=True)
    status, detail = result.get(event.client.me.id, ("empty", ""))
    if status in ("updated", "same"):
        return await event.edit(client.getstrings(STRINGS)["next"].format(detail))
    reason = {"empty": "the list is empty", "flood": f"flood wait {detail}s"}.get(status, detail or status)
    await event.edit(client.getstrings(STRINGS)["nonext"].format(reason))
