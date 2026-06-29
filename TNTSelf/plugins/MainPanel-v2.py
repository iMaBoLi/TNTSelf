from TNTSelf import client
from telethon import Button
from jdatetime import datetime

__NAME__ = "Panel"
__INFO__ = {
    "Help": "To Get The New Modern Panel To Setting Self! Now With Personalization Themes!",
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
    "modepage": "**❃ Select Which Mode You Want To Turn On / Off:**",
    "fontpage": "**❃ Select Which Time Font You Want To Use:**",
    "editpage": "**❃ Select Which Edit Mode You Want To Turn On / Off:**",
    "actionpage": "**❃ Select Which Action Mode You Want To Turn On / Off:**",
    "filterpvpage": "**❃ Select Which Media Filter For Your Pv You Want To Turn On / Off:**",
    "custompage": "**❃ Personalize The Look Of Your Panel:**",
    "allpage": "☻︎ You Are Already In This Page!",
    "closepanel":  "**✦ The Panel Has Been Closed Successfully!**",
}

# Decorative themes used to personalize the panel header (Page 8 lets the user pick one)
THEMES = {
    "classic": {"deco": "ᯓ", "bullet": "❃", "line": "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭"},
    "elegant": {"deco": "✧", "bullet": "✦", "line": "•─────────────•"},
    "modern":  {"deco": "▸", "bullet": "➤", "line": "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰"},
    "minimal": {"deco": "·", "bullet": "•", "line": "─────────────────"},
}

def get_modename(mode):
    MODES = {
        "SELFCHATS": "Self",
        "SELFALL": "Self All",
        "ONLINE_MODE": "Online",
        "QUICK_MODE": "Quicks",
        "NAME_MODE": "Name",
        "BIO_MODE": "Bio",
        "SIMILAR_MODE": "Similar",
        "AUTO_MODE": "Auto",
        "SIGN_MODE": "Sign",
        "EMOJI_MODE": "Emoji",
        "TIMER_MODE": "Timer Save",
        "MEDIAPV_MODE": "Media Save",
        "MUTEPV_MODE": "MutePv",
        "LOVKPV_MODE": "LockPv",
        "ANTI_SPAM": "Anti Spam",
        "REPEAT_MODE": "Repeat",
        "REPEAT_CHATS": "Repeat",
        "REACTION_MODE": "Reaction",
        "REACTION_CHATS": "Reaction",
        "POKER_MODE": "Poker",
        "POKER_CHATS": "Poker",
        "ANTIFORWARD_MODE": "Anti Forward",
        "ANTIEDIT_MODE": "Anti Edit",
        "AUTOEDIT_MODE": "Auto Edit",
        "SMEDIT_MODE": "Smart Edit",
        "DELENEMY_MSGS": "Delete EnemyPm",
        "AUTODELETE_MODE": "Auto Delete",
        "READ_CHATS": "MarkRead",
        "READALL_MODE": "MarkRead All",
        "READMENTION_MODE": "MarkRead Mention",
        "READPV_MODE": "MarkRead Pv",
        "READGP_MODE": "MarkRead Group",
        "READCH_MODE": "MarkRead Channel",
        "AUTOTR_MODE": "Translate",
        "COMMENT_MODE": "Comment",
        "LOVE_MODE": "Love",
        "ALARM_MODE": "Alarm",
        "WELCOME_MODE": "WelCome",
        "GOODBY_MODE": "GoodBy",
        "AUTOJOIN_MODE": "Auto Join",
        "AUTOLEAVE_MODE": "Auto Leave",
        "CHSIGN_MODE": "Sign Channel",
        "RMUSIC_MODE": "Random Music",
        "ANTISPAMPV_MODE": "AntiSpam Pv",
        "ANTISPAMPVWARN_MODE": "AntiSpam Warn",
        "ANTISPAMPV_TYPE": "AntiSpam Type",
        "TIME_FONT": "Time Font",
        "EDIT_MODE": "Edit",
        "COPYACTION_MODE": "Copy Action",
        "COPYACTION_CHATS": "Copy Action",
        "ACTION_MODE": "Send Action",
        "ACTION_CHATS": "Send Action",
        "ACTION_TYPE": "Action Type",
        "FILTERPV_MEDIA": "Filter Media",
        "FILTERPV_TEXT": "Filter Text",
        "FILTERPV_PHOTO": "Filter Photo",
        "FILTERPV_VIDEO": "Filter Video",
        "FILTERPV_GIF": "Filter Gif",
        "FILTERPV_VOICE": "Filter Voice",
        "FILTERPV_MUSIC": "Filter Music",
        "FILTERPV_STICKER": "Filter Sticker",
        "FILTERPV_FILE": "Filter File",
        "FILTERPV_LINK": "Filter Link",
        "PANEL_THEME": "Panel Theme",
    }
    if mode in MODES:
        return MODES[mode]
    else:
        return mode.split("_")[0].title()

