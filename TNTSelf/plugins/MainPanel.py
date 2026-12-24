from __future__ import annotations

import os
import time
from datetime import datetime
from TNTSelf.compat import Button
from TNTSelf import client
from TNTSelf import panelsettings, panelthemes  # noqa: F401  (registers the theme buttons)

STRINGS = {
    "home_title": "TNT Self · Control Center",
    "account": "Account",
    "settings": "Settings",
    "enabled": "Enabled",
    "disabled": "Disabled",
    "wait": "Please Wait...",
    "open_failed": "**֍ Could Not Open The Panel. Try PanelPv In Saved Messages.**",
    "saved_failed": "**֍ Could Not Open The Panel In Saved Messages.**",
    "on": "ON",
    "off": "OFF",
    "intro": "Welcome Back. Pick A Section Below And Every Change Is Saved The Moment You Tap It.",
    "personal": "Your Personal Telegram Control Center",
    "tap": "Tap Any Button To Switch It On Or Off. Changes Apply Instantly.",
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
    "reset_warn": "**֍ Reset ALL Settings To Their Defaults? This Cannot Be Undone.**",
    "yes_reset": "Yes, Reset",
    "cancel": "Cancel",
    "reset_done": "**֍ All Settings Were Reset To Their Defaults.**",
    "config_title": "Current Configuration",
    "back": "↩ Back",
    "closed": "**֍ Control Panel Closed. Send Panel To Open It Again.**",
    "enabled_all": "Enabled All Settings In",
    "disabled_all": "Disabled All Settings In",
    "self_allowed": "Self Is Enabled In This Chat",
    "self_blocked": "Self Is Disabled In This Chat",
    "for_chat_on": "Enabled For This Chat",
    "for_chat_off": "Disabled For This Chat",
    "not_found": "This Setting Is No Longer Available.",
    "invalid": "Invalid Panel Action.",
    "mode_SELFCHATS": "Self In This Chat",
    "mode_SELFALL": "Self In All Chats",
    "mode_NAME_MODE": "Name",
    "mode_BIO_MODE": "Bio",
    "mode_RANDPROF_MODE": "Random Profile",
    "mode_SIMILAR_MODE": "Similar",
    "mode_SIGN_MODE": "Sign",
    "mode_EMOJI_MODE": "Emoji",
    "mode_ONLINE_MODE": "Online",
    "mode_QUICK_MODE": "Quick Replies",
    "mode_AUTO_MODE": "Auto",
    "mode_TIMER_MODE": "Timer Save",
    "mode_MEDIAPV_MODE": "Media Save",
    "mode_MUTEPV_MODE": "Mute Private",
    "mode_LOVKPV_MODE": "Lock Private",
    "mode_ANTI_SPAM": "Anti Spam",
    "mode_REPEAT_MODE": "Repeat",
    "mode_REACTION_MODE": "Reaction",
    "mode_POKER_ALL": "Poker",
    "mode_ANTIFORWARD_MODE": "Anti Forward",
    "mode_ANTIEDIT_MODE": "Anti Edit",
    "mode_AUTODELETE_MODE": "Auto Delete",
    "mode_AUTOEDIT_MODE": "Auto Edit",
    "mode_SMEDIT_MODE": "Smart Edit",
    "mode_DELENEMY_MSGS": "Delete Enemy Messages",
    "mode_READALL_MODE": "Mark All Read",
    "mode_READMENTION_MODE": "Mark Mentions Read",
    "mode_READPV_MODE": "Mark Private Read",
    "mode_READGP_MODE": "Mark Groups Read",
    "mode_READCH_MODE": "Mark Channels Read",
    "mode_RMUSIC_MODE": "Random Music",
    "mode_AUTOTR_MODE": "Auto Translate",
    "mode_COMMENT_MODE": "Comment",
    "mode_LOVE_MODE": "Love",
    "mode_WELCOME_MODE": "Welcome",
    "mode_GOODBY_MODE": "Goodbye",
    "mode_AUTOJOIN_MODE": "Auto Join",
    "mode_AUTOLEAVE_MODE": "Auto Leave",
    "mode_CHSIGN_MODE": "Channel Sign",
    "mode_ANTISPAMPV_MODE": "Anti-spam Private",
    "mode_ANTISPAMPVWARN_MODE": "Anti-spam Warning",
    "mode_COPYACTION_MODE": "Copy Action All",
    "mode_ACTION_MODE": "Send Action All",
    "mode_READ_CHATS": "Read In This Chat",
    "mode_COPYACTION_CHATS": "Copy Action In This Chat",
    "mode_ACTION_CHATS": "Send Action In This Chat",
    "mode_TIME_FONT": "Time Font",
    "mode_EDIT_MODE": "Edit Style",
    "mode_ANTISPAMPV_TYPE": "Anti-spam Type",
    "page_1_name": "General",
    "page_1_desc": "Core Self, Profile And Activity Settings",
    "page_2_name": "Automation",
    "page_2_desc": "Repeats, Reactions, Message Handling And Read Settings",
    "page_3_name": "Extra",
    "page_3_desc": "Extra Modules And Anti-spam Settings",
    "page_4_name": "Time Font",
    "page_4_desc": "Choose A Font And Preview The Clock",
    "page_5_name": "Edit Style",
    "page_5_desc": "Choose Formatting For Edited Messages",
    "page_6_name": "Actions",
    "page_6_desc": "Manage Actions And Their Target Chats",
    "page_7_name": "Filters",
    "page_7_desc": "Manage Media And Private-message Filters",
    "page_8_name": "Dashboard",
    "page_8_desc": "System Status, Category Overview And Bulk Controls",
    "page_9_name": "Backup & Presets",
    "themes": "Themes & Font",
    "page_10_name": "Themes",
    "page_10_desc": "Ready-made Looks And Fonts For The Whole Panel",
    "page_9_desc": "Presets, Snapshots, Configuration Export And Reset",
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
    "bulk_enable": "Enable All",
    "bulk_disable": "Disable All",
    "inline_unavailable": "**֍ Inline Panel Is Unavailable. Try PanelPv In Saved Messages.**",
    "inline_unavailable_short": "**֍ Inline Panel Is Unavailable.**",
    "meta_help": "Interactive Control Center For Self Settings, Automation, Filters And Appearance.",
    "meta_panel": "Open The Control Panel In The Current Chat.",
    "meta_panelpv": "Open The Control Panel In Saved Messages If Inline Mode Is Unavailable.",
    "mode_REPEAT_CHATS": "Repeat In This Chat",
    "mode_REACTION_CHATS": "Reaction In This Chat",
    "mode_POKER_CHATS": "Poker In This Chat",
    "export_config": "Export Configuration",
    "presets": "Quick Presets",
    "snapshots": "Snapshots",
    "preset_focus": "Focus",
    "preset_privacy": "Max Privacy",
    "preset_social": "Social",
    "preset_minimal": "Minimal",
    "snap_save": "Save Snapshot",
    "snap_restore": "Restore Snapshot",
    "snap_undo": "↩ Undo Last Change",
    "preset_applied": "Preset Applied: {name}",
    "snap_saved": "Snapshot Saved ({time})",
    "snap_restored": "Snapshot Restored",
    "snap_undone": "↩ Previous Settings Restored",
    "snap_none": "No Snapshot Found.",
    "snap_info": "Last Snapshot: {time}",
    "snap_empty": "No Snapshot Saved Yet.",
    "search_settings": "Active Now",
    "status_block": "System",
    "uptime": "Uptime",
    "version": "Version",
    "plugins_loaded": "Plugins Loaded",
    "plugins_failed": "Failed Plugins",
    "dup_cmds": "Duplicate Commands",
    "rt_errors": "Runtime Errors",
    "categories_overview": "Category Overview",
    "refresh": "Refresh",
    "status_ok": "All Systems Operational",
    "status_warn": "Attention Needed",
    "page_label": "Page"
}

