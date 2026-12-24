from TNTSelf import client
from TNTSelf.compat import Button
from pyrogram import filters, raw
from pyrogram.handlers import EditedMessageHandler, RawUpdateHandler
from traceback import format_exc
import asyncio
import datetime

__NAME__ = "Spector"
__INFO__ = {
    "Help": "To Get Spector Panel For Users!",
    "Commands": {
        "{CMD}Spector": {
            "Help": "To Get Spector Panel",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}SpectorList": {"Help": "Show Every User You Are Spectating And Which Modes Are On."},
        "{CMD}SpectorOn": {"Help": "Turn ALL Spector Modes On For A User.", "Getid": "Reply, User ID Or @username."},
        "{CMD}SpectorOff": {"Help": "Turn All Modes Off For A User.", "Getid": "Reply, User ID Or @username."},
        "{CMD}SpectorClear": {"Help": "Stop Spectating Everyone (Clear All Lists)."},
        "{CMD}SpectorPause <On-Off>": {"Help": "Pause (On) / Resume (Off) All Spector Notifications Without Losing Your Lists."},
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "spector": "**֍ Welcome To Spector Menu:**\n\n    **{STR} Select Options Below To Manage Spector Modes:**\n    **{STR} User:** ( {} )",
    "specsendmessage": "**{STR} User** ( {} - `{}` )\n    **֍ Is Sended Message** ( {} ) **Now!**\n    ( `{}` )",
    "speceditmessage": "**{STR} User** ( {} - `{}` )\n    **֍ Is Edited Message** ( {} ) **Now!**\n    ( `{}` )", 
    "specstatus": "**{STR} User** ( {} - `{}` )\n    **֍ Is {} Now!**\n    ( `{}` )",
    "specaction": "**{STR} User** ( {} - `{}` )\n    **֍ Is {} {} Now!**\n    ( `{}` )",
    "specreadpv": "**{STR} User** ( {} - `{}` )\n    **֍ Is Read Your Pv Now!**\n    ( `{}` )",
    "specjoingroup": "**{STR} User** ( {} - `{}` )\n    **֍ Is Joined To Group** ( `{}` - `{}` ) **Now!**\n    ( `{}` )",
    "specleavegroup": "**{STR} User** ( {} - `{}` )\n    **֍ Is Leaved From Group** ( `{}` - `{}` ) **Now!**\n    ( `{}` )",
    "closespector": "**{STR} The Spector Panel Successfuly Closed!**",
}

SPECS = [
    "SEND_MESSAGE",
    "EDIT_MESSAGE",
    "STATUS",
    "ACTION",
    "READ_PV",
    "JOIN_GROUPS",
    "LEAVE_GROUPS",
]

async def get_spector_buttons(event, userid, chatid):
    buttons = []
    for spec in SPECS:
        lists = event.user.DB.get_key(f"SPECTOR_{spec}") or []
        smode = client.STRINGS["inline"]["On"] if userid in lists else client.STRINGS["inline"]["Off"]
        cmode = "del" if userid in lists else "add"
        show = spec.replace("_", " ").title()
        buttons.append(Button.inline(f"• {show} {smode}", data=f"SetSpector:{chatid}:{userid}:{spec}:{cmode}"))
    buttons = client.functions.chunker(buttons, [2, 2, 2, 1])
    buttons.append([Button.inline("✅ All On", data=f"SetSpector:{chatid}:{userid}:ALL:add"), Button.inline("🚫 All Off", data=f"SetSpector:{chatid}:{userid}:ALL:del")])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseSpector")])
    return buttons

@client.Command(command="Spector", userid=True)
async def Spector(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, f"Spector:{chatid}:{event.userid}")
    if event.is_reply:
        await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    else:
        await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="Spector\\:(.*)\\:(.*)")
async def inlinespector(event):
    chatid = int(event.pattern_match.group(1))
    userid = int(event.pattern_match.group(2))
    info = await event.user.get_entity(userid)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["spector"].format(mention)
    buttons = await get_spector_buttons(event, userid, chatid)
    await event.answer([event.builder.article("TNTSelf - Spector", text=text, buttons=buttons)])

@client.Callback(data="Spector\\:(.*)\\:(.*)")
async def callspector(event):
    chatid = int(event.data_match.group(1).decode('utf-8'))
    userid = int(event.data_match.group(2).decode('utf-8'))
    info = await event.user.get_entity(userid)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["spector"].format(mention)
    buttons = await get_spector_buttons(event, userid, chatid)
    await event.edit(text, buttons=buttons)