def get_modeicon(mode):
    # Lightweight categorization to give buttons a more modern, organized look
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
    chatid = event.data_match.group(1).decode('utf-8')
    page = int(event.data_match.group(2).decode('utf-8'))
    try:
        await event.edit(text=get_text(event, page), buttons=get_buttons(event, chatid, page))
    except:
        await event.answer(client.getstrings(STRINGS)["allpage"], alert=True)

def get_text(event, page):
    TEXTS = {
        1: client.getstrings(STRINGS)["modepage"],
        2: client.getstrings(STRINGS)["modepage"],
        3: client.getstrings(STRINGS)["modepage"],
        4: client.getstrings(STRINGS)["fontpage"],
        5: client.getstrings(STRINGS)["editpage"],
        6: client.getstrings(STRINGS)["actionpage"],
        7: client.getstrings(STRINGS)["filterpvpage"],
        8: client.getstrings(STRINGS)["custompage"],
    }
    theme = event.client.user.DB.get_key("PANEL_THEME") or "classic"
    THEME = THEMES.get(theme, THEMES["classic"])
    mention = client.functions.mention(event.client.user.me)
    text = f"{THEME['line']}\n"
    text += f"**{THEME['deco']} Dear** ( {mention} )\n"
    text += f"{THEME['line']}\n\n"
    text += "  " + TEXTS[page] + "\n"
    text += f"    **{THEME['bullet']} Page:** ( `{page}` / `8` )"
    return text

def get_pages_button(chatid, opage):
    pagebuttons = []
    PAGES_COUNT = 8
    for page in range(1, PAGES_COUNT + 1):
        font = 3 if page != opage else 4
        apage = page if page != opage else 0
        name = client.functions.create_font(page, font)
        pagebuttons.append(Button.inline(f"( {name} )", data=f"Page:{chatid}:{apage}"))
    return list(client.functions.chunks(pagebuttons, 4))

