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
        },
        "{CMD}MNote <Text>": {
            "Help": "Save a private note about a user (reply / ID / @username). Use without text to read it, '-' to delete.",
            "Help_fa": "ذخیره یادداشت خصوصی درباره کاربر (ریپلای / آیدی / یوزرنیم). بدون متن برای نمایش و '-' برای حذف.",
            "Getid": "Reply, user ID or @username.", "Getid_fa": "ریپلای، آیدی عددی یا یوزرنیم.",
        },
        "{CMD}MStatus": {
            "Help": "Show which of your lists (white, black, love, echo, mute) a user belongs to, plus the note.",
            "Help_fa": "نمایش اینکه کاربر در کدام لیست‌ها (سفید، سیاه، عشق، اکو، سکوت) است، به‌همراه یادداشت.",
            "Getid": "Reply, user ID or @username.", "Getid_fa": "ریپلای، آیدی عددی یا یوزرنیم.",
        },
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


EXTRA = {
    "block": ("⛔ Block", "⛔ بلاک"), "unblock": ("✅ Unblock", "✅ آنبلاک"), "blocked": ("User blocked.", "کاربر بلاک شد."),
    "unblocked": ("User unblocked.", "کاربر آنبلاک شد."), "stats": ("📊 Quick stats", "📊 آمار سریع"),
    "note": ("📝 Note", "📝 یادداشت"), "no_note": ("No note saved. Use .MNote <text> on this user.", "یادداشتی ذخیره نشده. از .MNote <متن> روی این کاربر استفاده کنید."),
    "note_saved": ("📝 Note saved.", "📝 یادداشت ذخیره شد."), "note_deleted": ("🗑 Note deleted.", "🗑 یادداشت حذف شد."),
    "note_title": ("📝 **Note**", "📝 **یادداشت**"), "stats_title": ("📊 **Quick stats**", "📊 **آمار سریع**"),
    "photos": ("Profile photos", "عکس‌های پروفایل"), "lists": ("Lists", "لیست‌ها"), "none": ("none", "هیچ‌کدام"),
    "status_title": ("🧭 **User status**", "🧭 **وضعیت کاربر**"), "more": ("➕ More", "➕ بیشتر"),
    "badges": ("Active:", "فعال:"),
    "card_title": ("TNT SELF · USER MANAGER", "TNT SELF · مدیریت کاربر"), "tab_lists": ("🗂 Lists", "🗂 لیست‌ها"),
    "tab_tools": ("🧰 Tools", "🧰 ابزارها"), "tab_lists_on": ("• 🗂 Lists •", "• 🗂 لیست‌ها •"),
    "tab_tools_on": ("• 🧰 Tools •", "• 🧰 ابزارها •"), "section_lists": ("Lists — tap to toggle", "لیست‌ها — برای تغییر لمس کنید"),
    "section_tools": ("Tools & actions", "ابزارها و اقدامات"), "last_seen": ("Last seen", "آخرین بازدید"),
    "badge_premium": ("💎 Premium", "💎 پریمیوم"), "badge_bot": ("🤖 Bot", "🤖 ربات"), "badge_verified": ("✔️ Verified", "✔️ تأییدشده"),
    "badge_scam": ("⚠️ Scam", "⚠️ کلاهبرداری"), "badge_fake": ("⚠️ Fake", "⚠️ جعلی"), "badge_contact": ("📇 Contact", "📇 مخاطب"),
    "badge_blocked": ("⛔ Blocked", "⛔ مسدود"), "no_bio": ("—", "—"), "name": ("Name", "نام"), "memberships": ("Memberships", "عضویت در لیست‌ها"),
    "common_chats": ("Common chats", "گروه‌های مشترک"), "note_line": ("Note", "یادداشت"), "hint": ("Tap a button below to manage this user.", "برای مدیریت این کاربر یکی از دکمه‌های زیر را لمس کنید."),
}

def _t(event, key, **values):
    if key in EXTRA:
        language = _language(event)
        text = EXTRA[key][1 if language == "fa" else 0]
        return text.format(**values) if values else text
    return plugin_text("mainmanage", key, _language(event), default=key, **values)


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
    return [_t(event, "label_" + label) for key, label in MANAGES.items() if int(userid) in _manage_list(event, key)]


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


_STATUS_NAMES = {"Online": ("🟢 Online", "🟢 آنلاین"), "Offline": ("⚪ Offline", "⚪ آفلاین"), "Recently": ("🟡 Recently", "🟡 به‌تازگی"),
                 "LastWeek": ("🟠 Last week", "🟠 هفته گذشته"), "LastMonth": ("🔴 Last month", "🔴 ماه گذشته"), "Empty": ("❔ Hidden", "❔ مخفی")}


