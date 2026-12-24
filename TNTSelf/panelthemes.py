"""Panel themes and fonts.

Every theme restyles the whole panel at once: button layout, tick marks, section
headings, emoji, header frame, progress bars, navigation and wording. The chosen
theme and font are stored per account in the database (PANEL_LOOK, PANEL_FONT) so
the panel always opens in the last used look.
"""
from __future__ import annotations

import importlib
import re

from TNTSelf import client

PAGE_NAMES = {10: "Themes"}
PAGE_DESC = {10: "Ready-made Looks And Fonts For The Whole Panel"}

BASE = {
    "name": "Ink", "title": "TNT Self · Control Center", "deco": "◆", "frame": "box", "divider": "─", "dlen": 22,
    "on": "✔", "off": "✖", "pos": "left", "sep": " │ ", "bullet": "", "case": "normal",
    "sec": "━━ {} ━━", "home": "❯ {n}", "layout": [2], "hcols": 2, "fcols": 3, "wrap": ("", ""),
    "prev": "◀ Previous", "next": "Next ▶", "homebtn": "⌂ Main Menu", "close": "✕ Close",
    "navdiv": "————", "pageind": "◆  {bar}  {page} ╱ {total}  ◆", "digits": "bold", "bar": ("▰", "▱"), "blen": 8,
    "kv": "{k}  ›  {v}", "words": ("Account", "Status", "Active", "Inactive"), "short": False,
    "hint": "__{}__", "icons": None, "pagedeco": "◆",
    "intro": "Welcome Back. Pick A Section Below And Every Change Is Saved The Moment You Tap It.",
    "tap": "Tap Any Button To Switch It On Or Off. Changes Apply Instantly.",
}


def _theme(**kw):
    data = dict(BASE)
    data.update(kw)
    return data


EMOJI_ICONS = {
    "aurora": ["⚙️", "🔁", "✨", "🕒", "📝", "🎭", "🛡", "📊", "💾", "🎨"],
    "neon": ["⚡", "🔄", "💠", "⏱", "✏️", "🎮", "🧿", "📡", "🗂", "🌈"],
    "blossom": ["🌸", "🌷", "🌼", "🌿", "🍃", "🦋", "🌺", "🌻", "🍀", "🎀"],
    "ocean": ["🌊", "🐚", "🐬", "⚓", "🧭", "🐠", "🏝", "🌅", "💎", "🎨"],
    "sunset": ["🔥", "🌇", "🍊", "⏰", "🖊", "🎬", "🚧", "📈", "📦", "🎨"],
    "candy": ["🍬", "🍭", "🍩", "🧁", "🍪", "🎂", "🍓", "🍒", "🍰", "🎨"],
}