def create_button(event, key, value, type, settype, chatid, page, default=None, show=None):
    showname = show if show else f"{get_modeicon(key)} {get_modename(key)}"
    if type == "Turn":
        getMode = event.client.user.DB.get_key(key) or default
        value = "ON" if getMode == "OFF" else "OFF"
        svalue = client.STRINGS["inline"]["On"] if getMode == "ON" else client.STRINGS["inline"]["Off"]
        return Button.inline(f"{showname} {svalue}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "Mode":
        getMode = event.client.user.DB.get_key(key) or default
        svalue = client.STRINGS["inline"]["On"] if str(getMode) == str(value) else client.STRINGS["inline"]["Off"]
        return Button.inline(f"{showname} {svalue}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "Chat":
        chats = event.client.user.DB.get_key(key) or default
        value = "del" if int(chatid) in chats else "add"
        if key in ["SELFCHATS"]:
            smode = client.STRINGS["inline"]["On"] if value == "add" else client.STRINGS["inline"]["Off"]
        else:
            smode = client.STRINGS["inline"]["On"] if value == "del" else client.STRINGS["inline"]["Off"]
        return Button.inline(f"{showname} {smode}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")
    elif type == "ChatMode":
        chats = event.client.user.DB.get_key(key) or default
        smode = client.STRINGS["inline"]["On"] if (int(chatid) in chats and chats[int(chatid)] == value) else client.STRINGS["inline"]["Off"]
        return Button.inline(f"{showname} {smode}", data=f"Set:{key}:{value}:{settype}:{chatid}:{page}")

def get_buttons(event, chatid, page):
    buttons = []
    if page == 1:
        buttons.append(create_button(event, "SELFCHATS", None, "Chat", "Chat", chatid, page, [], "🔒 Self"))
        buttons.append(create_button(event, "SELFALL", None, "Turn", "Turn", chatid, page, "ON"))
        for Mode in ["ONLINE_MODE", "QUICK_MODE", "NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "AUTO_MODE", "SIGN_MODE", "EMOJI_MODE", "MEDIAPV_MODE", "TIMER_MODE", "MUTEPV_MODE", "LOVKPV_MODE", "ANTI_SPAM"]:
            default = "OFF" if Mode not in ["QUICK_MODE", "ANTI_SPAM"] else "ON"
            button = create_button(event, Mode, None, "Turn", "Turn", chatid, page, default)
            buttons.append(button)
        buttons = list(client.functions.chunks(buttons, 2))
    elif page == 2:
        for Mode in ["REPEAT", "REACTION", "POKER"]:
            chbutton = create_button(event, Mode + "_CHATS", None, "Chat", "Chat", chatid, page, [], f"{get_modeicon(Mode)} {Mode.title()}")
            allbutton = create_button(event, Mode + "_ALL", None, "Turn", "Turn", chatid, page, "OFF", f"{get_modeicon(Mode)} {Mode.title()} All")
            buttons.append([chbutton, allbutton])
        othbutton = []
        for Mode in ["ANTIFORWARD_MODE", "ANTIEDIT_MODE", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "DELENEMY_MSGS", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]:
            othbutton.append(create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF"))
        othbutton.insert(5, create_button(event, "READ_CHATS", None, "Chat", "Chat", chatid, page, [], "📖 MarkRead"))
        buttons = buttons + client.functions.chunker(othbutton, [2,2,2,2])
    elif page == 3:
        for Mode in ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]:
            button = create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF")
            buttons.append(button)
        buttons = client.functions.chunker(buttons, [1,2,2,2,2,1,2])
        typebts = [Button.inline("🛡 AntiSpam Mode:", data="Empty")]
        for type in ["Mute", "Block"]:
            typebts.append(create_button(event, "ANTISPAMPV_TYPE", type, "Mode", "Mode", chatid, page, "Mute", type))
        buttons.append(typebts)
    elif page == 4:
        newtime = datetime.now().strftime("%H:%M")
        for randfont in ["random", "random2"]:
            buttons.append(create_button(event, "TIME_FONT", randfont, "Mode", "Mode", chatid, page, 1, f"🎲 {randfont.title()}"))
        for font in client.functions.FONTS:
            smode = client.functions.create_font(newtime, font)
            buttons.append(create_button(event, "TIME_FONT", font, "Mode", "Mode", chatid, page, 1, smode))
        buttons = list(client.functions.chunks(buttons, 2))
    elif page == 5:
        buttons = []
        for edit in client.functions.EDITS:
            buttons.append(create_button(event, "EDIT_MODE", edit, "Mode", "ModeDel", chatid, page, "", f"✏️ {edit.title()}"))
        buttons = list(client.functions.chunks(buttons, 2))
    elif page == 6:
        buttons.append([create_button(event, "COPYACTION_CHATS", None, "Chat", "Chat", chatid, page, [], "📋 Copy Action"), create_button(event, "COPYACTION_MODE", None, "Turn", "Turn", chatid, page, "OFF", "📋 Copy Action All")])
        buttons.append([create_button(event, "ACTION_CHATS", None, "Chat", "Chat", chatid, page, [], "✏️ Action"), create_button(event, "ACTION_MODE", None, "Turn", "Turn", chatid, page, "OFF", "✏️ Action All")])
        actbts = []
        for action in client.functions.ACTIONS:
            actbts.append(create_button(event, "ACTION_TYPE", action, "Mode", "Mode", chatid, page, "random", (action.replace("record-", "Rec ").title())))
        buttons = buttons + list(client.functions.chunks(actbts, 3))
    elif page == 7:
        for Mode in client.functions.PVFILTERS:
            smode = f"🚫 {Mode.split('_')[-1].title()}"
            button = create_button(event, Mode, None, "Turn", "Turn", chatid, page, "OFF", smode)
            buttons.append(button)
        buttons = list(client.functions.chunks(buttons, 2))
    elif page == 8:
        for theme in THEMES:
            deco = THEMES[theme]["deco"]
            button = create_button(event, "PANEL_THEME", theme, "Mode", "Mode", chatid, page, "classic", f"{deco} {theme.title()}")
            buttons.append(button)
        buttons = list(client.functions.chunks(buttons, 2))
    buttons += get_pages_button(chatid, page)
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="ClosePanel")])
    return buttons

@client.Callback(data=r"Set:(.*):(.*):(.*):(.*):(.*)")
async def setpanel(event):
    key = event.data_match.group(1).decode('utf-8')
    value = event.data_match.group(2).decode('utf-8')
    type = event.data_match.group(3).decode('utf-8')
    chatid = int(event.data_match.group(4).decode('utf-8'))
    page = int(event.data_match.group(5).decode('utf-8'))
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

@client.Callback(data="ClosePanel")
async def closepanel(event):
    await event.edit(text=client.getstrings(STRINGS)["closepanel"])