def _status_text(event, user):
    status = getattr(user, "status", None)
    if not status:
        return _t(event, "unknown")
    name = status.to_dict().get("_", "").replace("UserStatus", "")
    pair = _STATUS_NAMES.get(name)
    return pair[1 if _language(event) == "fa" else 0] if pair else (name or _t(event, "unknown"))


async def _user_card(event, userid, blocked=False):
    """Professional header card for the managed user."""
    userid = int(userid)
    user = full = None
    try:
        result = await event.client.user(functions.users.GetFullUserRequest(userid))
        user, full = result.users[0], result.full_user
    except Exception:
        try:
            user = await event.client.user.get_entity(userid)
        except Exception:
            user = None
    lines = [f"╭{'▭' * 16}╮", f"      ᯓ **{_t(event, 'card_title')}** ᯓ", f"╰{'▭' * 16}╯", ""]
    if user is None:
        lines.append(f"🆔 `{userid}`")
    else:
        mention = client.functions.mention(user)
        lines.append(f"👤 **{_t(event, 'name')}:** {mention}")
        lines.append(f"🆔 `{userid}`" + (f"  ·  @{user.username}" if getattr(user, "username", None) else ""))
        lines.append(f"📡 {_status_text(event, user)}")
        badges = []
        for attr, key in (("premium", "badge_premium"), ("bot", "badge_bot"), ("verified", "badge_verified"),
                          ("scam", "badge_scam"), ("fake", "badge_fake"), ("contact", "badge_contact")):
            if getattr(user, attr, False):
                badges.append(_t(event, key))
        if blocked:
            badges.append(_t(event, "badge_blocked"))
        if badges:
            lines.append(" · ".join(badges))
        about = getattr(full, "about", None) if full else None
        if about:
            lines.append(f"💬 {about[:120]}")
        if full is not None:
            lines.append(f"👥 {_t(event, 'common_chats')}: **{getattr(full, 'common_chats_count', 0)}**")
    lists = _memberships(event, userid)
    lines.append(f"🗂 {_t(event, 'memberships')}: " + (" · ".join(lists) if lists else _t(event, "none")))
    note = _note(event, userid)
    if note:
        lines.append(f"📝 {_t(event, 'note_line')}: {note[:100]}")
    lines += ["", "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭", _t(event, "hint")]
    return "\n".join(lines)


async def get_manage_buttons(event, userid, chatid, page=1):
    userid = int(userid)
    page = 2 if int(page) == 2 else 1
    tabs = [Button.inline(_t(event, "tab_lists_on" if page == 1 else "tab_lists"), data=f"MPage:{chatid}:{userid}:1"),
            Button.inline(_t(event, "tab_tools_on" if page == 2 else "tab_tools"), data=f"MPage:{chatid}:{userid}:2")]
    buttons = [tabs]
    if page == 1:
        options = []
        for key, label_key in MANAGES.items():
            active = userid in _manage_list(event, key)
            state = "🟢" if active else "⚪"
            label = _t(event, "label_" + label_key)
            options.append(Button.inline(f"{state} {label}", data=f"SetUser:{chatid}:{userid}:{key}:{'del' if active else 'add'}"))
        for index in range(0, len(options), 2):
            buttons.append(options[index:index + 2])
    else:
        buttons += [
            [Button.inline(_t(event, "user_info"), data=f"GetUserInfo:{chatid}:{userid}"),
             Button.inline(_t(event, "copy_id"), data=f"ShowUserID:{chatid}:{userid}")],
            [Button.inline(_t(event, "spector"), data=f"Spector:{chatid}:{userid}")],
        ]
        try:
            entity = await event.client.user.get_entity(userid)
            if getattr(entity, "username", None):
                buttons[-1].append(Button.url(_t(event, "open_profile"), f"https://t.me/{entity.username}"))
        except Exception:
            pass
        try:
            blocked = userid in await _blocked_ids(event)
        except Exception:
            blocked = False
        buttons.append([Button.inline(_t(event, "stats"), data=f"MStats:{chatid}:{userid}"),
                        Button.inline(_t(event, "note"), data=f"MNoteView:{chatid}:{userid}")])
        buttons.append([Button.inline(_t(event, "unblock" if blocked else "block"), data=f"MBlock:{chatid}:{userid}:{'off' if blocked else 'on'}")])
    buttons.append([Button.inline(_t(event, "refresh"), data=f"RefreshManage:{chatid}:{userid}"),
                    Button.inline(_t(event, "close"), data="CloseManage")])
    return buttons