THEMES = {
    "ink": _theme(name="Ink", layout=[2]),
    "neon": _theme(pageind="⚡ {bar} {page} ╱ {total} ⚡", digits="bold", name="Neon", layout=[2, 2, 1], wrap=("‹ ", " ›"), on="◉", off="○", sep="  ", frame="sandwich", divider="═", sec="⚡ {} ⚡",
                   home="{i} {n}", icons=EMOJI_ICONS["neon"], prev="◀ Back", next="Next ▶", navdiv="═══════",
                   bar=("█", "░"), title="NEON CONTROL"),
    "aurora": _theme(pageind="✦  {bar}  {page} ╱ {total}  ✦", digits="double", name="Aurora", layout=[1], pos="right", on="🟢", off="🔴", sep="  ", frame="line", divider="┄", sec="✦ {} ✦",
                     home="{i}  {n}", icons=EMOJI_ICONS["aurora"], navdiv="· · · · ·", prev="◀ Prev", next="Next ▶",
                     intro="Welcome To Your Control Center. Choose A Section And Make It Yours.",
                     tap="Tap A Button To Flip It. Green Is On, Red Is Off."),
    "royal": _theme(pageind="♛  {page} ❖ {total}  {bar}  ♛", digits="double", name="Royal", layout=[1, 2], pos="both", on="◆", off="◇", sep="  ", frame="box", divider="═", dlen=18, case="title",
                    sec="❖ {} ❖", home="♔ {n}", deco="♛", title="ROYAL COMMAND", navdiv="═ ◆ ═", prev="❮ Previous",
                    next="Next ❯", bar=("◆", "◇"), kv="{k} ❖ {v}", pagedeco="♛",
                    intro="Your Realm, Your Rules. Select A Chamber To Manage.",
                    tap="Touch A Button To Grant Or Revoke It."),
    "mono": _theme(pageind="{bar}  {page} / {total}", digits="mono", name="Mono", layout=[3], pos="right", on="■", off="□", sep="  ", frame="plain", deco="", sec="{}", home="{n}",
                   prev="‹ Prev", next="Next ›", navdiv="──────", bar=("■", "□"), title="Panel", hint="{}",
                   intro="Choose A Section.", tap="Tap To Toggle."),
    "retro": _theme(name="Retro", layout=[2], wrap=("<", ">"), on="[x]", off="[ ]", sep=" ", frame="sandwich", divider="~", dlen=20, case="upper",
                    sec="[ {} ]", home="> {n}", prev="<< PREV", next="NEXT >>", homebtn="[ MENU ]", close="[ EXIT ]",
                    navdiv="· · · ·", pageind="[ {bar} {page}/{total} ]", digits="mono", bar=("█", "░"), kv="{k}: {v}", deco="*",
                    title="TNT SELF TERMINAL", hint="{}",
                    words=("USER", "STATUS", "ENABLED", "DISABLED"),
                    intro="SELECT A SECTION. CHANGES ARE SAVED INSTANTLY.", tap="PRESS A KEY TO TOGGLE."),
    "blossom": _theme(pageind="✿ {bar} {page} ╱ {total} ✿", digits="circled", name="Blossom", layout=[2, 1], wrap=("「", "」"), on="🌸", off="🥀", sep="  ", frame="line", divider="┄", sec="✿ {} ✿",
                      home="{i}  {n}", icons=EMOJI_ICONS["blossom"], bar=("✿", "·"), prev="‹ Back", next="Next ›",
                      navdiv="✿ ✿ ✿", deco="✿", pagedeco="✿",
                      intro="A Gentle Place For All Your Settings. Choose Where To Wander.",
                      tap="Tap A Flower To Bloom Or Wilt A Setting."),
    "ocean": _theme(pageind="≋ {bar} {page} ╱ {total} ≋", digits="bold", name="Ocean", layout=[1, 2], pos="right", on="🔹", off="🔸", sep="  ", frame="sandwich", divider="≈", sec="≋ {} ≋",
                    home="{i} {n}", icons=EMOJI_ICONS["ocean"], bar=("▰", "▱"), prev="◁ Ebb", next="Flow ▷",
                    navdiv="≈≈≈≈≈≈", deco="≋", title="OCEAN DECK", pagedeco="≋",
                    intro="Dive In. Pick A Current To Steer Your Account.",
                    tap="Tap To Switch A Setting. Blue Is On, Orange Is Off."),
    "midnight": _theme(pageind="☾ {bar}  {page} ╱ {total} ☽", digits="double", name="Midnight", layout=[2], wrap=("‹ ", " ›"), on="☾", off="☆", sep="  ", frame="sandwich", divider="·", sec="☾ {} ☽",
                       home="☽ {n}", bar=("▓", "░"), prev="‹ Earlier", next="Later ›", navdiv="· · ☾ · ·",
                       deco="☾", title="Midnight Panel", kv="{k} ☾ {v}", pagedeco="☾",
                       intro="The Night Is Quiet. Choose A Section To Tune.", tap="Tap To Light Or Dim A Setting."),
    "sunset": _theme(pageind="☀ {bar} {page} ╱ {total} ☀", digits="bold", name="Sunset", layout=[2, 1], pos="both", on="🔥", off="🧊", sep="  ", frame="box", divider="━", sec="▸ {} ◂",
                     home="{i} {n}", icons=EMOJI_ICONS["sunset"], bar=("▰", "▱"), navdiv="▬▬▬▬", deco="☀",
                     prev="◀ Previous", next="Next ▶", pagedeco="☀",
                     intro="Golden Hour For Your Settings. Pick A Section.", tap="Tap To Heat Up Or Chill A Setting."),
    "pixel": _theme(name="Pixel", layout=[2, 2, 1], wrap=("[", "]"), on="▮", off="▯", sep=" ", frame="sandwich", divider="▀", dlen=18, case="upper",
                    sec="▓▒░ {} ░▒▓", home="► {n}", bar=("█", "░"), prev="◄ PREV", next="NEXT ►", navdiv="▄▄▄▄▄▄",
                    homebtn="HOME", close="QUIT", pageind="▣ LV {page}/{total} {bar} ▣", digits="mono", title="PIXEL PANEL", deco="▣", kv="{k} > {v}",
                    hint="{}", words=("PLAYER", "LEVEL", "ON", "OFF"),
                    intro="PRESS START. PICK A SECTION.", tap="TAP TO TOGGLE."),
    "elegant": _theme(pageind="❦  {page} · {total}  {bar}  ❦", digits="double", name="Elegant", layout=[1], pos="right", wrap=("❝ ", " ❞"), on="✦", off="✧", sep="  ", frame="line", divider="┈", case="title",
                      sec="─ {} ─", home="❧ {n}", deco="❦", prev="‹ Previous", next="Next ›", navdiv="· ❦ ·",
                      title="Control Center", kv="{k} ❧ {v}", pagedeco="❦",
                      intro="Refined Control Over Every Detail. Select A Section.",
                      tap="Touch A Setting To Refine It."),
    "candy": _theme(pageind="🍭 {bar} {page}/{total} 🍭", digits="circled", name="Candy", layout=[2, 1], wrap=("(", ")"), on="🍓", off="🍬", sep="  ", frame="line", divider="┄", sec="🍭 {} 🍭",
                    home="{i} {n}", icons=EMOJI_ICONS["candy"], bar=("●", "○"), navdiv="🍬 🍬 🍬", deco="🍭",
                    prev="‹ Back", next="Next ›", title="Sweet Panel", pagedeco="🍭",
                    intro="Sweet Settings, One Tap Away. Choose A Treat.",
                    tap="Tap A Candy To Turn A Setting On."),
    "matrix": _theme(name="Matrix", layout=[3, 2], wrap=("<", ">"), on="1", off="0", sep=" │ ", frame="plain", case="lower", sec="// {}",
                     home="$ {n}", prev="< Prev", next="Next >", homebtn="~ Home", close="x Exit",
                     navdiv="01 01 01", pageind="< {bar} {page}/{total} >", digits="mono", bar=("▮", "▯"), kv="{k} :: {v}", deco=">",
                     title="tnt_self.sh", hint="{}", words=("user", "status", "active", "inactive"),
                     intro="// Choose A Module. Changes Save On Tap.", tap="// Tap To Flip A Bit."),
    "cyber": _theme(pageind="◈ ⟦ {page} ╱ {total} ⟧ {bar} ◈", digits="mono", name="Cyber", layout=[2], wrap=("⟪ ", " ⟫"), on="⟦✔⟧", off="⟦✖⟧", sep=" ", frame="box", divider="─", sec="⟦ {} ⟧",
                    home="⟫ {n}", prev="⟪ Prev", next="Next ⟫", navdiv="▰▱▰▱▰▱", bar=("▰", "▱"), deco="◈",
                    title="CYBER DECK", case="upper", kv="{k} ⟫ {v}", pagedeco="◈",
                    intro="LINK ESTABLISHED. SELECT A MODULE.", tap="TAP TO TOGGLE A MODULE."),
    "zen": _theme(pageind="{bar}   {page} · {total}", digits="circled", name="Zen", layout=[1], pos="right", on="◉", off="◌", sep="  ", frame="plain", divider="", case="title", sec="· {} ·",
                  home="· {n}", hprev="‹", next="›", navdiv="· · ·", bar=("●", "○"), deco="○",
                  title="Calm Panel", kv="{k} · {v}", pagedeco="○", homebtn="Main Menu",
                  intro="Breathe. Choose One Thing To Adjust.", tap="Tap Once To Switch."),
    "compact": _theme(pageind="{bar} {page}/{total}", digits="bold", name="Compact", layout=[3], on="✔", off="✖", sep=" ", frame="plain", hfshort=True,
                      sec="{}", home="{n}", blen=6, prev="◀", next="▶", homebtn="⌂", close="✕", navdiv="———",
                      hint="{}", title="TNT Self", intro="Pick A Section.", tap="Tap To Toggle."),
}
THEME_ORDER = list(THEMES)
DIGITS = {
    "bold": "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵",
    "double": "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡",
    "mono": "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿",
    "circled": "⓪①②③④⑤⑥⑦⑧⑨",
}
DEFAULT_THEME = "ink"


