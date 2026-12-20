from __future__ import annotations

import time
from datetime import datetime
from TNTSelf.compat import Button
from TNTSelf import client

# ============================================================================
# STRINGS - Localization dictionary for all panel text
# ============================================================================
STRINGS = {
    "home_title": "TNT Self · Control Center",
    "account": "Account",
    "settings": "Settings",
    "enabled": "Enabled",
    "disabled": "Disabled",
    "wait": "Please wait...",
    "open_failed": "Could not open the panel. Try PanelPv in Saved Messages.",
    "saved_failed": "Could not open the panel in Saved Messages.",
    "on": "ON",
    "off": "OFF",
    "intro": "Welcome back. Pick a section below and every change is saved the moment you tap it.",
    "personal": "Your personal Telegram control center",
    "tap": "Tap any button to switch it on or off. Changes apply instantly.",
    "previous": "◀ Previous",
    "next": "Next ▶",
    "home": "⌂ Main Menu",
    "close": "✕ Close",
    "self": "Self",
    "profile": "Profile",
    "activity": "Activity",
    "security": "Security",
    "automation": "Repeat & Reaction",
    "message_handling": "Message Handling",
    "extra": "Extra Modules",
    "antispam_type": "AntiSpam Type",
    "time_font": "Time Font",
    "edit_style": "Edit Style",
    "action_targets": "Action Targets",
    "action_type": "Action Type",
    "filters": "Private Filters",
    "dashboard": "Bulk Controls",
    "backup": "Backup & Reset",
    "view_config": "View Current Config",
    "reset_all": "Reset All To Default",
    "reset_warn": "Reset ALL settings to their defaults? This cannot be undone.",
    "yes_reset": "Yes, reset",
    "cancel": "Cancel",
    "reset_done": "All settings were reset to their defaults.",
    "config_title": "Current configuration",
    "back": "↩ Back",
    "closed": "✦ Control panel closed. Send Panel to open it again.",
    "enabled_all": "Enabled all settings in",
    "disabled_all": "Disabled all settings in",
    "self_allowed": "Self is enabled in this chat",
    "self_blocked": "Self is disabled in this chat",
    "for_chat_on": "Enabled for this chat",
    "for_chat_off": "Disabled for this chat",
    "not_found": "This setting is no longer available.",
    "invalid": "Invalid panel action.",
    "mode_SELFCHATS": "Self in this chat",
    "mode_SELFALL": "Self in all chats",
    "mode_NAME_MODE": "Name",
    "mode_BIO_MODE": "Bio",
    "mode_RANDPROF_MODE": "Random profile",
    "mode_SIMILAR_MODE": "Similar",
    "mode_SIGN_MODE": "Sign",
    "mode_EMOJI_MODE": "Emoji",
    "mode_ONLINE_MODE": "Online",
    "mode_QUICK_MODE": "Quick replies",
    "mode_AUTO_MODE": "Auto",
    "mode_TIMER_MODE": "Timer save",
    "mode_MEDIAPV_MODE": "Media save",
    "mode_MUTEPV_MODE": "Mute private",
    "mode_LOVKPV_MODE": "Lock private",
    "mode_ANTI_SPAM": "Anti spam",
    "mode_REPEAT_ALL": "Repeat",
    "mode_REACTION_ALL": "Reaction",
    "mode_POKER_ALL": "Poker",
    "mode_ANTIFORWARD_MODE": "Anti forward",
    "mode_ANTIEDIT_MODE": "Anti edit",
    "mode_AUTODELETE_MODE": "Auto delete",
    "mode_AUTOEDIT_MODE": "Auto edit",
    "mode_SMEDIT_MODE": "Smart edit",
    "mode_DELENEMY_MSGS": "Delete enemy messages",
    "mode_READALL_MODE": "Mark all read",
    "mode_READMENTION_MODE": "Mark mentions read",
    "mode_READPV_MODE": "Mark private read",
    "mode_READGP_MODE": "Mark groups read",
    "mode_READCH_MODE": "Mark channels read",
    "mode_RMUSIC_MODE": "Random music",
    "mode_AUTOTR_MODE": "Auto translate",
    "mode_COMMENT_MODE": "Comment",
    "mode_LOVE_MODE": "Love",
    "mode_ALARM_MODE": "Alarm",
    "mode_WELCOME_MODE": "Welcome",
    "mode_GOODBY_MODE": "Goodbye",
    "mode_AUTOJOIN_MODE": "Auto join",
    "mode_AUTOLEAVE_MODE": "Auto leave",
    "mode_CHSIGN_MODE": "Channel sign",
    "mode_ANTISPAMPV_MODE": "Anti-spam private",
    "mode_ANTISPAMPVWARN_MODE": "Anti-spam warning",
    "mode_COPYACTION_MODE": "Copy action all",
    "mode_ACTION_MODE": "Send action all",
    "page_1_name": "General",
    "page_1_desc": "Core Self, profile and activity settings",
    "page_2_name": "Automation",
    "page_2_desc": "Repeats, reactions, message handling and read settings",
    "page_3_name": "Extra",
    "page_3_desc": "Extra modules and anti-spam settings",
    "page_4_name": "Time Font",
    "page_4_desc": "Choose a font and preview the clock",
    "page_5_name": "Edit Style",
    "page_5_desc": "Choose formatting for edited messages",
    "page_6_name": "Actions",
    "page_6_desc": "Manage actions and their target chats",
    "page_7_name": "Filters",
    "page_7_desc": "Manage media and private-message filters",
    "page_8_name": "Dashboard",
    "page_8_desc": "System status, category overview and bulk controls",
    "page_9_name": "Backup & Presets",
    "themes": "Themes & Font",
    "page_10_name": "Themes",
    "page_10_desc": "Ready-made looks and fonts for the whole panel",
    "page_9_desc": "Presets, snapshots, configuration export and reset",
    "category_profile": "Profile",
    "category_activity": "Activity",
    "category_security": "Security",
    "category_automation": "Automation",
    "category_extra": "Extra",
    "mute": "Mute",
    "block": "Block",
    "random_font": "Random",
    "random_font2": "Random 2",
    "copy_action": "Copy Action",
    "copy_action_all": "Copy Action All",
    "send_action": "Action",
    "send_action_all": "Action All",
    "bulk_enable": "Enable all",
    "bulk_disable": "Disable all",
    "inline_unavailable": "Inline panel is unavailable. Try PanelPv in Saved Messages.",
    "inline_unavailable_short": "Inline panel is unavailable.",
    "meta_help": "Interactive control center for Self settings, automation, filters and appearance.",
    "meta_panel": "Open the control panel in the current chat.",
    "meta_panelpv": "Open the control panel in Saved Messages if inline mode is unavailable.",
    "mode_REPEAT_CHATS": "Repeat in this chat",
    "mode_REACTION_CHATS": "Reaction in this chat",
    "mode_POKER_CHATS": "Poker in this chat",
    "export_config": "Export Configuration",
    "presets": "Quick presets",
    "snapshots": "Snapshots",
    "preset_focus": "Focus",
    "preset_privacy": "Max privacy",
    "preset_social": "Social",
    "preset_minimal": "Minimal",
    "snap_save": "Save snapshot",
    "snap_restore": "Restore snapshot",
    "snap_undo": "↩ Undo last change",
    "preset_applied": "Preset applied: {name}",
    "snap_saved": "Snapshot saved ({time})",
    "snap_restored": "Snapshot restored",
    "snap_undone": "↩ Previous settings restored",
    "snap_none": "No snapshot found.",
    "snap_info": "Last snapshot: {time}",
    "snap_empty": "No snapshot saved yet.",
    "search_settings": "Active now",
    "status_block": "System",
    "uptime": "Uptime",
    "version": "Version",
    "plugins_loaded": "Plugins loaded",
    "plugins_failed": "Failed plugins",
    "dup_cmds": "Duplicate commands",
    "rt_errors": "Runtime errors",
    "categories_overview": "Category overview",
    "refresh": "Refresh",
    "status_ok": "All systems operational",
    "status_warn": "Attention needed",
    "page_label": "Page"
}

