from __future__ import annotations

from TNTSelf.compat import Button
from TNTSelf import client
from TNTSelf.functions.strings import themed

STRINGS = {
    "wait": "**֍ ⏳ Please Wait...**",
    "usage": "**֍ ⚠️ Reply To A User Or Enter A User ID/Username.**",
    "user_info": "👤 User Information",
    "spector": "🔎 Spector",
    "close": "✕ Close",
    "on": "ON",
    "off": "OFF",
    "error": "❌ Operation Failed: {reason}",
    "info_title": "👤 **USER INFORMATION**",
    "mention": "Mention",
    "id": "ID",
    "first_name": "First Name",
    "last_name": "Last Name",
    "username": "Username",
    "birthday": "Birthday",
    "location": "Location",
    "contact": "Contact",
    "mutual": "Mutual Contact",
    "status": "Status",
    "common": "Common Chats",
    "bio": "Bio",
    "unknown": "Not Set",
    "closed": "**֍ ✦ Management Panel Closed.**",
    "invalid": "Invalid Management Action.",
    "label_white": "White List",
    "label_black": "Black List",
    "label_love": "Love",
    "label_echo": "Echo",
    "label_mutepv": "Mute Private",
    "no_inline_result": "The Helper Bot Returned No Inline Result.",
    "meta_help": "Open The User Management Panel And Inspect Account Information.",
    "meta_command": "Manage A User By Replying To Their Message Or Entering Their ID/Username.",
    "meta_getid": "Reply To A User Or Enter A User ID/Username.",
    "copy_id": "🆔 Show ID",
    "refresh": "🔄 Refresh",
    "open_profile": "↗️ Open Profile",
    "premium": "Premium",
    "bot": "Bot Account",
    "verified": "Verified",
    "scam": "Scam Flagged",
    "fake": "Fake Flagged",
    "restricted": "Restricted",
    "dc_id": "Data Center",
    "back_to_user": "↩️ Back To User",
    "refreshed": "User Panel Refreshed.",
    "block": "⛔ Block",
    "unblock": "✅ Unblock",
    "blocked": "User Blocked.",
    "unblocked": "User Unblocked.",
    "stats": "📊 Quick Stats",
    "note": "📝 Note",
    "no_note": "No Note Saved. Use .MNote <text> On This User.",
    "note_saved": "**֍ 📝 Note Saved.**",
    "note_deleted": "**֍ 🗑 Note Deleted.**",
    "note_title": "📝 **Note**",
    "stats_title": "📊 **Quick Stats**",
    "photos": "Profile Photos",
    "lists": "Lists",
    "none": "none",
    "status_title": "🧭 **User Status**",
    "card_title": "TNT SELF · USER MANAGER",
    "tab_lists": "🗂 Lists",
    "tab_tools": "🧰 Tools",
    "tab_lists_on": "• 🗂 Lists •",
    "tab_tools_on": "• 🧰 Tools •",
    "badge_premium": "💎 Premium",
    "badge_bot": "🤖 Bot",
    "badge_verified": "✔️ Verified",
    "badge_scam": "⚠️ Scam",
    "badge_fake": "⚠️ Fake",
    "badge_contact": "📇 Contact",
    "badge_blocked": "⛔ Blocked",
    "name": "Name",
    "memberships": "Memberships",
    "common_chats": "Common Chats",
    "note_line": "Note",
    "hint": "Tap A Button Below To Manage This User."
}

