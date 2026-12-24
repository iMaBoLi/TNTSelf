from TNTSelf import client
from TNTSelf.functions import signing
from TNTSelf.theme import Raw, untouched

__NAME__ = "Sign"
__INFO__ = {
    "Help": "To Sign A Text On Your Messages!",
    "Commands": {
        "{CMD}Sign <On-Off>": {"Help": "To Turn On-Off Sign Mode"},
        "{CMD}SetSign <Text>": {
            "Help": "To Set Sign Text", "Input": {"<Text>": "Sign Text"},
            "Reply": ["Text"], "Vars": signing.VARIABLES,
            "Note": "Reply To A Message To Keep Its Bold, Links And Other Formatting.",
        },
        "{CMD}DelSign": {"Help": "To Delete Sign Text"},
        "{CMD}AddSign <Name> <Text>": {"Help": "To Save A Named Sign ( Text Or Reply )", "Reply": ["Text"]},
        "{CMD}UseSign <Name>": {"Help": "To Use A Saved Sign As Your Sign"},
        "{CMD}RemSign <Name>": {"Help": "To Remove A Saved Sign"},
        "{CMD}SignList": {"Help": "To Getting Saved Signs"},
        "{CMD}ChatSign <Name-Off-Default>": {"Help": "To Set A Different Sign Or No Sign For This Chat"},
        "{CMD}SignPos <Top-Bottom>": {"Help": "To Put The Sign Above Or Below The Message"},
        "{CMD}SignGap <0-5>": {"Help": "To Set Empty Lines Between Message And Sign"},
        "{CMD}SignScope <All-Private-Group>": {"Help": "To Choose Where Messages Are Signed"},
        "{CMD}SignRandom <On-Off>": {"Help": "To Use A Random Saved Sign For Each Message"},
        "{CMD}SignMedia <On-Off>": {"Help": "To Sign Media Captions Too"},
        "{CMD}SignSkip <Prefix-Off>": {"Help": "Messages Starting With This Prefix Are Not Signed"},
        "{CMD}SignNow": {"Help": "To Sign One Of Your Messages By Hand", "Reply": ["Message"]},
        "{CMD}SignTest": {"Help": "To See A Preview Of Your Sign"},
        "{CMD}SignInfo": {"Help": "To Getting Sign Settings"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Sign Mode Has Been {}!**",
    "setsign": "**{STR} The Sign Text Was Saved!**",
    "delsign": "**{STR} The Sign Text Has Been Removed!**",
    "notext": "**{STR} Please Enter A Text Or Reply To A Text Message!**",
    "nosign": "**{STR} The Sign Text Is Not Saved!**",
    "add": "**{STR} The Sign** ( `{}` ) **Was Saved!**",
    "use": "**{STR} The Sign** ( `{}` ) **Is Your Sign Now!**",
    "rem": "**{STR} The Sign** ( `{}` ) **Has Been Removed!**",
    "notfound": "**{STR} The Sign** ( `{}` ) **Is Not Found!**",
    "empty": "**{STR} The Sign List Is Empty!**",
    "list": "**{STR} The Sign List:**\n\n",
    "chat": "**{STR} The Sign Of This Chat Was Set To** ( `{}` )",
    "set": "**{STR} The Sign {} Was Set To** ( `{}` )",
    "cannot": "**{STR} This Message Cannot Be Signed!**",
    "info": "**{STR} Sign Settings:**\n\n**Mode:** ( `{}` )\n**Position:** ( `{}` )\n**Gap:** ( `{}` )\n**Scope:** ( `{}` )\n**Random:** ( `{}` )\n**Media:** ( `{}` )\n**Skip Prefix:** ( `{}` )\n**Saved Signs:** ( `{}` )\n**Chats With Own Setting:** ( `{}` )",
}

DEFAULTS = {"position": "bottom", "gap": 1, "scope": "all", "random": False, "media": True,
            "skip": "", "chats": {}}


def config(db):
    return {**DEFAULTS, **(db.get_key("SIGN_CFG") or {})}


def save(db, **changes):
    db.set_key("SIGN_CFG", {**config(db), **changes})


def saved(db):
    return db.get_key("SIGN_LIST") or {}


def text(name):
    return client.getstrings(STRINGS)[name]


def template_for(db, chat_id):
    """The sign text for a chat, or None when this chat is not signed."""
    cfg = config(db)
    own = cfg["chats"].get(str(chat_id))
    if own == "off":
        return None
    if own and own in saved(db):
        return saved(db)[own]
    if cfg["random"] and saved(db):
        return signing.pick(list(saved(db).values()))
    value = db.get_key("SIGN_TEXT")
    return str(value) if value not in (None, "") else None


@client.Command(command="Sign (On|Off)")
async def signmode(event):
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SIGN_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(text("change").format(showchange))


@client.Command(command=r"SetSign(?:\s+([\s\S]+))?")
async def setsign(event):
    value = signing.reply_source(event)
    if not value:
        return await event.edit(text("notext"))
    event.client.DB.set_key("SIGN_TEXT", value)
    await event.edit(text("setsign"))


@client.Command(command="DelSign")
async def delsign(event):
    event.client.DB.del_key("SIGN_TEXT")
    await event.edit(text("delsign"))


@client.Command(command=r"AddSign (\S+)(?:\s+([\s\S]+))?")
async def addsign(event):
    name = event.pattern_match.group(1).lower()
    value = (event.pattern_match.group(2) or "").strip()
    if not value and event.reply_message:
        value = signing.markdown_of(event.reply_message)
    if not value or name in ("off", "default"):
        return await event.edit(text("notext"))
    signs = saved(event.client.DB)
    signs[name] = value
    event.client.DB.set_key("SIGN_LIST", signs)
    await event.edit(text("add").format(name))


@client.Command(command=r"UseSign (\S+)")
async def usesign(event):
    name = event.pattern_match.group(1).lower()
    if name not in saved(event.client.DB):
        return await event.edit(text("notfound").format(name))
    event.client.DB.set_key("SIGN_TEXT", saved(event.client.DB)[name])
    await event.edit(text("use").format(name))


@client.Command(command=r"RemSign (\S+)")
async def remsign(event):
    name = event.pattern_match.group(1).lower()
    signs = saved(event.client.DB)
    if signs.pop(name, None) is None:
        return await event.edit(text("notfound").format(name))
    event.client.DB.set_key("SIGN_LIST", signs)
    await event.edit(text("rem").format(name))


@client.Command(command="SignList")
async def signlist(event):
    signs = saved(event.client.DB)
    if not signs:
        return await event.edit(text("empty"))
    rows = [f"**{row} -** `{name}` : {value[:80]}" for row, (name, value) in enumerate(signs.items(), 1)]
    await event.edit((text("list") + "\n".join(rows))[:4000])


@client.Command(command=r"ChatSign (\S+)")
async def chatsign(event):
    name = event.pattern_match.group(1).lower()
    chats = config(event.client.DB)["chats"]
    if name == "default":
        chats.pop(str(event.chat_id), None)
    elif name == "off" or name in saved(event.client.DB):
        chats[str(event.chat_id)] = name
    else:
        return await event.edit(text("notfound").format(name))
    save(event.client.DB, chats=chats)
    await event.edit(text("chat").format(name.title()))


@client.Command(command=r"SignPos (Top|Bottom)")
async def signpos(event):
    value = event.pattern_match.group(1).lower()
    save(event.client.DB, position=value)
    await event.edit(text("set").format("Position", value.title()))


@client.Command(command=r"SignGap ([0-5])")
async def signgap(event):
    value = int(event.pattern_match.group(1))
    save(event.client.DB, gap=value)
    await event.edit(text("set").format("Gap", value))


@client.Command(command=r"SignScope (All|Private|Group)")
async def signscope(event):
    value = event.pattern_match.group(1).lower()
    save(event.client.DB, scope=value)
    await event.edit(text("set").format("Scope", value.title()))


@client.Command(command=r"Sign(Random|Media) (On|Off)")
async def signswitch(event):
    name = event.pattern_match.group(1).lower()
    on = event.pattern_match.group(2).lower() == "on"
    save(event.client.DB, **{name: on})
    await event.edit(text("set").format(name.title(), "On" if on else "Off"))


@client.Command(command=r"SignSkip (\S+)")
async def signskip(event):
    value = event.pattern_match.group(1)
    save(event.client.DB, skip="" if value.lower() == "off" else value)
    await event.edit(text("set").format("Skip Prefix", value))


@client.Command(command="SignNow")
async def signnow(event):
    message = event.reply_message
    if not message:
        return await event.edit(client.STRINGS["replytext"])
    value = template_for(event.client.DB, event.chat_id) or event.client.DB.get_key("SIGN_TEXT")
    if not value:
        return await event.edit(text("nosign"))
    if not message.outgoing or not signing.can_sign(message):
        return await event.edit(text("cannot"))
    cfg = config(event.client.DB)
    await signing.apply(message, await signing.render(message, str(value)), cfg["position"], cfg["gap"])
    await event.delete()


@client.Command(command="SignTest")
async def signtest(event):
    value = template_for(event.client.DB, event.chat_id)
    if not value:
        return await event.edit(text("nosign"))
    cfg = config(event.client.DB)
    sign = await signing.render(event, value)
    with untouched():
        await event.edit(Raw(signing.join("This Is A Sample Message.", sign, cfg["position"], cfg["gap"])))


@client.Command(command="SignInfo")
async def signinfo(event):
    cfg = config(event.client.DB)
    await event.edit(text("info").format(
        event.client.DB.get_key("SIGN_MODE") or "OFF", cfg["position"].title(), cfg["gap"],
        cfg["scope"].title(), "On" if cfg["random"] else "Off", "On" if cfg["media"] else "Off",
        cfg["skip"] or "Off", len(saved(event.client.DB)), len(cfg["chats"])))


@client.Command(allowedits=False, checkCmd=True)
async def autosign(event):
    db = event.client.DB
    if (db.get_key("SIGN_MODE") or "OFF") != "ON" or not signing.can_sign(event):
        return
    cfg = config(db)
    if (cfg["scope"] == "private" and not event.is_private) or (cfg["scope"] == "group" and not event.is_group):
        return
    if event.is_ch and (db.get_key("CHSIGN_MODE") or "OFF") == "ON":
        return  # Channel Sign handles channel posts.
    if event.media and not event.text and not cfg["media"]:
        return
    if cfg["skip"] and signing.markdown_of(event).startswith(cfg["skip"]):
        return
    template = template_for(db, event.chat_id)
    if not template or not await signing.album_leader(event):
        return
    await signing.apply(event, await signing.render(event, template), cfg["position"], cfg["gap"])