def _rng(upper, lower, exc=None):
    table = {}
    for i in range(26):
        table[ord("A") + i] = chr(upper + i)
        table[ord("a") + i] = chr(lower + i)
    for letter, char in (exc or {}).items():
        table[ord(letter)] = char
    return table


_SMALLCAPS = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"))
FONTS = [
    ("Default", None),
    ("Bold", _rng(0x1D400, 0x1D41A)),
    ("Sans Bold", _rng(0x1D5D4, 0x1D5EE)),
    ("Bold Italic", _rng(0x1D468, 0x1D482)),
    ("Script", _rng(0x1D4D0, 0x1D4EA)),
    ("Fraktur", _rng(0x1D56C, 0x1D586)),
    ("Double Struck", _rng(0x1D538, 0x1D552, {"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"})),
    ("Monospace", _rng(0x1D670, 0x1D68A)),
    ("Small Caps", {ord(k): v for k, v in _SMALLCAPS.items()}),
    ("Circled", _rng(0x24B6, 0x24D0)),
    ("Wide", _rng(0xFF21, 0xFF41)),
    ("Sans", _rng(0x1D5A0, 0x1D5BA)),
    ("Sans Italic", _rng(0x1D608, 0x1D622)),
    ("Sans Bold Italic", _rng(0x1D63C, 0x1D656)),
    ("Italic", _rng(0x1D434, 0x1D44E, {"h": "ℎ"})),
    ("Script Light", _rng(0x1D49C, 0x1D4B6, {"B": "ℬ", "E": "ℰ", "F": "ℱ", "H": "ℋ", "I": "ℐ", "L": "ℒ", "M": "ℳ",
                                              "R": "ℛ", "e": "ℯ", "g": "ℊ", "o": "ℴ"})),
    ("Fraktur Light", _rng(0x1D504, 0x1D51E, {"C": "ℭ", "H": "ℌ", "I": "ℑ", "R": "ℜ", "Z": "ℨ"})),
    ("Negative Circled", _rng(0x1F150, 0x1F150)),
    ("Squared", _rng(0x1F130, 0x1F130)),
    ("Negative Squared", _rng(0x1F170, 0x1F170)),
    ("Parenthesized", _rng(0x249C - 32 + 32, 0x249C)),
    ("Superscript", {**{ord("a") + i: c for i, c in enumerate("ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖqʳˢᵗᵘᵛʷˣʸᶻ")},
                     **{ord("A") + i: c for i, c in enumerate("ᴬᴮᶜᴰᴱᶠᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾQᴿˢᵀᵁⱽᵂˣʸᶻ")}}),
]
_PROTECTED = re.compile(r"(```[\s\S]*?```)|(`[^`\n]*`)|(\[[^\]\n]*\]\([^)\n]*\))")