__NAME__ = "Manage"
__INFO__ = {
    "Help": STRINGS["meta_help"],
    "Commands": {
        "{CMD}Manage": {
            "Help": STRINGS["meta_command"],
            "Getid": STRINGS["meta_getid"],
        },
        "{CMD}MNote <Text>": {
            "Help": "Save A Private Note About A User (Reply / ID / @username). Use Without Text To Read It, '-' To Delete.",
            "Getid": "Reply, User ID Or @username.", 
        },
        "{CMD}MList [White|Black|Love|Echo|MutePv]": {
            "Help": "Show The Users Inside Your Management Lists (With Mentions).",
        },
        "{CMD}MNotes": {
            "Help": "Show Every Saved User Note.",
        },
        "{CMD}MStatus": {
            "Help": "Show Which Of Your Lists (White, Black, Love, Echo, Mute) A User Belongs To, Plus The Note.",
            "Getid": "Reply, User ID Or @username.", 
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

MANAGES = {
    "WHITE_LIST": "white",
    "BLACK_LIST": "black",
    "LOVE_LIST": "love",
    "ECHO_USERS": "echo",
    "MUTEPV_USERS": "mutepv",
}


def _account(event):
    return getattr(event, "user", None) or event.client


def _db(event):
    account = _account(event)
    return getattr(account, "DB", None) or getattr(event.client, "DB", None)


def _t(key, **values):
    text = STRINGS.get(key, key)
    return text.format(**values) if values else text


def _note(event, userid):
    notes = _db(event).get_key("USER_NOTES") or {}
    return notes.get(str(userid)) if isinstance(notes, dict) else None


def _set_note(event, userid, text):
    db = _db(event)
    notes = db.get_key("USER_NOTES")
    notes = dict(notes) if isinstance(notes, dict) else {}
    if text:
        notes[str(userid)] = text[:500]
    else:
        notes.pop(str(userid), None)
    db.set_key("USER_NOTES", notes)


def _memberships(event, userid):
    return [_t("label_" + label) for key, label in MANAGES.items() if int(userid) in _manage_list(event, key)]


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


_STATUS_NAMES = {"Online": "🟢 Online", "Offline": "⚪ Offline", "Recently": "🟡 Recently",
                 "LastWeek": "🟠 Last Week", "LastMonth": "🔴 Last Month", "Empty": "❔ Hidden"}


_ENUM_STATUS = {"ONLINE": "Online", "OFFLINE": "Offline", "RECENTLY": "Recently",
                "LAST_WEEK": "LastWeek", "LAST_MONTH": "LastMonth", "LONG_AGO": "Empty"}


def _status_name(status):
    return _ENUM_STATUS.get(getattr(status, "name", str(status)), "")


async def _full(event, userid):
    """Return (user, full) where full carries bio / birthday / common chats."""
    user = await event.user.get_users(userid)
    try:
        full = await event.user.get_chat(userid)
    except Exception:
        full = None
    return user, full


async def _common_count(event, userid):
    try:
        return len(await event.user.get_common_chats(userid))
    except Exception:
        return 0


def _status_text(event, user):
    status = getattr(user, "status", None)
    if not status:
        return _t("unknown")
    name = _status_name(status)
    return _STATUS_NAMES.get(name) or name or _t("unknown")


async def _user_card(event, userid, blocked=False):
    """Professional header card for the managed user."""
    userid = int(userid)
    user = full = None
    try:
        user, full = await _full(event, userid)
    except Exception:
        try:
            user = await event.user.get_entity(userid)
        except Exception:
            user = None
    lines = [f"╭{'▭' * 16}╮", f"      ᯓ **{_t('card_title')}** ᯓ", f"╰{'▭' * 16}╯", ""]
    if user is None:
        lines.append(f"🆔 `{userid}`")
    else:
        mention = client.functions.mention(user)
        lines.append(f"👤 **{_t('name')}:** {mention}")
        lines.append(f"🆔 `{userid}`" + (f"  ·  @{user.username}" if getattr(user, "username", None) else ""))
        lines.append(f"📡 {_status_text(event, user)}")
        badges = []
        for attr, key in (("is_premium", "badge_premium"), ("is_bot", "badge_bot"), ("is_verified", "badge_verified"),
                          ("is_scam", "badge_scam"), ("is_fake", "badge_fake"), ("is_contact", "badge_contact")):
            if getattr(user, attr, False):
                badges.append(_t(key))
        if blocked:
            badges.append(_t("badge_blocked"))
        if badges:
            lines.append(" · ".join(badges))
        about = getattr(full, "bio", None) if full else None
        if about:
            lines.append(f"💬 {about[:120]}")
        if full is not None:
            lines.append(f"👥 {_t('common_chats')}: **{await _common_count(event, userid)}**")
    lists = _memberships(event, userid)
    lines.append(f"🗂 {_t('memberships')}: " + (" · ".join(lists) if lists else _t("none")))
    note = _note(event, userid)
    if note:
        lines.append(f"📝 {_t('note_line')}: {note[:100]}")
    lines += ["", "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭", _t("hint")]
    return "\n".join(lines)


async def get_manage_buttons(event, userid, chatid, page=1):
    userid = int(userid)
    page = 2 if int(page) == 2 else 1
    tabs = [Button.inline(_t("tab_lists_on" if page == 1 else "tab_lists"), data=f"MPage:{chatid}:{userid}:1"),
            Button.inline(_t("tab_tools_on" if page == 2 else "tab_tools"), data=f"MPage:{chatid}:{userid}:2")]
    buttons = [tabs]
    if page == 1:
        options = []
        for key, label_key in MANAGES.items():
            active = userid in _manage_list(event, key)
            state = "✔️" if active else "✖️"
            label = _t("label_" + label_key)
            options.append(Button.inline(f"{state} • {label} •", data=f"SetUser:{chatid}:{userid}:{key}:{'del' if active else 'add'}"))
        for index in range(0, len(options), 2):
            buttons.append(options[index:index + 2])
    else:
        buttons += [
            [Button.inline(_t("user_info"), data=f"GetUserInfo:{chatid}:{userid}"),
             Button.inline(_t("copy_id"), data=f"ShowUserID:{chatid}:{userid}")],
            [Button.inline(_t("spector"), data=f"Spector:{chatid}:{userid}")],
        ]
        try:
            entity = await event.user.get_entity(userid)
            if getattr(entity, "username", None):
                buttons[-1].append(Button.url(_t("open_profile"), f"https://t.me/{entity.username}"))
        except Exception:
            pass
        try:
            blocked = userid in await _blocked_ids(event)
        except Exception:
            blocked = False
        buttons.append([Button.inline(_t("stats"), data=f"MStats:{chatid}:{userid}"),
                        Button.inline(_t("note"), data=f"MNoteView:{chatid}:{userid}")])
        buttons.append([Button.inline(_t("unblock" if blocked else "block"), data=f"MBlock:{chatid}:{userid}:{'off' if blocked else 'on'}")])
    buttons.append([Button.inline(_t("refresh"), data=f"RefreshManage:{chatid}:{userid}"),
                    Button.inline(_t("close"), data="CloseManage")])
    return buttons


@client.Callback(data=r"^MPage:(-?\d+):(\d+):(1|2)$")
async def manage_page(event):
    chatid, userid, page = int(event.data_match.group(1)), int(event.data_match.group(2)), int(event.data_match.group(3))
    await event.edit(buttons=await get_manage_buttons(event, userid, chatid, page))
    await event.answer()


async def _blocked_ids(event):
    ids = set()
    async for item in event.user.get_blocked_message_senders(limit=100):
        ids.add(item.id)
    return ids


@client.Command(command="Manage", userid=True)
async def manage(event):
    await event.edit(_t("wait"))
    if not getattr(event, "userid", None):
        return await event.edit(_t("usage"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Manage:{int(event.chat_id)}:{int(event.userid)}")
        if not result:
            reason = _t("no_inline_result")
            return await event.edit(themed(_t("error", reason=reason)))
        if event.is_reply:
            await result[0].click(event.chat_id, reply_to=event.reply_message.id)
        else:
            await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(themed(_t("error", reason=str(exc)[:180])))


@client.Inline(pattern=r"Manage:(-?\d+):(\d+)")
async def inline_manage(event):
    chatid = int(event.pattern_match.group(1))
    userid = int(event.pattern_match.group(2))
    try:
        text = await _user_card(event, userid)
        buttons = await get_manage_buttons(event, userid, chatid)
        await event.answer([event.builder.article("TNTSelf · Manage", text=text, buttons=buttons)])
    except Exception as exc:
        client.LOGS.warning("Manage inline failed for user %s: %s", userid, exc)
        await event.answer([event.builder.article("TNTSelf · Manage", text=_t("error", reason=str(exc)[:120]))])


@client.Callback(data=r"^SetUser:(-?\d+):(\d+):(WHITE_LIST|BLACK_LIST|LOVE_LIST|ECHO_USERS|MUTEPV_USERS):(add|del)$")
async def set_user_manage(event):
    userid = int(event.data_match.group(2).decode("utf-8"))
    key = event.data_match.group(3).decode("utf-8")
    action = event.data_match.group(4).decode("utf-8")
    if key not in MANAGES:
        return await event.answer(_t("invalid"), alert=True)
    values = _manage_list(event, key)
    if action == "add" and userid not in values:
        values.append(userid)
    elif action == "del":
        values = [value for value in values if value != userid]
    _db(event).set_key(key, values)
    chatid = int(event.data_match.group(1).decode("utf-8"))
    await event.edit(await _user_card(event, userid), buttons=await get_manage_buttons(event, userid, chatid, 1))
    await event.answer()


@client.Callback(data=r"^GetUserInfo:(-?\d+):(\d+)$")
async def get_user_info(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    try:
        user, full = await _full(event, userid)
        unknown = _t("unknown")
        status = (_status_name(user.status) or unknown) if user.status else unknown
        birthday_obj = getattr(full, "birthday", None)
        birthday = f"{birthday_obj.year or '----'}/{birthday_obj.month:02d}/{birthday_obj.day:02d}" if birthday_obj else unknown
        business_location = getattr(full, "business_location", None)
        location = getattr(business_location, "address", None) or unknown
        values = [
            (_t("mention"), client.functions.mention(user)),
            (_t("id"), user.id),
            (_t("first_name"), user.first_name or unknown),
            (_t("last_name"), user.last_name or unknown),
            (_t("username"), f"@{user.username}" if user.username else unknown),
            (_t("birthday"), birthday),
            (_t("location"), location),
            (_t("contact"), "✅" if user.is_contact else "❌"),
            (_t("mutual"), "✅" if user.is_mutual_contact else "❌"),
            (_t("status"), status),
            (_t("common"), await _common_count(event, userid)),
            (_t("premium"), "✅" if getattr(user, "is_premium", False) else "❌"),
            (_t("bot"), "✅" if getattr(user, "is_bot", False) else "❌"),
            (_t("verified"), "✅" if getattr(user, "is_verified", False) else "❌"),
            (_t("scam"), "⚠️" if getattr(user, "is_scam", False) else "❌"),
            (_t("fake"), "⚠️" if getattr(user, "is_fake", False) else "❌"),
            (_t("restricted"), "⚠️" if getattr(user, "is_restricted", False) else "❌"),
            (_t("dc_id"), getattr(user, "dc_id", unknown)),
            (_t("bio"), getattr(full, "bio", None) or unknown),
        ]
        message = _t("info_title") + "\n\n" + "\n".join(f"**{label}:** {value}" for label, value in values)
        photo = getattr(full, "photo", None)
        if photo:
            await event.user.send_photo(chatid, photo.big_file_id, caption=message)
        else:
            await event.user.send_message(chatid, message)
        await event.answer()
    except Exception as exc:
        await event.answer(_t("error", reason=str(exc)[:120]), alert=True)




@client.Callback(data=r"^RefreshManage:(-?\d+):(\d+)$")
async def refresh_manage(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    try:
        try:
            blocked = userid in await _blocked_ids(event)
        except Exception:
            blocked = False
        await event.edit(await _user_card(event, userid, blocked), buttons=await get_manage_buttons(event, userid, chatid))
        await event.answer(_t("refreshed"))
    except Exception as exc:
        await event.answer(_t("error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^ShowUserID:(-?\d+):(\d+)$")
async def show_user_id(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    await event.edit(f"🆔 {_t('id')}\n\n{userid}",
                     buttons=[[Button.inline(_t("back_to_user"), data=f"RefreshManage:{chatid}:{userid}")],
                              [Button.inline(_t("close"), data="CloseManage")]])

@client.Callback(data=r"^CloseManage$")
async def close_manage(event):
    await event.edit(_t("closed"))


def _back(event, chatid, userid):
    return [[Button.inline(_t("back_to_user"), data=f"RefreshManage:{chatid}:{userid}")],
            [Button.inline(_t("close"), data="CloseManage")]]


@client.Callback(data=r"^MBlock:(-?\d+):(\d+):(on|off)$")
async def block_user(event):
    chatid, userid, mode = int(event.data_match.group(1)), int(event.data_match.group(2)), event.data_match.group(3).decode()
    try:
        if mode == "on":
            await event.user.block_user(userid)
        else:
            await event.user.unblock_user(userid)
        await event.answer(_t("blocked" if mode == "on" else "unblocked"))
        await event.edit(await _user_card(event, userid, mode == "on"), buttons=await get_manage_buttons(event, userid, chatid, 2))
    except Exception as exc:
        await event.answer(_t("error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^MStats:(-?\d+):(\d+)$")
async def user_stats(event):
    chatid, userid = int(event.data_match.group(1)), int(event.data_match.group(2))
    try:
        total = await event.user.get_chat_photos_count(userid)
        lists = _memberships(event, userid)
        lines = [_t("stats_title"), "",
                 f"🆔 `{userid}`", f"👥 {_t('common')}: **{await _common_count(event, userid)}**",
                 f"🖼 {_t('photos')}: **{total}**",
                 f"🗂 {_t('lists')}: " + (" · ".join(lists) if lists else _t("none"))]
        await event.edit("\n".join(lines), buttons=_back(event, chatid, userid))
    except Exception as exc:
        await event.answer(_t("error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^MNoteView:(-?\d+):(\d+)$")
async def note_view(event):
    chatid, userid = int(event.data_match.group(1)), int(event.data_match.group(2))
    note = _note(event, userid)
    await event.edit(_t("note_title") + "\n\n" + (note or _t("no_note")), buttons=_back(event, chatid, userid))


async def _note_target(event, text):
    """Reply / private chat target; an optional leading numeric ID or @username overrides it."""
    first, _, rest = text.partition(" ")
    if first and (first.lstrip("-").isdigit() or first.startswith("@")):
        try:
            entity = await event.client.get_entity(int(first) if first.lstrip("-").isdigit() else first)
            return int(entity.id), rest.strip()
        except Exception:
            return 0, text
    reply = getattr(event, "reply_message", None)
    if reply and reply.sender_id:
        return int(reply.sender_id), text
    if getattr(event, "is_private", False):
        return int(event.chat_id or 0), text
    return 0, text


@client.Command(command=r"MNote(?:\s+(.+))?")
async def manage_note(event):
    userid, text = await _note_target(event, (event.pattern_match.group(1) or "").strip())
    if not userid:
        return await event.edit(_t("usage"))
    if not text:
        note = _note(event, userid)
        return await event.edit(_t("note_title") + "\n\n" + (note or _t("no_note")))
    if text == "-":
        _set_note(event, userid, None)
        return await event.edit(_t("note_deleted"))
    _set_note(event, userid, text)
    await event.edit(_t("note_saved"))


@client.Command(command=r"MStatus", userid=True)
async def manage_status(event):
    if not getattr(event, "userid", None):
        return await event.edit(_t("usage"))
    userid = int(event.userid)
    lists = _memberships(event, userid)
    note = _note(event, userid)
    lines = [_t("status_title"), "", f"🆔 `{userid}`", f"🗂 {_t('lists')}: " + (" · ".join(lists) if lists else _t("none"))]
    if note:
        lines += ["", _t("note_title"), note]
    await event.edit("\n".join(lines))


@client.Command(command=r"MList(?:\s+(White|Black|Love|Echo|MutePv))?")
async def manage_list_cmd(event):
    wanted = (event.pattern_match.group(1) or "").lower()
    lines = []
    for key, label in MANAGES.items():
        if wanted and label != wanted:
            continue
        ids = _manage_list(event, key)
        if not ids:
            continue
        lines.append("**" + _t("label_" + label) + "** (`" + str(len(ids)) + "`)")
        lines += ["  • [" + str(uid) + "](tg://user?id=" + str(uid) + ")" for uid in ids[:40]]
        lines.append("")
    await event.edit("\n".join(lines)[:4000] if lines else "**📭 No Users In These Lists.**")


@client.Command(command="MNotes")
async def manage_notes_cmd(event):
    notes = _db(event).get_key("USER_NOTES") or {}
    if not isinstance(notes, dict) or not notes:
        return await event.edit("**📭 No Notes Saved.**")
    lines = ["**📝 User Notes**\n"]
    for uid, text in list(notes.items())[:40]:
        lines.append("• [" + str(uid) + "](tg://user?id=" + str(uid) + "): " + str(text)[:100])
    await event.edit("\n".join(lines)[:4000])