@client.Callback(data="SetSpector\\:(.*)\\:(.*)\\:(.*)\\:(.*)")
async def setspector(event):
    chatid = int(event.data_match.group(1).decode('utf-8'))
    userid = int(event.data_match.group(2).decode('utf-8'))
    mode = event.data_match.group(3).decode('utf-8')
    change = event.data_match.group(4).decode('utf-8')
    info = await event.user.get_entity(userid)
    modes = SPECS if mode == "ALL" else ([mode] if mode in SPECS else [])
    for spec in modes:
        key = "SPECTOR_" + spec
        lists = event.user.DB.get_key(key) or []
        if change == "add" and userid not in lists:
            lists.append(userid)
        elif change == "del" and userid in lists:
            lists.remove(userid)
        event.user.DB.set_key(key, lists)
    buttons = await get_spector_buttons(event, userid, chatid)
    await event.edit(buttons=buttons)

@client.Callback(data="CloseSpector")
async def closespector(event):
    text = client.getstrings(STRINGS)["closespector"]
    await event.edit(text=text)
    
def paused(app):
    return (app.DB.get_key("SPECTOR_PAUSE") or "OFF") == "ON"


async def notify(app, text):
    try:
        await client.bot.send_message(app.REALM, text)
    except Exception:  # the manager bot is not in this account's realm chat
        await app.send_message(app.REALM, text)


_LAST = {}


def throttle(key, seconds=20):
    """True when the same event was already reported less than `seconds` ago."""
    stamp = datetime.datetime.now().timestamp()
    if stamp - _LAST.get(key, 0) < seconds:
        return True
    _LAST[key] = stamp
    return False


def now():
    return datetime.datetime.now().strftime("%H:%M:%S")


async def mention_of(app, userid):
    return client.functions.mention(await app.get_entity(userid))


def message_where(event, private_text):
    if event.is_private:
        return private_text
    meslink = "https://t.me/c/" + str(event.chat_id).replace("-100", "") + "/" + str(event.id)
    return f"[In A Chat]({meslink})"


@client.Command(onlysudo=False, allowedits=False, active=False)
async def sendmessagespec(event):
    if event.sender_id == event.client.me.id or paused(event.client): return
    lists = event.client.DB.get_key("SPECTOR_SEND_MESSAGE") or []
    if event.sender_id in lists:
        mention = await mention_of(event.client, event.sender_id)
        where = message_where(event, "`In Your Pv`")
        text = client.getstrings(STRINGS)["specsendmessage"].format(mention, event.sender_id, where, now())
        await notify(event.client, text)


async def editmessagespec(app, event):
    try:
        if not event.sender_id or event.sender_id == app.me.id or paused(app): return
        lists = app.DB.get_key("SPECTOR_EDIT_MESSAGE") or []
        if event.sender_id in lists:
            mention = await mention_of(app, event.sender_id)
            where = message_where(event, "In Your Pv")
            text = client.getstrings(STRINGS)["speceditmessage"].format(mention, event.sender_id, where, now())
            await notify(app, text)
    except Exception:
        client.LOGS.error("Spector Edit Handler Failed:\n%s", format_exc())

client.add_user_handler(EditedMessageHandler(editmessagespec, filters.incoming))


STATUSES = {
    raw.types.UserStatusOnline: "Online",
    raw.types.UserStatusOffline: "Offline",
    raw.types.UserStatusRecently: "Recently",
}

async def rawspec(app, update, users, chats):
    try:
        if isinstance(update, raw.types.UpdateUserStatus):
            status = STATUSES.get(type(update.status))
            if not status or update.user_id == app.me.id or paused(app): return
            lists = app.DB.get_key("SPECTOR_STATUS") or []
            if update.user_id in lists and not throttle(("st", update.user_id, status)):
                mention = await mention_of(app, update.user_id)
                text = client.getstrings(STRINGS)["specstatus"].format(mention, update.user_id, status, now())
                await notify(app, text)
        elif isinstance(update, raw.types.UpdateReadHistoryOutbox):
            if not isinstance(update.peer, raw.types.PeerUser): return
            userid = update.peer.user_id
            if userid == app.me.id or paused(app): return
            lists = app.DB.get_key("SPECTOR_READ_PV") or []
            if userid in lists and not throttle(("rd", userid), 10):
                mention = await mention_of(app, userid)
                text = client.getstrings(STRINGS)["specreadpv"].format(mention, userid, now())
                await notify(app, text)
    except Exception:
        client.LOGS.error("Spector Raw Handler Failed:\n%s", format_exc())

