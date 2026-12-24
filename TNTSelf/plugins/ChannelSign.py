import asyncio
import time

from pyrogram import enums

from TNTSelf import client
from TNTSelf.functions import signing
from TNTSelf.theme import Raw, untouched

__NAME__ = "Channel Sign"
__INFO__ = {
    "Help": "To Manage Sign Text For Your Channel Posts!",
    "Commands": {
        "{CMD}ChSign <On-Off>": {"Help": "To Turn On-Off Channel Sign Message"},
        "{CMD}SetChSign <Text>": {
            "Help": "To Set Channel Sign Message ( Text Or Reply )", "Reply": ["Text"],
            "Vars": signing.VARIABLES, "Note": "Send It In The Channel.",
        },
        "{CMD}AddChSign <Text>": {"Help": "To Add One More Sign, Each Post Gets A Random One", "Reply": ["Text"]},
        "{CMD}GetChSign": {"Help": "To Getting The Sign And Settings Of This Channel"},
        "{CMD}DelChSign": {"Help": "To Delete Channel Sign Message"},
        "{CMD}CopyChSign <ChatID-UserName>": {"Help": "To Copy The Sign Of Another Channel Here"},
        "{CMD}SetChSignAll <Text>": {"Help": "To Set A Sign For All Channels You Manage", "Reply": ["Text"]},
        "{CMD}DelChSignAll": {"Help": "To Delete The Sign Of All Channels"},
        "{CMD}ChSignHere <On-Off>": {"Help": "To Turn On-Off Signing Only In This Channel"},
        "{CMD}ChSignPos <Top-Bottom>": {"Help": "To Put The Sign Above Or Below Posts Of This Channel"},
        "{CMD}ChSignGap <0-5>": {"Help": "To Set Empty Lines Between Post And Sign"},
        "{CMD}ChSignFilter <All-Text-Media>": {"Help": "To Choose Which Posts Are Signed"},
        "{CMD}ChSignSkip <Word-Off>": {"Help": "Posts Containing This Word Are Not Signed"},
        "{CMD}ChSignNum <Number>": {"Help": "To Set The Number Of The Next Post ( POSTNUM )"},
        "{CMD}ChSignOld <Count>": {"Help": "To Sign The Last Posts Of This Channel", "Input": {"<Count>": "Posts ( 1-200 )"}},
        "{CMD}ChSignTest": {"Help": "To See A Preview Of The Channel Sign"},
        "{CMD}ChSignList": {"Help": "To Getting Channel Sign List"},
        "{CMD}CleanChSignList": {"Help": "To Cleaning Channel Sign List"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Channel Sign Mode Has Been {}!**",
    "setchsign": "**{STR} The Sign Message For This Channel Was Saved!**",
    "addchsign": "**{STR} The Sign Was Added! This Channel Has** ( `{}` ) **Signs.**",
    "notext": "**{STR} Please Enter A Text Or Reply To A Text Message!**",
    "notsave": "**{STR} The Sign Message For This Channel Is Not Saved!**",
    "delchsign": "**{STR} The Sign Message For This Channel Has Been Removed!**",
    "copy": "**{STR} The Sign Of That Channel Was Copied Here!**",
    "setall": "**{STR} The Sign Message For All Channels Was Saved!**",
    "delall": "**{STR} The Sign Message For All Channels Has Been Removed!**",
    "here": "**{STR} The Channel Sign In This Channel Has Been {}!**",
    "set": "**{STR} The Channel Sign {} Was Set To** ( `{}` )",
    "info": "**{STR} Channel Sign Settings:**\n\n**Signs:** ( `{}` )\n**Here:** ( `{}` )\n**Position:** ( `{}` )\n**Gap:** ( `{}` )\n**Filter:** ( `{}` )\n**Skip Word:** ( `{}` )\n**Next Number:** ( `{}` )\n\n**{STR} Sign:**\n{}",
    "old": "**{STR} Signing The Last Posts ...**",
    "olddone": "**{STR}** ( `{}` ) **Posts Were Signed!**",
    "empty": "**{STR} The Channel Sign List Is Empty!**",
    "list": "**{STR} The Channel Sign List:**\n\n",
    "aempty": "**{STR} The Channel Sign List Is Already Empty**",
    "clean": "**{STR} The Channel Sign List Has Been Cleaned!**",
}

DEFAULTS = {"off": False, "position": "bottom", "gap": 1, "filter": "all", "skip": "", "number": 1}
# chat_id -> (may edit posts, checked at)
RIGHTS = {}


def text(name):
    return client.getstrings(STRINGS)[name]


def signs(db):
    # JSON keys are strings, so chats are always looked up by str(chat_id).
    return db.get_key("CHSIGN_CHATS") or {}


def options(db, chat_id):
    return {**DEFAULTS, **(db.get_key("CHSIGN_CFG") or {}).get(str(chat_id), {})}


def set_option(db, chat_id, **changes):
    data = db.get_key("CHSIGN_CFG") or {}
    data[str(chat_id)] = {**data.get(str(chat_id), {}), **changes}
    db.set_key("CHSIGN_CFG", data)


def as_list(value):
    if not value:
        return []
    return value if isinstance(value, list) else [value]


def sign_of(db, chat_id):
    return signs(db).get(str(chat_id)) or db.get_key("CHSIGN_ALL")


async def can_manage(app, chat_id):
    cached = RIGHTS.get((app.me.id, chat_id))
    if cached and time.time() - cached[1] < 600:
        return cached[0]
    try:
        member = await app.get_chat_member(chat_id, "me")
        allowed = member.status == enums.ChatMemberStatus.OWNER or bool(
            member.status == enums.ChatMemberStatus.ADMINISTRATOR
            and member.privileges and member.privileges.can_edit_messages)
    except Exception:
        allowed = False
    RIGHTS[(app.me.id, chat_id)] = (allowed, time.time())
    return allowed


def wanted(message, cfg):
    if cfg["off"] or not signing.can_sign(message):
        return False
    if (cfg["filter"] == "text" and not message.text) or (cfg["filter"] == "media" and message.text):
        return False
    return not (cfg["skip"] and cfg["skip"].lower() in signing.markdown_of(message).lower())


async def sign_post(message, db, cfg):
    template = signing.pick(sign_of(db, message.chat_id))
    number = None
    if "POSTNUM" in template:
        number = options(db, message.chat_id)["number"]
        set_option(db, message.chat_id, number=number + 1)
    sign = await signing.render(message, template, number)
    await signing.apply(message, sign, cfg["position"], cfg["gap"])


async def channel_only(event):
    if not event.is_ch:
        await event.edit(client.STRINGS["only"]["Channel"])
        return False
    return True


@client.Command(command="ChSign (On|Off)")
async def chsignmode(event):
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("CHSIGN_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(text("change").format(showchange))


@client.Command(command=r"(Set|Add)ChSign(?:\s+([\s\S]+))?")
async def setchsign(event):
    if not await channel_only(event):
        return
    value = (event.pattern_match.group(2) or "").strip()
    if not value and event.reply_message:
        value = signing.markdown_of(event.reply_message)
    if not value:
        return await event.edit(text("notext"))
    data = signs(event.client.DB)
    adding = event.pattern_match.group(1).lower() == "add"
    data[str(event.chat_id)] = as_list(data.get(str(event.chat_id))) + [value] if adding else value
    event.client.DB.set_key("CHSIGN_CHATS", data)
    if adding:
        return await event.edit(text("addchsign").format(len(data[str(event.chat_id)])))
    await event.edit(text("setchsign"))


@client.Command(command="DelChSign")
async def delchsign(event):
    if not await channel_only(event):
        return
    data = signs(event.client.DB)
    if data.pop(str(event.chat_id), None) is None:
        return await event.edit(text("notsave"))
    event.client.DB.set_key("CHSIGN_CHATS", data)
    await event.edit(text("delchsign"))


@client.Command(command=r"CopyChSign (\S+)", chatid=True)
async def copychsign(event):
    if not await channel_only(event):
        return
    data = signs(event.client.DB)
    if str(event.chatid) not in data:
        return await event.edit(text("notsave"))
    data[str(event.chat_id)] = data[str(event.chatid)]
    event.client.DB.set_key("CHSIGN_CHATS", data)
    await event.edit(text("copy"))


@client.Command(command=r"SetChSignAll(?:\s+([\s\S]+))?")
async def setchsignall(event):
    value = signing.reply_source(event)
    if not value:
        return await event.edit(text("notext"))
    event.client.DB.set_key("CHSIGN_ALL", value)
    await event.edit(text("setall"))


@client.Command(command="DelChSignAll")
async def delchsignall(event):
    event.client.DB.del_key("CHSIGN_ALL")
    await event.edit(text("delall"))


@client.Command(command="ChSignHere (On|Off)")
async def chsignhere(event):
    if not await channel_only(event):
        return
    on = event.pattern_match.group(1).lower() == "on"
    set_option(event.client.DB, event.chat_id, off=not on)
    await event.edit(text("here").format(client.STRINGS["On"] if on else client.STRINGS["Off"]))


@client.Command(command=r"ChSign(Pos|Gap|Filter|Skip|Num) (\S+)")
async def chsignoption(event):
    if not await channel_only(event):
        return
    name = event.pattern_match.group(1).lower()
    value = event.pattern_match.group(2)
    low = value.lower()
    if name == "pos" and low in ("top", "bottom"):
        set_option(event.client.DB, event.chat_id, position=low)
    elif name == "gap" and low in ("0", "1", "2", "3", "4", "5"):
        set_option(event.client.DB, event.chat_id, gap=int(low))
    elif name == "filter" and low in ("all", "text", "media"):
        set_option(event.client.DB, event.chat_id, filter=low)
    elif name == "skip":
        set_option(event.client.DB, event.chat_id, skip="" if low == "off" else value)
    elif name == "num" and low.isdigit():
        set_option(event.client.DB, event.chat_id, number=int(low))
    else:
        return await event.edit(text("notext"))
    title = {"pos": "Position", "num": "Number"}.get(name, name.title())
    await event.edit(text("set").format(title, value))


@client.Command(command="GetChSign")
async def getchsign(event):
    if not await channel_only(event):
        return
    values = as_list(sign_of(event.client.DB, event.chat_id))
    if not values:
        return await event.edit(text("notsave"))
    cfg = options(event.client.DB, event.chat_id)
    body = "\n\n".join(values)
    await event.edit(text("info").format(
        len(values), "Off" if cfg["off"] else "On", cfg["position"].title(), cfg["gap"],
        cfg["filter"].title(), cfg["skip"] or "Off", cfg["number"], body[:3000]))


@client.Command(command="ChSignTest")
async def chsigntest(event):
    if not await channel_only(event):
        return
    template = signing.pick(sign_of(event.client.DB, event.chat_id))
    if not template:
        return await event.edit(text("notsave"))
    cfg = options(event.client.DB, event.chat_id)
    sign = await signing.render(event, template, cfg["number"])
    with untouched():
        await event.edit(Raw(signing.join("This Is A Sample Post.", sign, cfg["position"], cfg["gap"])))


@client.Command(command=r"ChSignOld (\d+)")
async def chsignold(event):
    if not await channel_only(event):
        return
    if not sign_of(event.client.DB, event.chat_id):
        return await event.edit(text("notsave"))
    count = max(1, min(int(event.pattern_match.group(1)), 200))
    await event.edit(text("old"))
    cfg = options(event.client.DB, event.chat_id)
    plain = [value.replace("*", "").replace("_", "").strip() for value in as_list(sign_of(event.client.DB, event.chat_id))]
    posts = [m async for m in event.client.get_chat_history(event.chat_id, limit=count + 1) if m.id != event.id]
    signed = 0
    groups = set()
    for post in reversed(posts[:count]):
        if post.service or not wanted(post, cfg):
            continue
        current = str(post.text or post.caption or "")
        if any(value and value in current for value in plain):
            continue
        if post.media_group_id:
            if post.media_group_id in groups:
                continue
            groups.add(post.media_group_id)
            if not await signing.album_leader(post):
                post = next((m for m in posts if m.media_group_id == post.media_group_id and m.caption), post)
        try:
            await sign_post(post, event.client.DB, cfg)
            signed += 1
        except Exception as exc:
            client.LOGS.debug("Could not sign post %s: %s", post.id, exc)
        await asyncio.sleep(1)
    await event.edit(text("olddone").format(signed))


@client.Command(command="ChSignList")
async def chsignlist(event):
    data = signs(event.client.DB)
    everywhere = event.client.DB.get_key("CHSIGN_ALL")
    if not data and not everywhere:
        return await event.edit(text("empty"))
    rows = []
    for row, (chat_id, value) in enumerate(data.items(), 1):
        try:
            title = (await event.client.get_chat(int(chat_id))).title
        except Exception:
            title = chat_id
        rows.append(f"**{row} -** {title} ( `{chat_id}` ) : ( `{len(as_list(value))}` ) Sign")
    if everywhere:
        rows.append("**All Channels :** ( `Saved` )")
    await event.edit((text("list") + "\n".join(rows))[:4000])


@client.Command(command="CleanChSignList")
async def cleanchsignlist(event):
    if not signs(event.client.DB) and not event.client.DB.get_key("CHSIGN_ALL"):
        return await event.edit(text("aempty"))
    for key in ("CHSIGN_CHATS", "CHSIGN_ALL", "CHSIGN_CFG"):
        event.client.DB.del_key(key)
    await event.edit(text("clean"))


@client.Command(onlysudo=False, allowedits=False, checkCmd=True)
async def autochsign(event):
    db = event.client.DB
    if not event.is_ch or (db.get_key("CHSIGN_MODE") or "OFF") != "ON":
        return
    if not sign_of(db, event.chat_id):
        return
    cfg = options(db, event.chat_id)
    if not wanted(event, cfg) or not await can_manage(event.client, event.chat_id):
        return
    if await signing.album_leader(event):
        await sign_post(event, db, cfg)
