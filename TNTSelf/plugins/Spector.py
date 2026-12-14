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
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "spector": "**❊ Welcome To Spector Menu:**\n\n    **{STR} Select Options Below To Manage Spector Modes:**\n    **{STR} User:** ( {} )",
    "specsendmessage": "**{STR} User** ( {} - `{}` )\n    **➛ Is Sended Message** ( {} ) **Now!**\n    ( `{}` )",
    "speceditmessage": "**{STR} User** ( {} - `{}` )\n    **➛ Is Edited Message** ( {} ) **Now!**\n    ( `{}` )", 
    "specstatus": "**{STR} User** ( {} - `{}` )\n    **➛ Is {} Now!**\n    ( `{}` )",
    "specaction": "**{STR} User** ( {} - `{}` )\n    **➛ Is {} {} Now!**\n    ( `{}` )",
    "specreadpv": "**{STR} User** ( {} - `{}` )\n    **➛ Is Read Your Pv Now!**\n    ( `{}` )",
    "specjoingroup": "**{STR} User** ( {} - `{}` )\n    **➛ Is Joined To Group** ( `{}` - `{}` ) **Now!**\n    ( `{}` )",
    "specleavegroup": "**{STR} User** ( {} - `{}` )\n    **➛ Is Leaved From Group** ( `{}` - `{}` ) **Now!**\n    ( `{}` )",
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
    buttons = client.functions.chunker(buttons, [2,1])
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

@client.Callback(pattern="Spector\\:(.*)\\:(.*)")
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
    mode = "SPECTOR_" + mode
    lists = event.user.DB.get_key(mode) or []
    if change == "add":
        lists.append(userid)
        event.user.DB.set_key(mode, lists)
    elif change == "del":
        lists.remove(userid)
        event.user.DB.set_key(mode, lists)
    buttons = await get_spector_buttons(event, userid, chatid)
    await event.edit(buttons=buttons)

@client.Callback(data="CloseSpector")
async def closespector(event):
    text = client.getstrings(STRINGS)["closespector"]
    await event.edit(text=text)
    
async def notify(text):
    await client.bot.send_message(client.REALM, text)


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
    if event.sender_id == event.client.me.id: return
    lists = event.client.DB.get_key("SPECTOR_SEND_MESSAGE") or []
    if event.sender_id in lists:
        mention = await mention_of(event.client, event.sender_id)
        where = message_where(event, "`In Your Pv`")
        text = client.getstrings(STRINGS)["specsendmessage"].format(mention, event.sender_id, where, now())
        await notify(text)


async def editmessagespec(app, event):
    try:
        if not event.sender_id or event.sender_id == app.me.id: return
        lists = app.DB.get_key("SPECTOR_EDIT_MESSAGE") or []
        if event.sender_id in lists:
            mention = await mention_of(app, event.sender_id)
            where = message_where(event, "In Your Pv")
            text = client.getstrings(STRINGS)["speceditmessage"].format(mention, event.sender_id, where, now())
            await notify(text)
    except Exception:
        client.LOGS.error("Spector edit handler failed:\n%s", format_exc())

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
            if not status or update.user_id == app.me.id: return
            lists = app.DB.get_key("SPECTOR_STATUS") or []
            if update.user_id in lists:
                mention = await mention_of(app, update.user_id)
                text = client.getstrings(STRINGS)["specstatus"].format(mention, update.user_id, status, now())
                await notify(text)
        elif isinstance(update, raw.types.UpdateReadHistoryOutbox):
            if not isinstance(update.peer, raw.types.PeerUser): return
            userid = update.peer.user_id
            if userid == app.me.id: return
            lists = app.DB.get_key("SPECTOR_READ_PV") or []
            if userid in lists:
                mention = await mention_of(app, userid)
                text = client.getstrings(STRINGS)["specreadpv"].format(mention, userid, now())
                await notify(text)
    except Exception:
        client.LOGS.error("Spector raw handler failed:\n%s", format_exc())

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
    if event.user_id == event.client.me.id or event.action not in ACTIONS: return
    lists = event.client.DB.get_key("SPECTOR_ACTION") or []
    if event.user_id in lists:
        mention = await mention_of(event.client, event.user_id)
        where = "In Your Pv" if event.chat_id > 0 else "In A Chat"
        text = client.getstrings(STRINGS)["specaction"].format(mention, event.user_id, ACTIONS[event.action], where, now())
        await notify(text)


@client.ChatAction()
async def joingroupspec(event):
    if not event.user_joined: return
    userid = event.user_id
    if userid == event.client.me.id: return
    lists = event.client.DB.get_key("SPECTOR_JOIN_GROUPS") or []
    if userid in lists:
        mention = await mention_of(event.client, userid)
        chat = await event.get_chat()
        text = client.getstrings(STRINGS)["specjoingroup"].format(mention, userid, chat.title, chat.id, now())
        await notify(text)


@client.ChatAction()
async def leavegroupspec(event):
    if not event.user_left and not event.user_kicked: return
    userid = event.user_id
    if userid == event.client.me.id: return
    lists = event.client.DB.get_key("SPECTOR_LEAVE_GROUPS") or []
    if userid in lists:
        mention = await mention_of(event.client, userid)
        chat = await event.get_chat()
        text = client.getstrings(STRINGS)["specleavegroup"].format(mention, userid, chat.title, chat.id, now())
        await notify(text)