__NAME__ = "Panel"
__INFO__ = {
    "Help": STRINGS["meta_help"],
    "Commands": {
        "{CMD}Panel": {"Help": STRINGS["meta_panel"]},
        "{CMD}PanelPv": {"Help": STRINGS["meta_panelpv"]},
        "{CMD}PanelStatus": {"Help": "Text summary of every enabled mode, grouped by category."},
        "{CMD}PanelPreset <Name>": {"Help": "Apply a preset: focus, privacy, social, minimal (undo from the panel).", 
                                    "Input": {"<Name>": "Preset name"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

PAGES_COUNT = 10

PAGE_META = {
    1: "◆", 2: "◆", 3: "◆", 4: "◆", 5: "◆", 6: "◆", 7: "◆", 8: "◆", 9: "◆",
}

# ============================================================================
# DEFAULTS - Base configuration defaults
# ============================================================================
BASE_BOOL_DEFAULTS = {
    "SELFALL": "ON", "ONLINE_MODE": "OFF", "QUICK_MODE": "ON", "NAME_MODE": "OFF", "BIO_MODE": "OFF", "RANDPROF_MODE": "OFF",
    "SIMILAR_MODE": "OFF", "AUTO_MODE": "OFF", "SIGN_MODE": "OFF", "EMOJI_MODE": "OFF", "MEDIAPV_MODE": "OFF",
    "TIMER_MODE": "OFF", "MUTEPV_MODE": "OFF", "LOVKPV_MODE": "OFF", "ANTI_SPAM": "ON",
    "REPEAT_ALL": "OFF", "REACTION_ALL": "OFF", "POKER_ALL": "OFF",
    "ANTIFORWARD_MODE": "OFF", "ANTIEDIT_MODE": "OFF", "AUTODELETE_MODE": "OFF", "AUTOEDIT_MODE": "OFF",
    "SMEDIT_MODE": "OFF", "DELENEMY_MSGS": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF",
    "READPV_MODE": "OFF", "READGP_MODE": "OFF", "READCH_MODE": "OFF",
    "RMUSIC_MODE": "OFF", "AUTOTR_MODE": "OFF", "COMMENT_MODE": "OFF", "LOVE_MODE": "OFF", "ALARM_MODE": "OFF",
    "WELCOME_MODE": "OFF", "GOODBY_MODE": "OFF", "AUTOJOIN_MODE": "OFF", "AUTOLEAVE_MODE": "OFF",
    "CHSIGN_MODE": "OFF", "ANTISPAMPV_MODE": "OFF", "ANTISPAMPVWARN_MODE": "OFF",
    "COPYACTION_MODE": "OFF", "ACTION_MODE": "OFF",
}

LIST_DEFAULTS = {
    "SELFCHATS": [], "REPEAT_CHATS": [], "REACTION_CHATS": [], "POKER_CHATS": [],
    "READ_CHATS": [], "COPYACTION_CHATS": [], "ACTION_CHATS": [],
}

# ============================================================================
# CATEGORY KEYS - Organization of settings by category
# ============================================================================
CATEGORY_KEYS = {
    "profile": ("", ["NAME_MODE", "BIO_MODE", "RANDPROF_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"]),
    "activity": ("", ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"]),
    "security": ("", ["ANTI_SPAM", "ANTIFORWARD_MODE", "ANTIEDIT_MODE", "DELENEMY_MSGS", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]),
    "automation": ("", ["REPEAT_ALL", "REACTION_ALL", "POKER_ALL", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]),
    "extra": ("", ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE"]),
}

PANEL_DECO, PANEL_LINE = "·", "─────────────────────"
ICON_ON, ICON_OFF = "✔", "✖"

MODE_NAMES = {}
MODE_ICONS = {
    "ANTI": "", "MUTE": "", "LOCK": "", "READ": "", "AUTO": "",
    "QUICK": "", "TIME": "", "TIMER": "", "LOVE": "", "REACTION": "",
    "EDIT": "", "REPEAT": "", "POKER": "", "FILTER": "", "WELCOME": "",
    "GOODBY": "", "ACTION": "", "SIGN": "", "RANDPROF": "", "BIO": "", "NAME": "",
}

# ============================================================================
# PRESETS - Pre-configured settings bundles
# ============================================================================
PRESETS = {
    "focus": {"SELFALL": "ON", "ANTI_SPAM": "ON", "READMENTION_MODE": "ON", "ONLINE    "ONLINE_MODE": "OFF", "WELCOME_MODE": "OFF", "REPEAT_ALL": "OFF",
              "REACTION_ALL": "OFF", "POKER_ALL": "OFF", "RMUSIC_MODE": "OFF",
              "ALARM_MODE": "OFF", "QUICK_MODE": "ON"},
    "privacy": {"SELFALL": "ON", "ANTI_SPAM": "ON", "ANTIFORWARD_MODE": "ON", "ANTIEDIT_MODE": "ON",
                "ANTISPAMPV_MODE": "ON", "ANTISPAMPVWARN_MODE": "ON", "DELENEMY_MSGS": "ON",
                "MUTEPV_MODE": "ON", "ONLINE_MODE": "OFF", "READALL_MODE": "OFF"},
    "social": {"SELFALL": "ON", "QUICK_MODE": "ON", "REACTION_ALL": "ON", "WELCOME_MODE": "ON",
               "GOODBY_MODE": "ON", "LOVE_MODE": "ON", "RMUSIC_MODE": "ON", "ONLINE_MODE": "ON",
               "ANTI_SPAM": "ON"},
    "minimal": {key: ("ON" if key in ("SELFALL", "QUICK_MODE", "ANTI_SPAM") else "OFF") for key in BASE_BOOL_DEFAULTS},
}

# ============================================================================
# MODE_INFO - Descriptions for each mode/setting
# ============================================================================
MODE_INFO = {
    "SELFALL": "Self commands work in every chat.",
    "ONLINE_MODE": "Keeps your account showing as online.",
    "QUICK_MODE": "Quick replies and shortcuts react to your triggers.",
    "NAME_MODE": "Your profile name updates with the time on a schedule.",
    "BIO_MODE": "Your bio updates with the time on a schedule.",
    "RANDPROF_MODE": "Your profile photo and name change randomly.",
    "SIMILAR_MODE": "Your name and photo mimic another user.",
    "AUTO_MODE": "Automatic replies are sent to incoming messages.",
    "SIGN_MODE": "A signature is added to every message you send.",
    "EMOJI_MODE": "Emojis in your messages are converted automatically.",
    "MEDIAPV_MODE": "Media from private chats is saved for you.",
    "TIMER_MODE": "Self-destructing media is saved before it disappears.",
    "MUTEPV_MODE": "Private chats from selected users stay silent.",
    "LOVKPV_MODE": "Private chats are locked to the allowed users.",
    "ANTI_SPAM": "Flooding in your chats is detected and stopped.",
    "REPEAT_ALL": "Your messages are repeated back in chosen chats.",
    "REACTION_ALL": "Reactions are added to incoming messages.",
    "POKER_ALL": "Poker replies are sent in chosen chats.",
    "ANTIFORWARD_MODE": "Forwarded messages are blocked or reported.",
    "ANTIEDIT_MODE": "Edited messages are recorded and shown to you.",
    "AUTODELETE_MODE": "Your sent messages delete themselves after a delay.",
    "AUTOEDIT_MODE": "Your messages are edited automatically as you send them.",
    "SMEDIT_MODE": "Smart edit tidies your text while you send it.",
    "DELENEMY_MSGS": "Messages from enemies are removed on sight.",
    "READALL_MODE": "All incoming messages are marked as read.",
    "READMENTION_MODE": "Mentions are marked as read.",
    "READPV_MODE": "Private messages are marked as read.",
    "READGP_MODE": "Group messages are marked as read.",
    "READCH_MODE": "Channel posts are marked as read.",
    "RMUSIC_MODE": "A random music track is shared on schedule.",
    "AUTOTR_MODE": "Your messages are translated automatically.",
    "COMMENT_MODE": "A comment is posted under new channel posts.",
    "LOVE_MODE": "Love messages are sent on schedule.",
    "ALARM_MODE": "Alarms ring at the times you set.",
    "WELCOME_MODE": "New members get a welcome message.",
    "GOODBY_MODE": "Members who leave get a goodbye message.",
    "AUTOJOIN_MODE": "You join links you receive automatically.",
    "AUTOLEAVE_MODE": "You leave chats automatically when conditions match.",
    "CHSIGN_MODE": "A signature is added to your channel posts.",
    "ANTISPAMPV_MODE": "Spam in private chats is handled for you.",
    "ANTISPAMPVWARN_MODE": "Spammers get a warning before action is taken.",
    "COPYACTION_MODE": "Typing and other actions are copied from the chat.",
    "ACTION_MODE": "A chat action is shown whenever you send messages.",
    "TIME_FONT": "The clock in your name and bio uses this font.",
    "EDIT_MODE": "Edited messages use this formatting.",
    "ACTION_TYPE": "This is the action shown in chats.",
    "ANTISPAMPV_TYPE": "This is how private spammers are handled.",
}


def _describe(key, active):
    base = key.replace("_CHATS", "_MODE") if key.endswith("_CHATS") else key
    text = MODE_INFO.get(key) or MODE_INFO.get(base) or ""
    if not text:
        return ""
    return text if active else "Turned off: " + text[0].lower() + text[1:]


def _account(event):
    return getattr(event, "user", None) or event.client


def _db(event):
    account = _account(event)
    return getattr(account, "DB", None) or getattr(event.client, "DB", None)


def _tx(key, **values):
    text = STRINGS.get(key, key)
    return text.format(**values) if values else text


def _snapshot(event):
    db = _db(event)
    data = {key: db.get_key(key) for key in list(_defaults(event)) + list(LIST_DEFAULTS)
            + ["TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE", "PANEL_LOOK", "PANEL_FONT"]}
    return {k: v for k, v in data.items() if v is not None}


def _restore(event, data):
    db = _db(event)
    defaults = {**_defaults(event), **{k: list(v) for k, v in LIST_DEFAULTS.items()}}
    for key in list(defaults) + ["TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE", "PANEL_LOOK", "PANEL_FONT"]:
        if key in data:
            db.set_key(key, data[key])
        elif key in defaults:
            db.set_key(key, defaults[key])
        else:
            db.set_key(key, None)


def _name(event, key):
    return _tx("mode_" + key)


def _icon(key):
    for token, icon in MODE_ICONS.items():
        if token in key:
            return icon
    return ""


def _mention(event):
    account = _account(event)
    me = getattr(account, "me", None)
    return client.functions.mention(me) if me else "—"


def _onoff(event, enabled):
    return "✔" if enabled else "✖"


def _th():
    from TNTSelf import panelthemes
    return panelthemes


def _fx(event, text):
    return _th().fx(event, text)


def _fmt_label(event, label, active):
    return _th().fmt_label(event, label, active)


def _divider(event):
    return _th().divider(event)


def _progress(enabled, total, length=10):
    if total <= 0:
        return "▱" * length
    filled = max(0, min(length, round(enabled / total * length)))
    return "▰" * filled + "▱" * (length - filled)


def _defaults(event):
    keys = dict(BASE_BOOL_DEFAULTS)
    for key in getattr(client.functions, "PVFILTERS", []):
        keys[key] = "OFF"
    return keys


def _counts(event):
    db = _db(event)
    enabled = disabled = 0
    for key, default in _defaults(event).items():
        value = (db.get_key(key) if db else None) or default
        if value == "ON":
            enabled += 1
        else:
            disabled += 1
    return enabled, disabled


def _category_stats(event):
    db = _db(event)
    return [(key, sum(1 for item in keys if ((db.get_key(item) if db else None) or BASE_BOOL_DEFAULTS.get(item, "OFF")) == "ON"), len(keys))
            for key, (_, keys) in CATEGORY_KEYS.items()]


def _header(event, page):
    return _th().header(event, page)


def _button(event, label, data):
    # Inline messages are sent by the helper bot; bind actions to their creator.
    owner_id = int(getattr(event, "sender_id", 0) or 0)
    return Button.inline(label, data=f"TP:{owner_id}:{data}")


def _section(event, key):
    rows = []
    if getattr(event, "_panel_secs", 0):
        rows.append(_divider(event))
    event._panel_secs = getattr(event, "_panel_secs", 0) + 1
    rows.append([_button(event, _th().fmt_section(event, _tx(key)), "Empty")])
    return rows


def _mode_button(event, key, value_type="Turn", value=None, default="OFF", show=None):
    db = _db(event)
    current = db.get_key(key) if db else None
    current = default if current is None else current
    label = show or _name(event, key)
    if value_type == "Turn":
        target = "OFF" if current == "ON" else "ON"
        active = current == "ON"
        action = "Turn"
    elif value_type == "Mode":
        active = str(current) == str(value)
        target = value
        action = "Mode"
    elif value_type == "ModeDel":
        active = str(current) == str(value)
        target = value
        action = "ModeDel"
    else:
        raise ValueError("Unsupported panel button type")
    chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    page = getattr(event, "_panel_page", 1)
    return _button(event, _fmt_label(event, label, active), f"Set:{key}:{target}:{action}:{chatid}:{page}")


def _chat_button(event, key, chatid, default=None, show=None):
    db = _db(event)
    chats = (db.get_key(key) if db else None) or default or []
    try:
        contains = int(chatid) in [int(x) for x in chats]
    except (TypeError, ValueError):
        contains = False
    adding = not contains
    active = adding if key == "SELFCHATS" else contains
    label = show or _name(event, key)
    target = "add" if adding else "del"
    panel_chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    panel_page = getattr(event, "_panel_page", 1)
    return _button(event, _fmt_label(event, label, active), f"Set:{key}:{target}:Chat:{panel_chatid}:{panel_page}")


def _chatmode_button(event, key, chatid, value, default=None, show=None):
    db = _db(event)
    chats = (db.get_key(key) if db else None) or default or {}
    active = str(chats.get(int(chatid), "")) == str(value) if isinstance(chats, dict) else False
    label = show or f"{_name(event, key)} · {value}"
    panel_chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    panel_page = getattr(event, "_panel_page", 1)
    return _button(event, _fmt_label(event, label, active), f"Set:{key}:{value}:ChatMode:{panel_chatid}:{panel_page}")


_ACTIVE_COLS = {"n": None}


def _chunks(items, size=2):
    if size == 2 and _ACTIVE_COLS["n"]:
        return _th().chunk(items, _ACTIVE_COLS["n"])
    return [items[i:i + size] for i in range(0, len(items), size)]


def _system_status(event):
    lines = []
    try:
        from TNTSelf.functions.registry import REGISTRY
        summary = REGISTRY.summary()
    except Exception:
        summary = None
    try:
        started = getattr(_account(event), "START_TIME", None) or getattr(client, "START_TIME", None)
        uptime = client.functions.convert_time(time.time() - started) if started else "—"
    except Exception:
        uptime = "—"
    try:
        from pathlib import Path
        version = (Path(__file__).resolve().parents[2] / "VERSION").read_text(encoding="utf-8").strip()
    except Exception:
        version = "—"
    lines.append(f"**{_tx('status_block')}**")
    lines.append(f"{_tx('uptime')}: **{uptime}**")
    lines.append(f"{_tx('version')}: **{version}**")
    healthy = True
    if summary:
        lines.append(f"{_tx('plugins_loaded')}: **{summary['loaded']}/{summary['total']}**")
        lines.append(f"{_tx('plugins_failed')}: **{summary['failed']}**")
        lines.append(f"{_tx('dup_cmds')}: **{summary['duplicates']}**")
        lines.append(f"{_tx('rt_errors')}: **{summary['runtime_errors']}**")
        healthy = not summary["failed"] and not summary["runtime_errors"]
    lines.append("")
    lines.append((_tx("status_ok")) if healthy else (_tx("status_warn")))
    return "\n".join(lines)


def _build_page(event, chatid, page):
    event._panel_chatid = int(chatid)
    event._panel_page = int(page)
    event._panel_secs = 0
    rows = []
    if page == 1:
        rows += _section(event, "self")
        rows.append([_chat_button(event, "SELFCHATS", chatid, []), _mode_button(event, "SELFALL", default="ON")])
        rows += _section(event, "profile")
        rows += _chunks([_mode_button(event, key) for key in ("NAME_MODE", "BIO_MODE", "RANDPROF_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE")])
        rows += _section(event, "activity")
        rows += _chunks([_mode_button(event, key, default="ON" if key == "QUICK_MODE" else "OFF")        _mode_button(event, key, default="ON" if key == "QUICK_MODE" else "OFF") for key in ("ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE")])
        rows += _section(event, "security")
        rows.append([_mode_button(event, "ANTI_SPAM", default="ON")])
    elif page == 2:
        rows += _section(event, "automation")
        for key in ("REPEAT", "REACTION", "POKER"):
            rows.append([_chat_button(event, key + "_CHATS", chatid, []), _mode_button(event, key + "_ALL")])
        rows += _section(event, "message_handling")
        keys = ["ANTIFORWARD_MODE", "ANTIEDIT_MODE", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "DELENEMY_MSGS", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]
        controls = [_mode_button(event, key) for key in keys]
        controls.insert(5, _chat_button(event, "READ_CHATS", chatid, []))
        rows += _chunks(controls, 2)
    elif page == 3:
        rows += _section(event, "extra")
        keys = ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]
        rows += _chunks([_mode_button(event, key) for key in keys], 2)
        rows += _section(event, "antispam_type")
        rows.append([_mode_button(event, "ANTISPAMPV_TYPE", "Mode", "Mute", "Mute", _tx("mute")),
                     _mode_button(event, "ANTISPAMPV_TYPE", "Mode", "Block", "Mute", _tx("block"))])
    elif page == 4:
        rows += _section(event, "time_font")
        now = datetime.now().strftime("%H:%M")
        options = [("random", _tx("random_font")), ("random2", _tx("random_font2"))]
        for font in getattr(client.functions, "FONTS", []):
            options.append((font, client.functions.create_font(now, font)))
        font_buttons = [_mode_button(event, "TIME_FONT", "Mode", value, 1, label) for value, label in options]
        width = _th().font_columns(event)
        rows += [font_buttons[i:i + width] for i in range(0, len(font_buttons), width)]
    elif page == 5:
        rows += _section(event, "edit_style")
        rows += _chunks([_mode_button(event, "EDIT_MODE", "ModeDel", value, "", value.title()) for value in getattr(client.functions, "EDITS", {})], 2)
    elif page == 6:
        rows += _section(event, "action_targets")
        rows.append([_chat_button(event, "COPYACTION_CHATS", chatid, [], _tx("copy_action")),
                     _mode_button(event, "COPYACTION_MODE", default="OFF", show=_tx("copy_action_all"))])
        rows.append([_chat_button(event, "ACTION_CHATS", chatid, [], _tx("send_action")),
                     _mode_button(event, "ACTION_MODE", default="OFF", show=_tx("send_action_all"))])
        rows += _section(event, "action_type")
        actions = getattr(client.functions, "ACTIONS", [])
        rows += _chunks([_mode_button(event, "ACTION_TYPE", "Mode", action, "random", action.replace("record-", "Rec ").title()) for action in actions], 3)
    elif page == 7:
        rows += _section(event, "filters")
        filters = getattr(client.functions, "PVFILTERS", [])
        rows += _chunks([_mode_button(event, key, default="OFF", show=key.split("_")[-1].title()) for key in filters], 2)
    elif page == 8:
        rows += _section(event, "dashboard")
        for key in CATEGORY_KEYS:
            title = _tx("category_" + key)
            rows.append([_button(event, f"✔ │ {_tx('bulk_enable')} {title}", f"Bulk:{key}:ON:{chatid}:8"),
                         _button(event, f"✖ │ {_tx('bulk_disable')} {title}", f"Bulk:{key}:OFF:{chatid}:8")])
        rows.append([_button(event, _tx("refresh"), f"Page:{chatid}:8")])
    elif page == 10:
        rows += _section(event, "themes")
        rows += _th().themes_rows(event, chatid)
    elif page == 9:
        rows += _section(event, "presets")
        rows += _chunks([_button(event, _tx("preset_" + name), f"Preset:{name}:{chatid}:9") for name in PRESETS], 2)
        rows += _section(event, "snapshots")
        rows.append([_button(event, _tx("snap_save"), f"Snap:save:{chatid}:9"),
                     _button(event, _tx("snap_restore"), f"Snap:restore:{chatid}:9")])
        rows.append([_button(event, _tx("snap_undo"), f"Snap:undo:{chatid}:9")])
        rows += _section(event, "backup")
        rows.append([_button(event, _tx("view_config"), f"ViewConfig:{chatid}:9"),
                     _button(event, _tx("export_config"), f"ExportConfig:{chatid}:9")])
        rows.append([_button(event, _tx("reset_all"), f"ResetAsk:{chatid}:9")])
    return rows


def _home_buttons(event, chatid):
    return _th().home_buttons(event, chatid)


def _nav(event, chatid, page):
    return _th().nav(event, chatid, page)


def _label_style(event, label, data):
    """Green for ON toggles, red for OFF toggles and Close, blue for everything else."""
    data = str(data or "")
    if "Empty" in data:
        return "default"
    if "Close" in data:
        return "danger"
    if ":Set:" in data or ":Chat:" in data:
        try:
            th = _th().theme(event)
            on, off = th["on"], th["off"]
        except Exception:
            return "primary"
        if label.startswith(off) or label.endswith(off) or label.strip().endswith(off):
            return "danger"
        if label.startswith(on) or label.endswith(on):
            return "success"
    return "primary"


def _inline_only(rows, event=None):
    """Rebuild every keyboard item as an inline button to prevent mixed markup."""
    normalized = []
    for row in rows or []:
        if not isinstance(row, (list, tuple)):
            row = [row]
        clean_row = []
        for item in row:
            raw = item[0] if isinstance(item, tuple) and item else item
            label = getattr(raw, "text", None)
            data = getattr(raw, "callback_data", None)
            if label is None:
                continue
            if data is None and getattr(raw, "url", None):
                clean_row.append(raw)
                continue
            if event is not None:
                label = _fx(event, label)
            clean_row.append(Button.inline(str(label), data=data if data is not None else b"Empty",
                                           style=_label_style(event, str(label), data)))
        if clean_row:
            normalized.append(clean_row)
    return normalized


def _buttons(event, chatid, page):
    _ACTIVE_COLS["n"] = _th().layout(event)
    try:
        rows = _home_buttons(event, chatid) if page == 0 else _build_page(event, chatid, page) + _nav(event, chatid, page)
    finally:
        _ACTIVE_COLS["n"] = None
    rows.append([_button(event, _th().close_label(event), "ClosePanel")])
    return _inline_only(rows, event)


def _render(event, page):
    return _th().render_text(event, page)


@client.Command(command="Panel2")
async def panel(event):
    await event.edit(_tx("wait"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Panel:{event.chat_id}:0")
        if not result:
            return await event.edit(_tx("inline_unavailable"))
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_tx("open_failed") + "\n" + str(exc)[:180])


@client.Command(command="PanelPv2")
async def panelpv(event):
    await event.edit(_tx("wait"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Panel:{event.chat_id}:0")
        if not result:
            return await event.edit(_tx("inline_unavailable_short"))
        await result[0].click(event.client.me.id)
        await event.delete()
    except Exception as exc:
        await event.edit(_tx("saved_failed") + "\n" + str(exc)[:180])


@client.Inline(pattern=r"Panel:(-?\d+):(\d+)")
async def inlinepanel(event):
    page = max(0, min(PAGES_COUNT, int(event.pattern_match.group(2))))
    chatid = int(event.pattern_match.group(1))
    await event.answer([event.builder.article("TNT SELF · Control Center", text=_render(event, page), buttons=_buttons(event, chatid, page))])


@client.Callback(data=r"^TP:(\d+):Page:(-?\d+):(\d+)$")
async def panelpages(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    page = max(0, min(PAGES_COUNT, page))
    await event.edit(text=_render(event, page), buttons=_buttons(event, chatid, page))


@client.Callback(data=r"^TP:(\d+):Empty$")
async def panel_empty(event):
    await event.answer()


@client.Callback(data=r"^TP:(\d+):Set:([^:]+):([^:]*):([^:]+):(-?\d+):(\d+)$")
async def setpanel(event):
    key, value, action, panel_chatid, panel_page = [event.data_match.group(i).decode("utf-8") for i in (2, 3, 4, 5, 6)]
    panel_chatid, panel_page = int(panel_chatid), max(0, min(PAGES_COUNT, int(panel_page)))
    allowed = set(_defaults(event)) | {
        "SELFCHATS", "REPEAT_CHATS", "REACTION_CHATS", "POKER_CHATS", "READ_CHATS",
        "COPYACTION_CHATS", "ACTION_CHATS", "TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE",
    }
    if key not in allowed:
        return await event.answer(_tx("not_found"), alert=True)
    db = _db(event)
    if action == "Turn":
        if value not in ("ON", "OFF"):
            return await event.answer(_tx("invalid"), alert=True)
        db.set_key(key, value)
        on = value == "ON"
        notice = _th().notice(event, f"**{_name(event, key)}** is now **{'ON' if on else 'OFF'}**", _describe(key, on), on)
    elif action in ("Mode", "ModeDel"):
        current = db.get_key(key)
        new_value = None if action == "ModeDel" and str(current) == value else value
        db.set_key(key, new_value)
        notice = _th().notice(event, f"**{_name(event, key)}** is now set to **{new_value}**" if new_value
                              else f"**{_name(event, key)}** was cleared", _describe(key, bool(new_value)), bool(new_value))
    elif action == "Chat":
        chats = db.get_key(key) or []
        if not isinstance(chats, list):
            chats = list(chats) if isinstance(chats, (tuple, set)) else []
        chatid = panel_chatid
        if value == "add" and chatid not in chats:
            chats.append(chatid)
        elif value == "del":
            chats = [item for item in chats if int(item) != chatid]
        else:
            return await event.answer(_tx("invalid"), alert=True)
        db.set_key(key, chats)
        added = value == "add"
        if key == "SELFCHATS":
            notice = _th().notice(event, "**Self** is now **disabled** in this chat" if added else "**Self** is now **enabled** in this chat",
                                  "Self commands " + ("will be ignored here." if added else "work here again."), not added)
        else:
            notice = _th().notice(event, f"**{_name(event, key)}** is now **{'ON' if added else 'OFF'}**",
                                  _describe(key, added), added)
    elif action == "ChatMode":
        chats = db.get_key(key) or {}
        if not isinstance(chats, dict):
            chats = {}
        chats[panel_chatid] = value
        db.set_key(key, chats)
        notice = _th().notice(event, f"**{_name(event, key)}** is now set to **{value}** in this chat", _describe(key, True), True)
    else:
        return await event.answer(_tx("invalid"), alert=True)
    page = panel_page
    await event.edit(text=(_fx(event, notice) + "\n\n" if notice else "") + _render(event, page), buttons=_buttons(event, panel_chatid, page))


@client.Callback(data=r"^TP:(\d+):Bulk:([a-z]+):(ON|OFF):(-?\d+):(\d+)$")
async def bulkaction(event):
    category, state = event.data_match.group(2).decode("utf-8"), event.data_match.group(3).decode("utf-8")
    panel_chatid, panel_page = int(event.data_match.group(4)), int(event.data_match.group(5))
    if category not in CATEGORY_KEYS:
        return await event.answer(_tx("invalid"), alert=True)
    db = _db(event)
    for key in CATEGORY_KEYS[category][1]:
        db.set_key(key, state)
    label = _tx("category_" + category)
    notice = f"{_tx('enabled_all' if state == 'ON' else 'disabled_all')} {label}"
    await event.edit(text=_fx(event, notice) + "\n\n" + _render(event, panel_page), buttons=_buttons(event, panel_chatid, panel_page))


@client.Callback(data=r"^TP:(\d+):ViewConfig:(-?\d+):(\d+)$")
async def viewconfig(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    db = _db(event)
    lines = [_tx("config_title"), ""]
    for key, default in _defaults(event).items():
        value = db.get_key(key)
        lines.append(f"• {key}: {value if value is not None else default}")
        lines.append(f"• {key}: {value if value is not None else default}")
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE", "PANEL_LOOK", "PANEL_FONT"):
        value = db.get_key(key)
        if value is not None:
            lines.append(f"• {key}: {value}")
    buttons = [[_button(event, _tx("back"), f"Page:{chatid}:{page}")]]
    await event.edit(text=_fx(event, "\n".join(lines)[:3900]), buttons=_inline_only(buttons, event))


@client.Callback(data=r"^TP:(\d+):ExportConfig:(-?\d+):(\d+)$")
async def export_config(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    db = _db(event)
    lines = [_tx("config_title"), ""]
    for key, default in _defaults(event).items():
        value = db.get_key(key)
        lines.append(f"{key} = {value if value is not None else default}")
        lines.append(f"{key} = {value if value is not None else default}")
    for key in LIST_DEFAULTS:
        value = db.get_key(key)
        lines.append(f"{key} = {value if value is not None else []}")
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE", "PANEL_LOOK", "PANEL_FONT"):
        value = db.get_key(key)
        if value is not None:
            lines.append(f"{key} = {value}")
    await event.edit(text="CONFIG EXPORT\n\n" + "\n".join(lines)[:3700],
                     buttons=_inline_only([[_button(event, _tx("back"), f"Page:{chatid}:{page}")]], event))


@client.Callback(data=r"^TP:(\d+):ResetAsk:(-?\d+):(\d+)$async def resetconfirm(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    db = _db(event)
    for key, default in _defaults(event).items():
        db.set_key(key, default)
    for key, default in LIST_DEFAULTS.items():
        db.set_key(key, list(default))
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE"):
        db.set_key(key, None)
    await event.edit(text=_fx(event, _tx("reset_done")) + "\n\n" + _render(event, page), buttons=_buttons(event, chatid, page))


@client.Callback(data=r"^TP:(\d+):ClosePanel$")
async def closepanel(event):
    await event.edit(text=_fx(event, _tx("closed")))


@client.Callback(data=r"^TP:(\d+):Preset:([a-z]+):(-?\d+):(\d+)$")
async def apply_preset(event):
    name, chatid, page = event.data_match.group(2).decode("utf-8"), int(event.data_match.group(3)), int(event.data_match.group(4))
    if name not in PRESETS:
        return await event.answer(_tx("invalid"), alert=True)
    db = _db(event)
    db.set_key("PANEL_UNDO", _snapshot(event))
    for key, value in PRESETS[name].items():
        db.set_key(key, value)
    notice = _tx("preset_applied", name=_tx("preset_" + name))
    await event.edit(text=_fx(event, notice) + "\n\n" + _render(event, page), buttons=_buttons(event, chatid, page))


@client.Callback(data=r"^TP:(\d+):Snap:(save|restore|undo):(-?\d+):(\d+)$")
async def snapshots(event):
    action, chatid, page = event.data_match.group(2).decode("utf-8"), int(event.data_match.group(3)), int(event.data_match.group(4))
    db = _db(event)
    if action == "save":
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        data = _snapshot(event)
        data["_time"] = stamp
        db.set_key("PANEL_SNAPSHOT", data)
        notice = _tx("snap_saved", time=stamp)
    else:
        source = db.get_key("PANEL_SNAPSHOT" if action == "restore" else "PANEL_UNDO")
        if not isinstance(source, dict) or not source:
            return await event.answer(_tx("snap_none"), alert=True)
        if action == "restore":
            db.set_key("PANEL_UNDO", _snapshot(event))
        _restore(event, {k: v for k, v in source.items() if not k.startswith("_")})
        notice = _tx("snap_restored" if action == "restore" else "snap_undone")
    await event.edit(text=_fx(event, notice) + "\n\n" + _render(event, page), buttons=_buttons(event, chatid, page))


@client.Command(command="PanelStatus")
async def panel_status(event):
    db = _db(event)
    lines = ["**" + _tx("search_settings") + "**", ""]
    total = 0
    for key, (_, keys) in CATEGORY_KEYS.items():
        active = [_name(event, item) for item in keys if ((db.get_key(item) if db else None) or BASE_BOOL_DEFAULTS.get(item, "OFF")) == "ON"]
        total += len(active)
        if active:
            lines.append(f"**{_tx('category_' + key)}**\n   " + " · ".join(active))
    lines.append("")
    lines.append(f"{_progress(total, sum(len(k) for _, k in CATEGORY_KEYS.values()))}  **{total}**")
    await event.edit("\n".join(lines)[:3900])


@client.Command(command=r"PanelPreset\s+([A-Za-z]+)")
async def panel_preset_cmd(event):
    name = event.pattern_match.group(1).lower()
    if name not in PRESETS:
        return await event.edit(_tx("invalid") + ": " + " / ".join(PRESETS))
    db = _db(event)
    db.set_key("PANEL_UNDO", _snapshot(event))
    for key, value in PRESETS[name].items():
        db.set_key(key, value)
    await event.edit(_tx("preset_applied", name=_tx("preset_" + name)))


from TNTSelf import panelthemes  # noqa: E402,F401  registers the theme and font callbacks```