def _mp():
    return importlib.import_module("TNTSelf.plugins.MainPanel")


def _db(event):
    return _mp()._db(event)


def theme_id(event):
    try:
        value = _db(event).get_key("PANEL_LOOK")
    except Exception:
        value = None
    return value if value in THEMES else DEFAULT_THEME


def theme(event):
    return THEMES[theme_id(event)]


def font_index(event):
    try:
        value = int(_db(event).get_key("PANEL_FONT") or 0)
    except Exception:
        value = 0
    return value if 0 <= value < len(FONTS) else 0


def fx(event, text):
    """Apply the chosen font to letters, leaving links, URLs and code untouched."""
    text = str(text)
    table = FONTS[font_index(event)][1]
    if not table:
        return text
    out, pos = [], 0
    for match in _PROTECTED.finditer(text):
        out.append(text[pos:match.start()].translate(table))
        chunk = match.group(0)
        if match.group(3):
            split = chunk.index("](")
            chunk = "[" + chunk[1:split].translate(table) + chunk[split:]
        out.append(chunk)
        pos = match.end()
    out.append(text[pos:].translate(table))
    return "".join(out)


def _case(text, mode):
    return {"upper": text.upper(), "lower": text.lower(), "title": text.title()}.get(mode, text)


def layout(event):
    return list(theme(event)["layout"])