@client.Callback(data=r"^MPage:(-?\d+):(\d+):(1|2)$")
async def manage_page(event):
    chatid, userid, page = int(event.data_match.group(1)), int(event.data_match.group(2)), int(event.data_match.group(3))
    await event.edit(buttons=await get_manage_buttons(event, userid, chatid, page))
    await event.answer()


async def _blocked_ids(event):
    result = await event.client.user(functions.contacts.GetBlockedRequest(offset=0, limit=100))
    return {getattr(getattr(item, "peer_id", None), "user_id", 0) for item in result.blocked}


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
        text = await _user_card(event, userid)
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
    await event.edit(await _user_card(event, userid), buttons=await get_manage_buttons(event, userid, chatid, 1))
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
        try:
            blocked = userid in await _blocked_ids(event)
        except Exception:
            blocked = False
        await event.edit(await _user_card(event, userid, blocked), buttons=await get_manage_buttons(event, userid, chatid))
        await event.answer(_t(event, "refreshed"))
    except Exception as exc:
        await event.answer(_t(event, "error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^ShowUserID:(-?\d+):(\d+)$")
async def show_user_id(event):
    chatid = int(event.data_match.group(1).decode("utf-8"))
    userid = int(event.data_match.group(2).decode("utf-8"))
    await event.edit(f"🆔 {_t(event, 'id')}\n\n{userid}",
                     buttons=[[Button.inline(_t(event, "back_to_user"), data=f"RefreshManage:{chatid}:{userid}")],
                              [Button.inline(_t(event, "close"), data="CloseManage")]])

@client.Callback(data=r"^CloseManage$")
async def close_manage(event):
    await event.edit(_t(event, "closed"))


def _back(event, chatid, userid):
    return [[Button.inline(_t(event, "back_to_user"), data=f"RefreshManage:{chatid}:{userid}")],
            [Button.inline(_t(event, "close"), data="CloseManage")]]


@client.Callback(data=r"^MBlock:(-?\d+):(\d+):(on|off)$")
async def block_user(event):
    chatid, userid, mode = int(event.data_match.group(1)), int(event.data_match.group(2)), event.data_match.group(3).decode()
    try:
        request = functions.contacts.BlockRequest if mode == "on" else functions.contacts.UnblockRequest
        await event.client.user(request(id=userid))
        await event.answer(_t(event, "blocked" if mode == "on" else "unblocked"))
        await event.edit(await _user_card(event, userid, mode == "on"), buttons=await get_manage_buttons(event, userid, chatid, 2))
    except Exception as exc:
        await event.answer(_t(event, "error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^MStats:(-?\d+):(\d+)$")
async def user_stats(event):
    chatid, userid = int(event.data_match.group(1)), int(event.data_match.group(2))
    try:
        result = await event.client.user(functions.users.GetFullUserRequest(userid))
        photos = await event.client.user.get_profile_photos(userid, limit=0)
        lists = _memberships(event, userid)
        lines = [_t(event, "stats_title"), "",
                 f"🆔 `{userid}`", f"👥 {_t(event, 'common')}: **{getattr(result.full_user, 'common_chats_count', 0)}**",
                 f"🖼 {_t(event, 'photos')}: **{getattr(photos, 'total', 0)}**",
                 f"🗂 {_t(event, 'lists')}: " + (" · ".join(lists) if lists else _t(event, "none"))]
        await event.edit("\n".join(lines), buttons=_back(event, chatid, userid))
    except Exception as exc:
        await event.answer(_t(event, "error", reason=str(exc)[:120]), alert=True)


@client.Callback(data=r"^MNoteView:(-?\d+):(\d+)$")
async def note_view(event):
    chatid, userid = int(event.data_match.group(1)), int(event.data_match.group(2))
    note = _note(event, userid)
    await event.edit(_t(event, "note_title") + "\n\n" + (note or _t(event, "no_note")), buttons=_back(event, chatid, userid))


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
        return await event.edit(_t(event, "usage"))
    if not text:
        note = _note(event, userid)
        return await event.edit(_t(event, "note_title") + "\n\n" + (note or _t(event, "no_note")))
    if text == "-":
        _set_note(event, userid, None)
        return await event.edit(_t(event, "note_deleted"))
    _set_note(event, userid, text)
    await event.edit(_t(event, "note_saved"))


@client.Command(command=r"MStatus", userid=True)
async def manage_status(event):
    if not getattr(event, "userid", None):
        return await event.edit(_t(event, "usage"))
    userid = int(event.userid)
    lists = _memberships(event, userid)
    note = _note(event, userid)
    lines = [_t(event, "status_title"), "", f"🆔 `{userid}`", f"🗂 {_t(event, 'lists')}: " + (" · ".join(lists) if lists else _t(event, "none"))]
    if note:
        lines += ["", _t(event, "note_title"), note]
    await event.edit("\n".join(lines))
