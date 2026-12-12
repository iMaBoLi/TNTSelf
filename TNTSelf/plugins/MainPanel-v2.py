from TNTSelf import client
from telethon import Button
from jdatetime import datetime

__NAME__ = "Panel"
__INFO__ = {
    "Help": "To Get The New Modern Control Center To Setting Self! Now With Full Personalization!",
    "Commands": {
        "{CMD}Panel": {
            "Help": "To Get Panel"
        },
        "{CMD}PanelPv": {
            "Help": "To Get Panel In Your Saved Message"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "changeturn":  "**➜ {} Has Been {} ✓**",
    "changemode":  "**➜ {} Has Been Set To:** ( `{}` )",
    "disablemode":  "**➜ {} Has Been Disabled ✗**",
    "changeall":  "**➜ {} For All Chats Has Been {} ✓**",
    "changechat":  "**➜ {} For This Chat Has Been {} ✓**",
    "changechatmode":  "**➜ {} For This Chat Has Been Set To:** ( `{}` )",
    "disablechatmode":  "**➜ {} For This Chat Has Been Disabled ✗**",
    "allpage": "☻︎ You Are Already In This Page!",
    "closepanel":  "**✦ The Panel Has Been Closed Successfully!**",
    "bulkon": "**➜ {} Has Been Fully Enabled ✓**",
    "bulkoff": "**➜ {} Has Been Fully Disabled ✗**",
    "resetwarn": "**⚠️ Are You Sure You Want To Reset ALL Settings To Default?**\n*This Action Cannot Be Undone.*",
    "resetdone": "**✅ All Settings Have Been Reset To Default ✓**",
}

PAGES_COUNT = 10

# ---------------------------------------------------------------------------
# Personalization tables (all pure data, no new imports needed)
# ---------------------------------------------------------------------------
THEMES = {
    "classic": {"deco": "ᯓ", "line": "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭"},
    "elegant": {"deco": "✧", "line": "•───────────────────•"},
    "modern":  {"deco": "▸", "line": "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰"},
    "minimal": {"deco": "·", "line": "─────────────────────"},
    "neon":    {"deco": "⚡", "line": "╍╍╍╍╍╍╍╍╍╍╍╍╍╍╍╍╍╍╍"},
    "nature":  {"deco": "🌿", "line": "∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼"},
}

ICON_PACKS = {
    "default": {"on": "🟢", "off": "⚪️", "name": "Default"},
    "apple":   {"on": "✅", "off": "⭕️", "name": "Apple"},
    "simple":  {"on": "✓",  "off": "✗",  "name": "Simple"},
    "round":   {"on": "🔘", "off": "⚫️", "name": "Round"},
    "mono":    {"on": "●",  "off": "○",  "name": "Mono"},
}

BUTTON_WRAPS = {
    "classic": ("« ", " »"),
    "circle":  ("( ", " )"),
    "square":  ("[ ", " ]"),
    "minimal": ("", ""),
    "arrow":   ("➜ ", ""),
}

# ---------------------------------------------------------------------------
# Page metadata (icon / breadcrumb name / short description) -> mapping
# instead of scattered literal strings inside a long if/elif chain
# ---------------------------------------------------------------------------
PAGE_META = {
    1:  {"icon": "⚙", "name": "General",    "desc": "Core self, profile and activity automation modes."},
    2:  {"icon": "🔁", "name": "Automation", "desc": "Repeat, Reaction, Poker and message handling tools."},
    3:  {"icon": "➕", "name": "Extra",      "desc": "Extra modules like Music, Translate, WelCome and GoodBy."},
    4:  {"icon": "🕒", "name": "Time Font",  "desc": "Choose the font used by the Time module. Preview is shown on every button."},
    5:  {"icon": "📝", "name": "Edit",       "desc": "Choose how your edited messages are marked."},
    6:  {"icon": "🎭", "name": "Action",     "desc": "Choose which chat action is broadcasted, and where."},
    7:  {"icon": "📥", "name": "Filters",    "desc": "Choose which media types are filtered in your Pv."},
    8:  {"icon": "🎨", "name": "Customize",  "desc": "Personalize the theme, icon pack, button style and compact mode."},
    9:  {"icon": "📊", "name": "Dashboard",  "desc": "Category-by-category overview with quick bulk actions."},
    10: {"icon": "💾", "name": "Backup",     "desc": "View your current configuration or reset everything to default."},
}

# Boolean ("Turn" type) keys used to compute the Enabled / Disabled counter.
BASE_BOOL_DEFAULTS = {
    "SELFALL": "ON", "ONLINE_MODE": "OFF", "QUICK_MODE": "ON", "NAME_MODE": "OFF", "BIO_MODE": "OFF",
    "SIMILAR_MODE": "OFF", "AUTO_MODE": "OFF", "SIGN_MODE": "OFF", "EMOJI_MODE": "OFF", "MEDIAPV_MODE": "OFF",
    "TIMER_MODE": "OFF", "MUTEPV_MODE": "OFF", "LOVKPV_MODE": "OFF", "ANTI_SPAM": "ON",
    "REPEAT_ALL": "OFF", "REACTION_ALL": "OFF", "POKER_ALL": "OFF",
    "ANTIFORWARD_MODE": "OFF", "ANTIEDIT_MODE": "OFF", "AUTODELETE_MODE": "OFF", "AUTOEDIT_MODE": "OFF",
    "SMEDIT_MODE": "OFF", "DELENEMY_MSGS": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF",
    "READPV_MODE": "OFF", "READGP_MODE": "OFF", "READCH_MODE": "OFF",
    "RMUSIC_MODE": "OFF", "AUTOTR_MODE": "OFF", "COMMENT_MODE": "OFF", "LOVE_MODE": "OFF", "ALARM_MODE": "OFF",
    "WELCOME_MODE": "OFF", "GOODBY_MODE": "OFF", "AUTOJOIN_MODE": "OFF", "AUTOLEAVE_MODE": "OFF",
    "CHSIGN_MODE": "OFF", "ANTISPAMPV_MODE": "OFF", "ANTISPAMPVWARN_MODE": "OFF",
    "COPYACTION_MODE": "OFF", "ACTION_MODE": "OFF", "COMPACT_MODE": "OFF",
}

# Extra non-boolean personalization keys reset alongside the boolean ones on "Reset All".
EXTRA_DEFAULTS = {
    "PANEL_THEME": "classic", "PANEL_ICON": "default", "BUTTON_STYLE": "classic",
}

# Category groupings used by the Dashboard page (bulk enable/disable + mini stats).
CATEGORY_KEYS = {
    "👤 Profile":    ["NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"],
    "⚡ Activity":   ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"],
    "🛡 Security":   ["ANTI_SPAM", "ANTIFORWARD_MODE", "ANTIEDIT_MODE", "DELENEMY_MSGS", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"],
    "🔁 Automation": ["REPEAT_ALL", "REACTION_ALL", "POKER_ALL", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE",
                      "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"],
    "➕ Extra":      ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE",
                      "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE"],
}

# ---------------------------------------------------------------------------
# get_modename split into small per-category dictionaries (easier to maintain)
# the merged output is byte-for-byte identical to the previous single dict
# ---------------------------------------------------------------------------
MODES_PROFILE = {
    "SELFCHATS": "Self", "SELFALL": "Self All", "NAME_MODE": "Name", "BIO_MODE": "Bio",
    "SIMILAR_MODE": "Similar", "SIGN_MODE": "Sign", "EMOJI_MODE": "Emoji",
}
MODES_ACTIVITY = {
    "ONLINE_MODE": "Online", "QUICK_MODE": "Quicks", "AUTO_MODE": "Auto", "TIMER_MODE": "Timer Save",
    "MEDIAPV_MODE": "Media Save", "MUTEPV_MODE": "MutePv", "LOVKPV_MODE": "LockPv",
}
MODES_SECURITY = {
    "ANTI_SPAM": "Anti Spam", "ANTIFORWARD_MODE": "Anti Forward", "ANTIEDIT_MODE": "Anti Edit",
    "DELENEMY_MSGS": "Delete EnemyPm", "ANTISPAMPV_MODE": "AntiSpam Pv", "ANTISPAMPVWARN_MODE": "AntiSpam Warn",
    "ANTISPAMPV_TYPE": "AntiSpam Type",
}
MODES_MESSAGE = {
    "REPEAT_MODE": "Repeat", "REPEAT_CHATS": "Repeat", "REACTION_MODE": "Reaction", "REACTION_CHATS": "Reaction",
    "POKER_MODE": "Poker", "POKER_CHATS": "Poker", "AUTODELETE_MODE": "Auto Delete", "AUTOEDIT_MODE": "Auto Edit",
    "SMEDIT_MODE": "Smart Edit",
}
MODES_READ = {
    "READ_CHATS": "MarkRead", "READALL_MODE": "MarkRead All", "READMENTION_MODE": "MarkRead Mention",
    "READPV_MODE": "MarkRead Pv", "READGP_MODE": "MarkRead Group", "READCH_MODE": "MarkRead Channel",
}
MODES_EXTRA = {
    "AUTOTR_MODE": "Translate", "COMMENT_MODE": "Comment", "LOVE_MODE": "Love", "ALARM_MODE": "Alarm",
    "WELCOME_MODE": "WelCome", "GOODBY_MODE": "GoodBy", "AUTOJOIN_MODE": "Auto Join", "AUTOLEAVE_MODE": "Auto Leave",
    "CHSIGN_MODE": "Sign Channel", "RMUSIC_MODE": "Random Music",
}
MODES_MISC = {
    "TIME_FONT": "Time Font", "EDIT_MODE": "Edit", "COPYACTION_MODE": "Copy Action", "COPYACTION_CHATS": "Copy Action",
    "ACTION_MODE": "Send Action", "ACTION_CHATS": "Send Action", "ACTION_TYPE": "Action Type",
    "PANEL_THEME": "Panel Theme", "PANEL_ICON": "Icon Pack", "BUTTON_STYLE": "Button Style", "COMPACT_MODE": "Compact Mode",
}
MODES_FILTER = {
    "FILTERPV_MEDIA": "Filter Media", "FILTERPV_TEXT": "Filter Text", "FILTERPV_PHOTO": "Filter Photo",
    "FILTERPV_VIDEO": "Filter Video", "FILTERPV_GIF": "Filter Gif", "FILTERPV_VOICE": "Filter Voice",
    "FILTERPV_MUSIC": "Filter Music", "FILTERPV_STICKER": "Filter Sticker", "FILTERPV_FILE": "Filter File",
    "FILTERPV_LINK": "Filter Link",
}

ALL_MODES = {}
for _d in (MODES_PROFILE, MODES_ACTIVITY, MODES_SECURITY, MODES_MESSAGE, MODES_READ, MODES_EXTRA, MODES_MISC, MODES_FILTER):
    ALL_MODES.update(_d)

def get_modename(mode):
    if mode in ALL_MODES:
        return ALL_MODES[mode]
    return mode.split("_")[0].title()

def get_modeicon(mode):
    if any(k in mode for k in ["ANTI", "LOVK", "MUTE", "BLOCK"]):
        return "🛡"
    if any(k in mode for k in ["AUTO", "QUICK", "RMUSIC"]):
        return "🤖"
    if "READ" in mode:
        return "📖"
    if any(k in mode for k in ["REACTION", "LOVE", "EMOJI"]):
        return "❤️"
    if any(k in mode for k in ["TIMER", "TIME", "ALARM"]):
        return "🕒"
    if any(k in mode for k in ["FILTERPV", "DELENEMY", "ANTISPAMPV"]):
        return "🚫"
    if any(k in mode for k in ["WELCOME", "GOODBY", "AUTOJOIN", "AUTOLEAVE"]):
        return "🚪"
    if any(k in mode for k in ["EDIT", "SMEDIT", "COPYACTION", "ACTION"]):
        return "✏️"
    if any(k in mode for k in ["REPEAT", "POKER", "COMMENT", "CHSIGN", "SIGN"]):
        return "💬"
    return "▹"

# ---------------------------------------------------------------------------
# Personalization-aware rendering helpers
# ---------------------------------------------------------------------------
def get_render_ctx(event):
    """
    Small per-render cache so a single page (which can contain dozens of
    buttons) only hits the DB once per personalization setting instead of
    once per button. Pure optimization - behaviour is unchanged.
    """
    ctx = getattr(event, "_panel_ctx", None)
    if ctx is None:
        DB = event.client.user.DB
        ctx = {
            "theme": DB.get_key("PANEL_THEME") or "classic",
            "icon_pack": DB.get_key("PANEL_ICON") or "default",
            "button_style": DB.get_key("BUTTON_STYLE") or "classic",
            "compact": DB.get_key("COMPACT_MODE") or "OFF",
        }
        event._panel_ctx = ctx
    return ctx

def get_onoff(event, is_on):
    ctx = get_render_ctx(event)
    icons = ICON_PACKS.get(ctx["icon_pack"], ICON_PACKS["default"])
    return icons["on"] if is_on else icons["off"]

def get_wrap(event):
    ctx = get_render_ctx(event)
    return BUTTON_WRAPS.get(ctx["button_style"], BUTTON_WRAPS["classic"])

def get_displayname(event, key, show):
    if show:
        return show
    name = get_modename(key)
    ctx = get_render_ctx(event)
    if ctx["compact"] == "ON":
        parts = name.split(" ")
        if len(parts) > 1:
            name = parts[-1]
    return f"{get_modeicon(key)} {name}"

def get_progressbar(enabled, total, length=10):
    if total <= 0:
        return "▱" * length
    filled = round((enabled / total) * length)
    return "▰" * filled + "▱" * (length - filled)

def get_enabled_disabled(event):
    DB = event.client.user.DB
    keys = dict(BASE_BOOL_DEFAULTS)
    for f in client.functions.PVFILTERS:
        keys[f] = "OFF"
    enabled = 0
    disabled = 0
    for key, default in keys.items():
        state = DB.get_key(key) or default
        if state == "ON":
            enabled += 1
        else:
            disabled += 1
    return enabled, disabled

def get_category_stats(event):
    DB = event.client.user.DB
    stats = []
    for label, keys in CATEGORY_KEYS.items():
        enabled = sum(1 for k in keys if (DB.get_key(k) or BASE_BOOL_DEFAULTS.get(k, "OFF")) == "ON")
        stats.append((label, enabled, len(keys)))
    return stats

def _grp(event, *idx):
    """Decode one or more regex match groups from a callback/inline event."""
    vals = [event.data_match.group(i).decode("utf-8") for i in idx]
    return vals[0] if len(vals) == 1 else vals

# ---------------------------------------------------------------------------
@client.Command(command="Panel")
async def panel(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, f"Panel:{chatid}:1")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Command(command="PanelPv")
async def panelpv(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, f"Panel:{chatid}:1")
    await res[0].click(event.client.me.id)
    await event.delete()

@client.Inline(pattern=r"Panel:(.*):(.*)")
async def inlinepanel(event):
    chatid = event.pattern_match.group(1)
    page = int(event.pattern_match.group(2))
    await event.answer([event.builder.article("TNTSelf - Panel", text=get_text(event, page), buttons=get_buttons(event, chatid, page))])

@client.Callback(data=r"Page:(.*):(.*)")
async def panelpages(event):
    chatid, spage = _grp(event, 1, 2)
    page = int(spage)
    try:
        await event.edit(text=get_text(event, page), buttons=get_buttons(event, chatid, page))
    except Exception:
        await event.answer(client.getstrings(STRINGS)["allpage"], alert=True)

def get_text(event, page):
    ctx = get_render_ctx(event)
    THEME = THEMES.get(ctx["theme"], THEMES["classic"])
    mention = client.functions.mention(event.client.user.me)
    enabled, disabled = get_enabled_disabled(event)
    total = enabled + disabled
    percent = round((enabled / total) * 100) if total else 0
    bar = get_progressbar(enabled, total)

    if page == 0:
        text = f"╭{THEME['line']}╮\\n"
        text += f"      {THEME['deco']} **TNT SELF · CONTROL CENTER** {THEME['deco']}\\n"
        text += f"╰{THEME['line']}╯\\n\\n"
        text += f"👤 **Account:** {mention}\\n"
        text += f"⚙️ **Settings:** {enabled} enabled · {disabled} disabled\\n"
        text += f"{bar}  `{percent}%`\\n\\n"
        text += "Select a category to open its controls. Changes are applied instantly.\\n\\n"
        text += f"{THEME['line']}\\n"
        text += "**Your personal Telegram control center**"
        return text

    meta = PAGE_META.get(page, {"icon": "❃", "name": "Panel", "desc": ""})
    text = f"╭{THEME['line']}╮\\n"
    text += f"      {THEME['deco']} **TNT SELF · CONTROL CENTER** {THEME['deco']}\\n"
    text += f"╰{THEME['line']}╯\\n\\n"
    text += f"👤 **Account:** {mention}\\n"
    text += f"🧭 **{meta['icon']} {meta['name']}**\\n"
    text += f"✅ **Enabled:** `{enabled}`    ⚪ **Disabled:** `{disabled}`\\n"
    text += f"{bar}  `{percent}%`\\n\\n"
    text += f"{THEME['line']}\\n\\n"
    text += f"{meta['desc']}\\n\\n"

    if page == 9:
        for label, e, t in get_category_stats(event):
            text += f"{label}  {get_progressbar(e, t, 8)}  `{e}/{t}`\\n"
        text += "\\n"

    text += f"{THEME['line']}\\n"
    text += "**TNT SELF · CONTROL CENTER**\\n"
    text += "Tap a setting to switch it. Use the arrows to browse sections."
    return text

def get_pages_button(chatid, opage):
    prevpage = opage - 1 if opage > 1 else PAGES_COUNT
    nextpage = opage + 1 if opage < PAGES_COUNT else 1
    return [[
        Button.inline("‹ Previous", data=f"Page:{chatid}:{prevpage}"),
        Button.inline("Next ›", data=f"Page:{chatid}:{nextpage}"),
    ]]

def create_button(event, key, value, type, settype, chatid, page, default=None, show=None):
    label = get_displayname(event, key, show)
    lwrap, rwrap = get_wrap(event)
    if type == "Turn":
        getMode = event.client.user.DB.get_key(key) or default
        value = "ON" if getMode == "OFF" else "OFF"
        svalue = get_onoff(event, getMode == "ON")
        return Button.inline(f"{lwrap}{svalue} {label}{rwrap}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "Mode":
        getMode = event.client.user.DB.get_key(key) or default
        svalue = get_onoff(event, str(getMode) == str(value))
        return Button.inline(f"{lwrap}{svalue} {label}{rwrap}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "Chat":
        chats = event.client.user.DB.get_key(key) or default
        value = "del" if int(chatid) in chats else "add"
        if key in ["SELFCHATS"]:
            ison = value == "add"
        else:
            ison = value == "del"
        svalue = get_onoff(event, ison)
        return Button.inline(f"{lwrap}{svalue} {label}{rwrap}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "ChatMode":
        chats = event.client.user.DB.get_key(key) or default
        ison = int(chatid) in chats and chats[int(chatid)] == value
        svalue = get_onoff(event, ison)
        return Button.inline(f"{lwrap}{svalue} {label}{rwrap}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")

# ---------------------------------------------------------------------------
# Per-page button builders (mapping instead of one long if/elif chain)
# ---------------------------------------------------------------------------
def build_page1(event, chatid, page):
    rows = []
    self_group = [
        create_button(event, "SELFCHATS", None, "Chat", "Chat", chatid, page, []),
        create_button(event, "SELFALL", None, "Turn", "Turn", chatid, page, "ON"),
    ]
    rows.append([Button.inline("━━ 🔐 Self ━━", data="Empty")])
    rows += list(client.functions.chunks(self_group, 2))

    profile_group = [create_button(event, m, None, "Turn", "Turn", chatid, page, "OFF")
                      for m in ["NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"]]
    rows.append([Button.inline("━━ 👤 Profile ━━", data="Empty")])
    rows += list(client.functions.chunks(profile_group, 2))

    activity_group = []
    for m in ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"]:
        default = "ON" if m == "QUICK_MODE" else "OFF"
        activity_group.append(create_button(event, m, None, "Turn", "Turn", chatid, page, default))
    rows.append([Button.inline("━━ ⚡ Activity ━━", data="Empty")])
    rows += list(client.functions.chunks(activity_group, 2))

    security_group = [create_button(event, "ANTI_SPAM", None, "Turn", "Turn", chatid, page, "ON")]
    rows.append([Button.inline("━━ 🛡 Security ━━", data="Empty")])
    rows += list(client.functions.chunks(security_group, 2))
    return rows

def build_page2(event, chatid, page):
    rows = [[Button.inline("━━ 🔁 Repeat & Reaction ━━", data="Empty")]]
    for Mode in ["REPEAT", "REACTION", "POKER"]:
        chbutton = create_button(event, Mode + "_CHATS", None, "Chat", "Chat", chatid, page, [])
        allbutton = create_button(event, Mode + "_ALL", None, "Turn", "Turn", chatid, page, "OFF")
        rows.append([chbutton, allbutton])
    rows.append([Button.inline("━━ 🧹 Message Handling ━━", data="Empty")])
    othbutton = []
    for Mode in ["ANTIFORWARD_MODE", "ANTIEDIT_MODE", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "DELENEMY_MSGS", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]:
        othbutton.append(create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF"))
    othbutton.insert(5, create_button(event, "READ_CHATS", None, "Chat", "Chat", chatid, page, []))
    rows += client.functions.chunker(othbutton, [2, 2, 2, 2])
    return rows

def build_page3(event, chatid, page):
    rows = [[Button.inline("━━ ➕ Extra Modules ━━", data="Empty")]]
    buttons = []
    for Mode in ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]:
        buttons.append(create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF"))
    rows += client.functions.chunker(buttons, [1, 2, 2, 2, 2, 1, 2])
    rows.append([Button.inline("━━ 🛡 AntiSpam Type ━━", data="Empty")])
    typebts = []
    for type in ["Mute", "Block"]:
        typebts.append(create_button(event, "ANTISPAMPV_TYPE", type, "Mode", "Mode", chatid, page, "Mute", type))
    rows.append(typebts)
    return rows

def build_page4(event, chatid, page):
    rows = [[Button.inline("━━ 🕒 Time Font ━━", data="Empty")]]
    buttons = []
    newtime = datetime.now().strftime("%H:%M")
    for randfont in ["random", "random2"]:
        buttons.append(create_button(event, "TIME_FONT", randfont, "Mode", "Mode", chatid, page, 1, f"🎲 {randfont.title()}"))
    for font in client.functions.FONTS:
        smode = client.functions.create_font(newtime, font)
        buttons.append(create_button(event, "TIME_FONT", font, "Mode", "Mode", chatid, page, 1, smode))
    rows += list(client.functions.chunks(buttons, 2))
    return rows

def build_page5(event, chatid, page):
    rows = [[Button.inline("━━ 📝 Edit Style ━━", data="Empty")]]
    buttons = []
    for edit in client.functions.EDITS:
        buttons.append(create_button(event, "EDIT_MODE", edit, "Mode", "ModeDel", chatid, page, "", edit.title()))
    rows += list(client.functions.chunks(buttons, 2))
    return rows

def build_page6(event, chatid, page):
    rows = [[Button.inline("━━ 🎭 Action Targets ━━", data="Empty")]]
    rows.append([create_button(event, "COPYACTION_CHATS", None, "Chat", "Chat", chatid, page, [], "📋 Copy Action"),
                 create_button(event, "COPYACTION_MODE", None, "Turn", "Turn", chatid, page, "OFF", "📋 Copy Action All")])
    rows.append([create_button(event, "ACTION_CHATS", None, "Chat", "Chat", chatid, page, [], "✏️ Action"),
                 create_button(event, "ACTION_MODE", None, "Turn", "Turn", chatid, page, "OFF", "✏️ Action All")])
    rows.append([Button.inline("━━ 🎙 Action Type ━━", data="Empty")])
    actbts = []
    for action in client.functions.ACTIONS:
        actbts.append(create_button(event, "ACTION_TYPE", action, "Mode", "Mode", chatid, page, "random", (action.replace("record-", "Rec ").title())))
    rows += list(client.functions.chunks(actbts, 3))
    return rows

def build_page7(event, chatid, page):
    rows = [[Button.inline("━━ 📥 Pv Filters ━━", data="Empty")]]
    buttons = []
    for Mode in client.functions.PVFILTERS:
        smode = Mode.split('_')[-1].title()
        buttons.append(create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF", smode))
    rows += list(client.functions.chunks(buttons, 2))
    return rows

def build_page8(event, chatid, page):
    rows = [[Button.inline("━━ 🎨 Theme ━━", data="Empty")]]
    buttons = []
    for theme in THEMES:
        deco = THEMES[theme]["deco"]
        buttons.append(create_button(event, "PANEL_THEME", theme, "Mode", "Mode", chatid, page, "classic", f"{deco} {theme.title()}"))
    rows += list(client.functions.chunks(buttons, 2))

    rows.append([Button.inline("━━ 😀 Icon Pack ━━", data="Empty")])
    buttons = []
    for pack in ICON_PACKS:
        info = ICON_PACKS[pack]
        buttons.append(create_button(event, "PANEL_ICON", pack, "Mode", "Mode", chatid, page, "default", f"{info['on']}{info['off']} {info['name']}"))
    rows += list(client.functions.chunks(buttons, 2))

    rows.append([Button.inline("━━ 🔲 Button Style ━━", data="Empty")])
    buttons = []
    for style in BUTTON_WRAPS:
        l, r = BUTTON_WRAPS[style]
        sample = f"{l}{style.title()}{r}" if (l or r) else style.title()
        buttons.append(create_button(event, "BUTTON_STYLE", style, "Mode", "Mode", chatid, page, "classic", sample))
    rows += list(client.functions.chunks(buttons, 2))

    rows.append([Button.inline("━━ 📐 Compact Mode ━━", data="Empty")])
    rows.append([create_button(event, "COMPACT_MODE", None, "Turn", "Turn", chatid, page, "OFF", "Compact Labels")])
    return rows

def build_page9(event, chatid, page):
    """Dashboard: category breakdown + one-tap bulk enable/disable per category."""
    rows = [[Button.inline("━━ 📊 Category Breakdown ━━", data="Empty")]]
    for label in CATEGORY_KEYS:
        rows.append([
            Button.inline(f"✅ Enable All {label}", data=f"Bulk:{label}:ON:{chatid}:{page}"),
            Button.inline(f"❌ Disable All {label}", data=f"Bulk:{label}:OFF:{chatid}:{page}"),
        ])
    return rows

def build_page10(event, chatid, page):
    """Backup & Reset: inspect the current config or wipe it back to defaults."""
    rows = [[Button.inline("━━ 💾 Backup & Reset ━━", data="Empty")]]
    rows.append([Button.inline("📤 View Current Config", data=f"ViewConfig:{chatid}:{page}")])
    rows.append([Button.inline("♻️ Reset All To Default", data=f"ResetAsk:{chatid}:{page}")])
    return rows

PAGE_BUILDERS = {
    1: build_page1, 2: build_page2, 3: build_page3, 4: build_page4,
    5: build_page5, 6: build_page6, 7: build_page7, 8: build_page8,
    9: build_page9, 10: build_page10,
}

def build_home(chatid):
    sections = [
        ("🔐 Account & Profile", 1), ("🔁 Automation", 2),
        ("✨ Extra Modules", 3), ("🕒 Time & Fonts", 4),
        ("✏️ Edit Style", 5), ("🎭 Actions", 6),
        ("🛡 Filters & Security", 7), ("🎨 Appearance", 8),
        ("📊 Dashboard", 9), ("💾 Backup & Reset", 10),
    ]
    return [
        [Button.inline(label, data=f"Page:{chatid}:{target}")
         for label, target in sections[index:index + 2]]
        for index in range(0, len(sections), 2)
    ]

def get_buttons(event, chatid, page):
    if page == 0:
        buttons = build_home(chatid)
    else:
        builder = PAGE_BUILDERS.get(page)
        buttons = builder(event, chatid, page) if builder else []
        buttons += get_pages_button(chatid, page)
        buttons.append([Button.inline("⌂ Main menu", data=f"Page:{chatid}:0")])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="ClosePanel")])
    return buttons

@client.Callback(data=r"Set:(.*):(.*):(.*):(.*):(.*)")
async def setpanel(event):
    key, value, type, schatid, spage = _grp(event, 1, 2, 3, 4, 5)
    chatid = int(schatid)
    page = int(spage)
    skey = get_modename(key)
    pagetext = get_text(event, page)
    if type == "Turn":
        event.client.user.DB.set_key(key, value)
        cshow = client.STRINGS["On"] if value == "ON" else client.STRINGS["Off"]
        settext = client.getstrings(STRINGS)["changeturn"].format(skey, cshow)
    elif type == "Mode":
        event.client.user.DB.set_key(key, value)
        settext = client.getstrings(STRINGS)["changemode"].format(skey, value)
    elif type == "ModeDel":
        gvalue = event.client.user.DB.get_key(key)
        value = value if value != gvalue else None
        event.client.user.DB.set_key(key, value)
        if not value:
            settext = client.getstrings(STRINGS)["disablemode"].format(skey)
        else:
            settext = client.getstrings(STRINGS)["changemode"].format(skey, value)
    elif type == "ModeAll":
        event.client.user.DB.set_key(key, value)
        cshow = client.STRINGS["On"] if value == "ON" else client.STRINGS["Off"]
        settext = client.getstrings(STRINGS)["changeall"].format(skey, cshow)
    elif type == "Chat":
        chats = event.client.user.DB.get_key(key) or []
        if value == "add":
            chats.append(chatid)
        elif value == "del":
            chats.remove(chatid)
        event.client.user.DB.set_key(key, chats)
        if key in ["SELFCHATS"]:
            cshow = client.STRINGS["On"] if value == "del" else client.STRINGS["Off"]
        else:
            cshow = client.STRINGS["On"] if value == "add" else client.STRINGS["Off"]
        settext = client.getstrings(STRINGS)["changechat"].format(skey, cshow)
    elif type == "ChatMode":
        chats = event.client.user.DB.get_key(key) or {}
        if chatid not in chats:
            chats.update({chatid: None})
        chats[chatid] = value
        event.client.user.DB.set_key(key, chats)
        settext = client.getstrings(STRINGS)["changechatmode"].format(skey, value)
    elif type == "ChatModeDel":
        chats = event.client.user.DB.get_key(key) or {}
        if chatid not in chats:
            chats.update({chatid: None})
        value = value if chats[chatid] != value else None
        chats[chatid] = value
        event.client.user.DB.set_key(key, chats)
        if not value:
            settext = client.getstrings(STRINGS)["disablechatmode"].format(skey)
        else:
            settext = client.getstrings(STRINGS)["changechatmode"].format(skey, value)
    text = settext + "\n\n" + pagetext
    buttons = get_buttons(event, chatid, page)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"Bulk:(.*):(.*):(.*):(.*)")
async def bulkaction(event):
    label, state, chatid, spage = _grp(event, 1, 2, 3, 4)
    page = int(spage)
    for key in CATEGORY_KEYS.get(label, []):
        event.client.user.DB.set_key(key, state)
    stringkey = "bulkon" if state == "ON" else "bulkoff"
    settext = client.getstrings(STRINGS)[stringkey].format(label)
    text = settext + "\n\n" + get_text(event, page)
    await event.edit(text=text, buttons=get_buttons(event, chatid, page))

@client.Callback(data=r"ViewConfig:(.*):(.*)")
async def viewconfig(event):
    chatid, spage = _grp(event, 1, 2)
    page = int(spage)
    DB = event.client.user.DB
    lines = ["**📤 Current Configuration**\n"]
    for key, default in BASE_BOOL_DEFAULTS.items():
        lines.append(f"`{key}` : `{DB.get_key(key) or default}`")
    for key, default in EXTRA_DEFAULTS.items():
        lines.append(f"`{key}` : `{DB.get_key(key) or default}`")
    text = "\n".join(lines)
    buttons = [[Button.inline("🔙 Back", data=f"Page:{chatid}:{page}")]]
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"ResetAsk:(.*):(.*)")
async def resetask(event):
    chatid, spage = _grp(event, 1, 2)
    page = int(spage)
    text = client.getstrings(STRINGS)["resetwarn"]
    buttons = [[
        Button.inline("✅ Yes, Reset", data=f"ResetConfirm:{chatid}:{page}"),
        Button.inline("❌ Cancel", data=f"Page:{chatid}:{page}"),
    ]]
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"ResetConfirm:(.*):(.*)")
async def resetconfirm(event):
    chatid, spage = _grp(event, 1, 2)
    page = int(spage)
    DB = event.client.user.DB
    for key, default in BASE_BOOL_DEFAULTS.items():
        DB.set_key(key, default)
    for key, default in EXTRA_DEFAULTS.items():
        DB.set_key(key, default)
    event._panel_ctx = None  # invalidate the per-render cache after a reset
    settext = client.getstrings(STRINGS)["resetdone"]
    text = settext + "\n\n" + get_text(event, page)
    await event.edit(text=text, buttons=get_buttons(event, chatid, page))

@client.Callback(data="ClosePanel")
async def closepanel(event):
    await event.edit(text=client.getstrings(STRINGS)["closepanel"])