def chunk(items, pattern):
    rows, i, n = [], 0, 0
    while i < len(items):
        size = max(1, pattern[n % len(pattern)])
        rows.append(items[i:i + size])
        i += size
        n += 1
    return rows


def font_columns(event):
    return theme(event)["fcols"]


def icon(th, page):
    icons = th["icons"]
    return icons[page - 1] if icons and 1 <= page <= len(icons) else ""


def fmt_label(event, label, active):
    th = theme(event)
    wl, wr = th["wrap"]
    label = f"{wl}{_case(str(label), th['case'])}{wr}"
    if th["bullet"]:
        label = f"{th['bullet']} {label}"
    mark = th["on"] if active else th["off"]
    return f"{label}{th['sep']}{mark}"


def fmt_section(event, label):
    th = theme(event)
    return th["sec"].format(_case(label, th["case"]))


def _bar(th, enabled, total):
    on, off = th["bar"]
    length = th["blen"]
    filled = max(0, min(length, round(enabled / total * length))) if total else 0
    return on * filled + off * (length - filled)


def _kv(th, key, value):
    return th["kv"].format(k=key, v=value)


def _head(th):
    deco = f"{th['deco']} " if th["deco"] else ""
    title = th["title"]
    div = (th["divider"] or "─") * th["dlen"]
    frame = th["frame"]
    if frame == "box":
        return f"╭{div}╮\n  {deco}**{title}**\n╰{div}╯\n"
    if frame == "sandwich":
        return f"{div}\n{deco}**{title}**\n{div}\n"
    if frame == "line":
        return f"{deco}**{title}**\n{div}\n"
    return f"{deco}**{title}**\n"


def header(event, page):
    mp = _mp()
    th = theme(event)
    enabled, disabled = mp._counts(event)
    total = enabled + disabled
    percent = round(enabled / total * 100) if total else 0
    acct, status, active, inactive = th["words"]
    bar = _bar(th, enabled, total)
    if th["short"]:
        stats = f"{bar} **{percent}%** · {enabled}/{total}"
    else:
        stats = (f"{_kv(th, status, f'{bar}  **{percent}%**')}\n"
                 f"{_kv(th, active, f'**{enabled}**')}   ·   {_kv(th, inactive, f'**{disabled}**')}")
    head = _head(th)
    if page == 0:
        return f"{head}{_kv(th, acct, mp._mention(event))}\n{stats}\n\n{th['hint'].format(th['intro'])}"
    name = PAGE_NAMES.get(page) or mp._tx(f"page_{page}_name")
    desc = PAGE_DESC.get(page) or mp._tx(f"page_{page}_desc")
    lead = icon(th, page) or th["pagedeco"]
    return f"{head}{lead} **{_case(name, th['case'])}**\n{th['hint'].format(desc)}\n\n{stats}\n\n{th['hint'].format(th['tap'])}"


def _overview(event, th):
    mp = _mp()
    rows = [f"{mp._tx('category_' + key)}  {_bar(th, enabled, total)}  {enabled}/{total}"
            for key, enabled, total in mp._category_stats(event)]
    return "\n\n**" + mp._tx("categories_overview") + "**\n" + "\n".join(rows) if rows else ""


def render_text(event, page):
    mp = _mp()
    th = theme(event)
    text = header(event, page)
    if page == 0:
        text += _overview(event, th)
    elif page == 8:
        text += "\n\n" + mp._system_status(event) + _overview(event, th)
    elif page == 9:
        snap = (_db(event).get_key("PANEL_SNAPSHOT") or {}).get("_time")
        text += "\n\n" + (mp._tx("snap_info", time=snap) if snap else mp._tx("snap_empty"))
    elif page == 10:
        text += "\n\n" + _kv(th, "Theme", f"**{th['name']}**") + "\n" + _kv(th, "Font", f"**{FONTS[font_index(event)][0]}**")
        text += "\n\n" + fmt_label(event, "Sample On", True) + "\n" + fmt_label(event, "Sample Off", False)
    return fx(event, text)


def divider(event):
    return [_mp()._button(event, theme(event)["navdiv"], "Empty")]


HOME_GROUPS = (("Control", (1, 2, 3)), ("Appearance", (4, 5, 6, 7)), ("System", (8, 9)))


def _rule(event):
    return divider(event)


