from __future__ import annotations

from telethon import Button, functions
from TNTSelf import client
from TNTSelf.functions.i18n import get_language, plugin_text

__NAME__ = "Manage"
__INFO__ = {
    "Help": plugin_text("mainmanage", "meta_help", "en"),
    "Help_fa": plugin_text("mainmanage", "meta_help", "fa"),
    "Commands": {
        "{CMD}Manage": {
            "Help": plugin_text("mainmanage", "meta_command", "en"),
            "Help_fa": plugin_text("mainmanage", "meta_command", "fa"),
            "Getid": plugin_text("mainmanage", "meta_getid", "en"),
            "Getid_fa": plugin_text("mainmanage", "meta_getid", "fa"),
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

MANAGES = {
    "WHITE_LIST": "white",
    "BLACK_LIST": "black",
    "LOVE_USERS": "love",
    "ECHO_USERS": "echo",
    "MUTEPV_USERS": "mutepv",
}


def _account(event):
    return getattr(event.client, "user", None) or event.client


def _db(event):
    account = _account(event)
    return getattr(account, "DB", None) or getattr(event.client, "DB", None)


def _language(event):
    return get_language("self", account_db=_db(event), global_db=client.DB)


def _t(event, key, **values):
    return plugin_text("mainmanage", key, _language(event), default=key, **values)


def _manage_list(event, key):
    db = _db(event)
    values = db.get_key(key) if db else []
    values = values or []
    if not isinstance(values, (list, tuple, set)):
        return []
    result = []
    for value in values:
        try:
            result.append(int(value))
        except (TypeError, ValueError):
            continue
    return result


async def get_manage_buttons(event, userid, chatid):
    userid = int(userid)
    buttons = [
        [Button.inline(_t(event, "user_info"), data=f"GetUserInfo:{chatid}:{userid}"),
         Button.inline(_t(event, "copy_id"), data=f"ShowUserID:{chatid}:{userid}")],
        [Button.inline(_t(event, "spector"), data=f"Spector:{chatid}:{userid}"),
         Button.inline(_t(event, "refresh"), data=f"RefreshManage:{chatid}:{userid}")],
    ]
    try:
        entity = await event.client.user.get_entity(userid)
        if getattr(entity, "username", None):
            buttons.append([Button.url(_t(event, "open_profile"), f"https://t.me/{entity.username}")])
    except Exception:
        pass
    options = []
    for key, label_key in MANAGES.items():
        active = userid in _manage_list(event, key)
        state = _t(event, "on" if active else "off")
        label = _t(event, "label_" + label_key)
        action = "del" if active else "add"
        options.append(Button.inline(f"{label} · {state}", data=f"SetUser:{chatid}:{userid}:{key}:{action}"))
    for index in range(0, len(options), 2):
        buttons.append(options[index:index + 2])
    buttons.append([Button.inline(_t(event, "close"), data="CloseManage")])
    return buttons


@client.Command(command="Manage", userid=True)
async def manage(event):
    await event.edit(_t(event, "wait"))
    if not getattr(event, "userid", None):
        return await event.edit(_t(event, "usage"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Manage:{int(event.chat_id)}:{int(event.userid)}")
        if not result:
            reason = _t(event, "no_inline_result")
            return await event.edit(_t(event, "error", reason=reason))
        if event.is_reply:
            await result[0].click(event.chat_id, reply_to=event.reply_message.id)
        else:
            await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_t(event, "error", reason=str(exc)[:180]))


@client.Inline(pattern=r"Manage:(-?\d+):(\d+)")
async def inline_manage(event):
    chatid = int(event.pattern_match.group(1))
    userid = int(event.pattern_match.group(2))
    try:
        info = await event.client.user.get_entity(userid)
        mention = client.functions.mention(info)
        text = _t(event, "menu", mention=mention)
        buttons = await get_manage_buttons(event, userid, chatid)
        await event.answer([event.builder.article("TNTSelf · Manage", text=text, buttons=buttons)])
    except Exception as exc:
        client.LOGS.warning("Manage inline failed for user %s: %s", userid, exc)
        await event.answer([event.builder.article("TNTSelf · Manage", text=_t(event, "error", reason=str(exc)[:120]))])


@client.Callback(data=r"^SetUser:(-?\d+):(\d+):(WHITE_LIST|BLACK_LIST|LOVE_USERS|ECHO_USERS|MUTEPV_USERS):(add|del)$")
async def set_user_manage(event):
    userid = int(event.data_match.group(2).decode("utf-8"))
    key = event.data_match.group(3).decode("utf-8")
    action = event.data_match.group(4).decode("utf-8")
    if key not in MANAGES:
        return await event.answer(_t(event, "invalid"), alert=True)
    values = _manage_list(event, key)
    if action == "add" and userid not in values:
        values.append(userid)
    elif action == "del":
        values = [value for value in values if value != userid]
    _db(event).set_key(key, values)
    chatid = int(event.data_match.group(1).decode("utf-8"))
    await event.edit(buttons=await get_manage_buttons(event, userid, chatid))
    await event.answer()


@client.Callback(data=r"^GetUserInfo:(-?\d+):(\d+)$")
async def get_user_info(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    try:
        result = await event.client.user(functions.users.GetFullUserRequest(userid))
        full = result.full_user
        user = result.users[0]
        unknown = _t(event, "unknown")
        status = user.status.to_dict().get("_", "").replace("UserStatus", "") if user.status else unknown
        birthday_obj = getattr(full, "birthday", None)
        birthday = f"{birthday_obj.year or '----'}/{birthday_obj.month:02d}/{birthday_obj.day:02d}" if birthday_obj else unknown
        business_location = getattr(full, "business_location", None)
        location = getattr(business_location, "address", None) or unknown
        values = [
            (_t(event, "mention"), client.functions.mention(user)),
            (_t(event, "id"), user.id),
            (_t(event, "first_name"), user.first_name or unknown),
            (_t(event, "last_name"), user.last_name or unknown),
            (_t(event, "username"), f"@{user.username}" if user.username else unknown),
            (_t(event, "birthday"), birthday),
            (_t(event, "location"), location),
            (_t(event, "contact"), "✅" if user.contact else "❌"),
            (_t(event, "mutual"), "✅" if user.mutual_contact else "❌"),
            (_t(event, "status"), status),
            (_t(event, "common"), getattr(full, "common_chats_count", 0)),
            (_t(event, "premium"), "✅" if getattr(user, "premium", False) else "❌"),
            (_t(event, "bot"), "✅" if getattr(user, "bot", False) else "❌"),
            (_t(event, "verified"), "✅" if getattr(user, "verified", False) else "❌"),
            (_t(event, "scam"), "⚠️" if getattr(user, "scam", False) else "❌"),
            (_t(event, "fake"), "⚠️" if getattr(user, "fake", False) else "❌"),
            (_t(event, "restricted"), "⚠️" if getattr(user, "restricted", False) else "❌"),
            (_t(event, "dc_id"), getattr(user, "dc_id", unknown)),
            (_t(event, "bio"), getattr(full, "about", None) or unknown),
        ]
        message = _t(event, "info_title") + "\n\n" + "\n".join(f"**{label}:** {value}" for label, value in values)
        if getattr(full, "profile_photo", None):
            await event.client.user.send_file(chatid, full.profile_photo, caption=message)
        else:
            await event.client.user.send_message(chatid, message)
        await event.answer()
    except Exception as exc:
        await event.answer(_t(event, "error", reason=str(exc)[:120]), alert=True)




@client.Callback(data=r"^RefreshManage:(-?\d+):(\d+)$")
async def refresh_manage(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    try:
        entity = await event.client.user.get_entity(userid)
        mention = client.functions.mention(entity)
        await event.edit(_t(event, "menu", mention=mention),
                         buttons=await get_manage_buttons(event, userid, chatid))
        await event.answer(_t(event, "refreshed"))
    except Exception as exc:
        await event.answer(_t(event, "error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^ShowUserID:(-?\d+):(\d+)$")
async def show_user_id(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    await event.edit(f"🆔 {_t(event, \"id\")}\n\n{userid}",
                     buttons=[[Button.inline(_t(event, "back_to_user"), data=f"RefreshManage:{chatid}:{userid}")],
                              [Button.inline(_t(event, "close"), data="CloseManage")]])

@client.Callback(data=r"^CloseManage$")
async def close_manage(event):
    await event.edit(_t(event, "closed"))