__NAME__ = "Panel"
__INFO__ = {
    "Help": STRINGS["meta_help"],
    "Commands": {
        "{CMD}Panel": {"Help": STRINGS["meta_panel"]},
        "{CMD}PanelPv": {"Help": STRINGS["meta_panelpv"]},
        "{CMD}PanelStatus": {"Help": "Text Summary Of Every Enabled Mode, Grouped By Category."},
        "{CMD}PanelPreset <Name>": {"Help": "Apply A Preset: Focus, Privacy, Social, Minimal (Undo From The Panel).", 
                                    "Input": {"<Name>": "Preset Name"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

PAGES_COUNT = 23  # highest page id
PAGE_ORDER = (1, 2, 3, 4, 5, 6, 7, *panelsettings.PAGE_IDS, 8, 9, 10)
for _page, (_title, _about) in panelsettings.PAGE_INFO.items():
    STRINGS[f"page_{_page}_name"], STRINGS[f"page_{_page}_desc"] = _title, _about

PAGE_META = {
    1: "◆", 2: "◆", 3: "◆", 4: "◆", 5: "◆", 6: "◆", 7: "◆", 8: "◆", 9: "◆",
}

BASE_BOOL_DEFAULTS = {
    "SELFALL": "ON", "ONLINE_MODE": "OFF", "QUICK_MODE": "ON", "NAME_MODE": "OFF", "BIO_MODE": "OFF", "RANDPROF_MODE": "OFF",
    "SIMILAR_MODE": "OFF", "AUTO_MODE": "OFF", "SIGN_MODE": "OFF", "EMOJI_MODE": "OFF", "MEDIAPV_MODE": "OFF",
    "TIMER_MODE": "OFF", "MUTEPV_MODE": "OFF", "LOVKPV_MODE": "OFF", "ANTI_SPAM": "ON",
    "REPEAT_MODE": "OFF", "REACTION_MODE": "OFF", "POKER_ALL": "OFF",
    "ANTIFORWARD_MODE": "OFF", "ANTIEDIT_MODE": "OFF", "AUTODELETE_MODE": "OFF", "AUTOEDIT_MODE": "OFF",
    "SMEDIT_MODE": "OFF", "DELENEMY_MSGS": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF",
    "READPV_MODE": "OFF", "READGP_MODE": "OFF", "READCH_MODE": "OFF",
    "RMUSIC_MODE": "OFF", "AUTOTR_MODE": "OFF", "COMMENT_MODE": "OFF", "LOVE_MODE": "OFF",
    "WELCOME_MODE": "OFF", "GOODBY_MODE": "OFF", "AUTOJOIN_MODE": "OFF", "AUTOLEAVE_MODE": "OFF",
    "CHSIGN_MODE": "OFF", "ANTISPAMPV_MODE": "OFF", "ANTISPAMPVWARN_MODE": "OFF",
    "COPYACTION_MODE": "OFF", "ACTION_MODE": "OFF",
}
LIST_DEFAULTS = {
    "SELFCHATS": [], "REPEAT_CHATS": [], "REACTION_CHATS": [], "POKER_CHATS": [],
    "READ_CHATS": [], "COPYACTION_CHATS": [], "ACTION_CHATS": [],
}
CATEGORY_KEYS = {
    "profile": ("", ["NAME_MODE", "BIO_MODE", "RANDPROF_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"]),
    "activity": ("", ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"]),
    "security": ("", ["ANTI_SPAM", "ANTIFORWARD_MODE", "ANTIEDIT_MODE", "DELENEMY_MSGS", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]),
    "automation": ("", ["REPEAT_MODE", "REACTION_MODE", "POKER_ALL", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]),
    "extra": ("", ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE"]),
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


PRESETS = {
    "focus": {"SELFALL": "ON", "ANTI_SPAM": "ON", "READMENTION_MODE": "ON", "ONLINE_MODE": "OFF", "WELCOME_MODE": "OFF", "REPEAT_MODE": "OFF",
              "REACTION_MODE": "OFF", "POKER_ALL": "OFF", "RMUSIC_MODE": "OFF", "QUICK_MODE": "ON"},
    "privacy": {"SELFALL": "ON", "ANTI_SPAM": "ON", "ANTIFORWARD_MODE": "ON", "ANTIEDIT_MODE": "ON", "ANTISPAMPV_MODE": "ON",
                "ANTISPAMPVWARN_MODE": "ON", "DELENEMY_MSGS": "ON", "MUTEPV_MODE": "ON", "ONLINE_MODE": "OFF", "READALL_MODE": "OFF"},
    "social": {"SELFALL": "ON", "QUICK_MODE": "ON", "REACTION_MODE": "ON", "WELCOME_MODE": "ON", "GOODBY_MODE": "ON", "LOVE_MODE": "ON",
               "RMUSIC_MODE": "ON", "ONLINE_MODE": "ON", "ANTI_SPAM": "ON"},
    "minimal": {key: ("ON" if key in ("SELFALL", "QUICK_MODE", "ANTI_SPAM") else "OFF") for key in BASE_BOOL_DEFAULTS},
}

MODE_INFO = {
    "SELFALL": "Self Commands Work In Every Chat.",
    "ONLINE_MODE": "Keeps Your Account Showing As Online.",
    "QUICK_MODE": "Quick Replies And Shortcuts React To Your Triggers.",
    "NAME_MODE": "Your Profile Name Updates With The Time On A Schedule.",
    "BIO_MODE": "Your Bio Updates With The Time On A Schedule.",
    "RANDPROF_MODE": "Your Profile Photo And Name Change Randomly.",
    "SIMILAR_MODE": "Your Name And Photo Mimic Another User.",
    "AUTO_MODE": "Automatic Replies Are Sent To Incoming Messages.",
    "SIGN_MODE": "A Signature Is Added To Every Message You Send.",
    "EMOJI_MODE": "Emojis In Your Messages Are Converted Automatically.",
    "MEDIAPV_MODE": "Media From Private Chats Is Saved For You.",
    "TIMER_MODE": "Self-destructing Media Is Saved Before It Disappears.",
    "MUTEPV_MODE": "Private Chats From Selected Users Stay Silent.",
    "LOVKPV_MODE": "Private Chats Are Locked To The Allowed Users.",
    "ANTI_SPAM": "Flooding In Your Chats Is Detected And Stopped.",
    "REPEAT_MODE": "Your Messages Are Repeated Back In Chosen Chats.",
    "REACTION_MODE": "Reactions Are Added To Incoming Messages.",
    "POKER_ALL": "Poker Replies Are Sent In Chosen Chats.",
    "ANTIFORWARD_MODE": "Forwarded Messages Are Blocked Or Reported.",
    "ANTIEDIT_MODE": "Edited Messages Are Recorded And Shown To You.",
    "AUTODELETE_MODE": "Your Sent Messages Delete Themselves After A Delay.",
    "AUTOEDIT_MODE": "Your Messages Are Edited Automatically As You Send Them.",
    "SMEDIT_MODE": "Smart Edit Refreshes The Variables Of Your Posts Every Minute.",
    "DELENEMY_MSGS": "Messages From Enemies Are Removed On Sight.",
    "READALL_MODE": "All Incoming Messages Are Marked As Read.",
    "READMENTION_MODE": "Mentions Are Marked As Read.",
    "READPV_MODE": "Private Messages Are Marked As Read.",
    "READGP_MODE": "Group Messages Are Marked As Read.",
    "READCH_MODE": "Channel Posts Are Marked As Read.",
    "RMUSIC_MODE": "A Random Music Track Is Shared On Schedule.",
    "AUTOTR_MODE": "Your Messages Are Translated Automatically.",
    "COMMENT_MODE": "A Comment Is Posted Under New Channel Posts.",
    "LOVE_MODE": "Love Messages Are Sent On Schedule.",
    "WELCOME_MODE": "New Members Get A Welcome Message.",
    "GOODBY_MODE": "Members Who Leave Get A Goodbye Message.",
    "AUTOJOIN_MODE": "You Join Links You Receive Automatically.",
    "AUTOLEAVE_MODE": "You Leave Chats Automatically When Conditions Match.",
    "CHSIGN_MODE": "A Signature Is Added To Your Channel Posts.",
    "ANTISPAMPV_MODE": "Spam In Private Chats Is Handled For You.",
    "ANTISPAMPVWARN_MODE": "Spammers Get A Warning Before Action Is Taken.",
    "COPYACTION_MODE": "Typing And Other Actions Are Copied From The Chat.",
    "ACTION_MODE": "A Chat Action Is Shown Whenever You Send Messages.",
    "TIME_FONT": "The Clock In Your Name And Bio Uses This Font.",
    "EDIT_MODE": "Edited Messages Use This Formatting.",
    "ACTION_TYPE": "This Is The Action Shown In Chats.",
    "ANTISPAMPV_TYPE": "This Is How Private Spammers Are Handled.",
}


def _describe(key, active):
    base = key.replace("_CHATS", "_MODE") if key.endswith("_CHATS") else key
    text = MODE_INFO.get(key) or MODE_INFO.get(base) or ""
    if not text:
        return ""
    return text if active else "Turned Off: " + text[0].lower() + text[1:]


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
    data = {k: v for k, v in data.items() if v is not None}
    data["CFG"] = panelsettings.dump(event)
    return data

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
    panelsettings.restore(event, data.get("CFG"))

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
    return ICON_ON if enabled else ICON_OFF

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
        raise ValueError("Unsupported Panel Button Type")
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
        rows += _chunks([_mode_button(event, key, default="ON" if key == "QUICK_MODE" else "OFF") for key in ("ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE")])
        rows += _section(event, "security")
        rows.append([_mode_button(event, "ANTI_SPAM", default="ON")])
    elif page == 2:
        rows += _section(event, "automation")
        for key, switch in (("REPEAT", "REPEAT_MODE"), ("REACTION", "REACTION_MODE"), ("POKER", "POKER_ALL")):
            rows.append([_chat_button(event, key + "_CHATS", chatid, []), _mode_button(event, switch)])
        rows += _section(event, "message_handling")
        keys = ["ANTIFORWARD_MODE", "ANTIEDIT_MODE", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "DELENEMY_MSGS", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]
        controls = [_mode_button(event, key) for key in keys]
        controls.insert(5, _chat_button(event, "READ_CHATS", chatid, []))
        rows += _chunks(controls, 2)
    elif page == 3:
        rows += _section(event, "extra")
        keys = ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]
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
    elif page in panelsettings.PAGE_IDS:
        rows += panelsettings.rows(event, int(chatid), page)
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
    if ":Set:" in data or ":Chat:" in data or ":Tog:" in data:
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


@client.Command(command="Panel")
async def panel(event):
    await event.edit(themed(_tx("wait")))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Panel:{event.chat_id}:0")
        if not result:
            return await event.edit(_tx("inline_unavailable"))
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_tx("open_failed") + "\n" + str(exc)[:180])

@client.Command(command="PanelPv")
async def panelpv(event):
    await event.edit(themed(_tx("wait")))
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
        notice = _th().notice(event, f"**{_name(event, key)}** Is Now **{'ON' if on else 'OFF'}**", _describe(key, on), on)
    elif action in ("Mode", "ModeDel"):
        current = db.get_key(key)
        new_value = None if action == "ModeDel" and str(current) == value else value
        db.set_key(key, new_value)
        notice = _th().notice(event, f"**{_name(event, key)}** Is Now Set To **{new_value}**" if new_value
                              else f"**{_name(event, key)}** Was Cleared", _describe(key, bool(new_value)), bool(new_value))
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
            notice = _th().notice(event, "**Self** Is Now **Disabled** In This Chat" if added else "**Self** Is Now **Enabled** In This Chat",
                                  "Self Commands " + ("Will Be Ignored Here." if added else "Work Here Again."), not added)
        else:
            notice = _th().notice(event, f"**{_name(event, key)}** Is Now **{'ON' if added else 'OFF'}**",
                                  _describe(key, added), added)
    elif action == "ChatMode":
        chats = db.get_key(key) or {}
        if not isinstance(chats, dict):
            chats = {}
        chats[panel_chatid] = value
        db.set_key(key, chats)
        notice = _th().notice(event, f"**{_name(event, key)}** Is Now Set To **{value}** In This Chat", _describe(key, True), True)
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

def _config_lines(event, chatid):
    db = _db(event)
    lines = []
    for key, default in _defaults(event).items():
        value = db.get_key(key)
        lines.append(f"• {key}: {value if value is not None else default}")
    for key in LIST_DEFAULTS:
        lines.append(f"• {key}: {db.get_key(key) or []}")
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE", "PANEL_LOOK", "PANEL_FONT"):
        value = db.get_key(key)
        if value is not None:
            lines.append(f"• {key}: {value}")
    return lines + panelsettings.summary(event, chatid)


@client.Callback(data=r"^TP:(\d+):ViewConfig:(-?\d+):(\d+)(?::(\d+))?$")
async def viewconfig(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    lines = _config_lines(event, chatid)
    parts = [lines[i:i + 40] for i in range(0, len(lines), 40)]
    part = int(event.data_match.group(4) or 0) % len(parts)
    buttons = []
    if len(parts) > 1:
        buttons.append([_button(event, f"{_tx('next')} {part + 1}/{len(parts)}",
                                f"ViewConfig:{chatid}:{page}:{(part + 1) % len(parts)}")])
    buttons.append([_button(event, _tx("back"), f"Page:{chatid}:{page}")])
    text = "\n".join([_tx("config_title"), "", *parts[part]])
    await event.edit(text=_fx(event, text[:3900]), buttons=_inline_only(buttons, event))


@client.Callback(data=r"^TP:(\d+):ExportConfig:(-?\d+):(\d+)$")
async def export_config(event):
    chatid = int(event.data_match.group(2))
    account = _account(event)
    os.makedirs(account.PATH, exist_ok=True)
    path = os.path.join(account.PATH, "PanelConfig.txt")
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join([_tx("config_title"), "", *_config_lines(event, chatid)]))
    try:
        await account.send_document("me", path, caption=themed("**֍ Configuration Export**"))
    finally:
        os.remove(path)
    await event.answer("The Configuration Was Sent To Saved Messages.", alert=True)

@client.Callback(data=r"^TP:(\d+):ResetAsk:(-?\d+):(\d+)$")
async def resetask(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    buttons = _inline_only([[_button(event, _tx("yes_reset"), f"ResetConfirm:{chatid}:{page}"),
                _button(event, _tx("cancel"), f"Page:{chatid}:{page}")]], event)
    await event.edit(text=_fx(event, _tx("reset_warn")), buttons=buttons)

@client.Callback(data=r"^TP:(\d+):ResetConfirm:(-?\d+):(\d+)$")
async def resetconfirm(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    db = _db(event)
    for key, default in _defaults(event).items():
        db.set_key(key, default)
    for key, default in LIST_DEFAULTS.items():
        db.set_key(key, list(default))
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE"):
        db.set_key(key, None)
    panelsettings.reset(event)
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
    await event.edit(text=themed(_fx(event, notice) + "\n\n" + _render(event, page)), buttons=_buttons(event, chatid, page))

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
    await event.edit(text=themed(_fx(event, notice) + "\n\n" + _render(event, page)), buttons=_buttons(event, chatid, page))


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
        return await event.edit(themed(_tx("invalid") + ": " + " / ".join(PRESETS)))
    db = _db(event)
    db.set_key("PANEL_UNDO", _snapshot(event))
    for key, value in PRESETS[name].items():
        db.set_key(key, value)
    await event.edit(themed(_tx("preset_applied", name=_tx("preset_" + name))))


from TNTSelf import panelthemes  # noqa: E402,F401  registers the theme and font callbacks
from TNTSelf.functions.strings import themed