client.add_user_handler(RawUpdateHandler(rawspec))


ACTIONS = {
    "typing": "Typing Message",
    "photo": "Sending Photo",
    "video": "Sending Video",
    "audio": "Sending Music",
    "file": "Sending File",
    "round": "Sending Round Video",
    "record-video": "Recording Video",
    "record-audio": "Recording Voice",
    "record-round": "Recording Round Video",
}

@client.UserAction()
async def actionspec(event):
    if event.user_id == event.client.me.id or event.action not in ACTIONS or paused(event.client): return
    lists = event.client.DB.get_key("SPECTOR_ACTION") or []
    if event.user_id in lists and not throttle(("ac", event.user_id, event.action), 30):
        mention = await mention_of(event.client, event.user_id)
        where = "In Your Pv" if event.chat_id > 0 else "In A Chat"
        text = client.getstrings(STRINGS)["specaction"].format(mention, event.user_id, ACTIONS[event.action], where, now())
        await notify(event.client, text)


@client.ChatAction()
async def joingroupspec(event):
    if not event.user_joined: return
    userid = event.user_id
    if userid == event.client.me.id or paused(event.client): return
    lists = event.client.DB.get_key("SPECTOR_JOIN_GROUPS") or []
    if userid in lists:
        mention = await mention_of(event.client, userid)
        chat = await event.get_chat()
        text = client.getstrings(STRINGS)["specjoingroup"].format(mention, userid, chat.title, chat.id, now())
        await notify(event.client, text)


@client.ChatAction()
async def leavegroupspec(event):
    if not event.user_left and not event.user_kicked: return
    userid = event.user_id
    if userid == event.client.me.id or paused(event.client): return
    lists = event.client.DB.get_key("SPECTOR_LEAVE_GROUPS") or []
    if userid in lists:
        mention = await mention_of(event.client, userid)
        chat = await event.get_chat()
        text = client.getstrings(STRINGS)["specleavegroup"].format(mention, userid, chat.title, chat.id, now())
        await notify(event.client, text)



@client.Command(command="SpectorList")
async def spectorlist(event):
    await event.edit(client.STRINGS["wait"])
    users = {}
    for spec in SPECS:
        for uid in event.client.DB.get_key("SPECTOR_" + spec) or []:
            users.setdefault(uid, []).append(spec.replace("_", " ").title())
    if not users:
        return await event.edit("**֍ You Are Not Spectating Anyone.**")
    lines = ["**֍ Spector List** " + ("(⏸ Paused)" if paused(event.client) else "") + "\n"]
    for uid, specs in users.items():
        try:
            who = await mention_of(event.client, uid)
        except Exception:
            who = f"`{uid}`"
        lines.append(f"• {who} — {', '.join(specs)}")
    await event.edit("\n".join(lines)[:4000])


async def _set_all(event, change):
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    for spec in SPECS:
        key = "SPECTOR_" + spec
        lists = event.client.DB.get_key(key) or []
        if change == "add" and event.userid not in lists:
            lists.append(event.userid)
        elif change == "del" and event.userid in lists:
            lists.remove(event.userid)
        event.client.DB.set_key(key, lists)
    who = await mention_of(event.client, event.userid)
    await event.edit(f"**֍ Spector {'enabled' if change == 'add' else 'disabled'} (All Modes):** {who}")


@client.Command(command="SpectorOn", userid=True)
async def spectoron(event):
    await _set_all(event, "add")


@client.Command(command="SpectorOff", userid=True)
async def spectoroff(event):
    await _set_all(event, "del")


@client.Command(command="SpectorClear")
async def spectorclear(event):
    for spec in SPECS:
        event.client.DB.del_key("SPECTOR_" + spec)
    await event.edit("**֍ Spector Cleared For Everyone.**")


@client.Command(command="SpectorPause (On|Off)")
async def spectorpause(event):
    mode = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SPECTOR_PAUSE", mode)
    await event.edit("**֍ Spector Notifications:** " + ("`⏸ Paused`" if mode == "ON" else "`▶️ Active`"))