def home_buttons(event, chatid):
    mp = _mp()
    th = theme(event)
    event._panel_chatid, event._panel_page = int(chatid), 0
    toggles = [mp._mode_button(event, key, default="ON" if key in ("SELFALL", "ANTI_SPAM", "QUICK_MODE") else "OFF")
               for key in ("SELFALL", "ANTI_SPAM", "QUICK_MODE", "ONLINE_MODE")]
    rows = chunk(toggles, th["layout"])

    def page_button(page):
        name = PAGE_NAMES.get(page) or mp._tx(f"page_{page}_name")
        label = th["home"].format(i=icon(th, page), n=_case(name, th["case"])).strip()
        return mp._button(event, label, f"Page:{chatid}:{page}")

    buttons = [page_button(page) for page in mp.PAGE_ORDER if page != 10]
    rows += [buttons[i:i + th["hcols"]] for i in range(0, len(buttons), th["hcols"])]
    rows.append(_rule(event))
    deco = th["pagedeco"]
    rows.append([mp._button(event, f"{deco} {_case('Themes & Fonts', th['case'])} {deco}", f"Page:{chatid}:10")])
    return rows


def page_label(th, number, total):
    """The page counter of the bottom bar, in the look of the theme."""
    digits = str.maketrans("0123456789", DIGITS[th["digits"]])
    return th["pageind"].format(page=f"{number:02d}".translate(digits), total=f"{total:02d}".translate(digits),
                                bar=_bar(th, number, total))


def nav(event, chatid, page):
    mp = _mp()
    th = theme(event)
    order = mp.PAGE_ORDER
    total = len(order)
    index = order.index(page) if page in order else 0
    prev_page, next_page = order[index - 1], order[(index + 1) % total]
    return [divider(event),
            [mp._button(event, th["prev"], f"Page:{chatid}:{prev_page}"),
             mp._button(event, th["next"], f"Page:{chatid}:{next_page}")],
            [mp._button(event, page_label(th, index + 1, total), "Empty")],
            [mp._button(event, th["homebtn"], f"Page:{chatid}:0")]]


def close_label(event):
    return theme(event)["close"]


def themes_rows(event, chatid):
    mp = _mp()
    current = theme_id(event)
    buttons = []
    for tid in THEME_ORDER:
        t = THEMES[tid]
        wl, wr = t["wrap"]
        label = f"{wl}{t['name']}{wr}"
        mark = t["on"] if tid == current else t["off"]
        label = f"{label}{t['sep']}{mark}"
        if tid == current:
            label = f"➤ {label}"
        buttons.append(mp._button(event, label, f"Theme:{tid}:{chatid}"))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append(divider(event))
    th = theme(event)
    deco = th["pagedeco"]
    rows.append([mp._button(event, f"{deco} Font  ›  {FONTS[font_index(event)][0]} {deco}", "Empty")])
    rows.append([mp._button(event, "◀ Previous Font", f"Font:prev:{chatid}"),
                 mp._button(event, "Next Font ▶", f"Font:next:{chatid}")])
    return rows


@client.Callback(data=r"^TP:(\d+):Theme:([a-z]+):(-?\d+)$")
async def theme_set(event):
    mp = _mp()
    tid, chatid = event.data_match.group(2).decode("utf-8"), int(event.data_match.group(3))
    if tid not in THEMES:
        return await event.answer(mp._tx("invalid"), alert=True)
    _db(event).set_key("PANEL_LOOK", tid)
    await event.edit(text=mp._render(event, 10), buttons=mp._buttons(event, chatid, 10))


@client.Callback(data=r"^TP:(\d+):Font:(prev|next):(-?\d+)$")
async def font_change(event):
    mp = _mp()
    step = 1 if event.data_match.group(2).decode("utf-8") == "next" else -1
    chatid = int(event.data_match.group(3))
    _db(event).set_key("PANEL_FONT", (font_index(event) + step) % len(FONTS))
    await event.edit(text=mp._render(event, 10), buttons=mp._buttons(event, chatid, 10))


def notice(event, headline, detail="", active=True):
    """A clear status line shown above the panel after a change, styled by the theme."""
    th = theme(event)
    mark = th["on"] if active else th["off"]
    text = f"{mark}{th['sep']}{headline}"
    if detail:
        text += "\n" + th["hint"].format(detail)
    return text + "\n" + (th["divider"] or "─") * 18
