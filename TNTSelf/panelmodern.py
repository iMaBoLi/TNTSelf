"""Modern panel style: configurable look and a separate style-settings area.

The classic panel lives in TNTSelf/plugins/MainPanel.py and is untouched by these
settings. MainPanel asks this module for labels, headers and navigation only while
the account's PANEL_UI key is "modern". Style choices are kept in PANEL_STYLE.
"""
from __future__ import annotations

import importlib

from TNTSelf import client

MARKS = {
    "dot": ("●", "○"), "check": ("✓", "✗"), "brackets": ("[x]", "[ ]"), "text": ("ON", "OFF"),
    "blocks": ("▰", "▱"), "arrows": ("▶", "▷"), "square": ("■", "□"), "diamond": ("◆", "◇"),
    "star": ("★", "☆"), "plusminus": ("+", "−"), "ring": ("◉", "○"), "tick": ("✔", "✖"),
    "switch": ("▣", "▢"),
}
BAR_STYLES = {"blocks": ("▰", "▱"), "dots": ("●", "○"), "squares": ("■", "□"), "lines": ("━", "─"), "shades": ("█", "░")}
NAV_LABELS = {
    "tri": ("◀ Previous", "Next ▶"), "arrows": ("‹ Previous", "Next ›"), "chevrons": ("‹", "›"), "words": ("Previous", "Next"),
    "brackets": ("[ Prev ]", "[ Next ]"), "long": ("←", "→"), "double": ("« Prev", "Next »"),
}
PAGE_NAMES = {1: "General", 2: "Automation", 3: "Extra", 4: "Time Font", 5: "Edit Style",
              6: "Actions", 7: "Filters", 8: "Dashboard", 9: "Backup & Presets"}

GROUPS = {
    "theme": ("Theme", "Title, frame, dividers and section headings", [
        ("title", "Title text", ["TNT Self · Control Center", "TNT Self", "Control Center", "Panel", "Self Panel"]),
        ("deco", "Title mark", ["·", "◆", "▸", "✦", "※", "❖", "◈", "▪", "•", "none"]),
        ("frame", "Header frame", ["line", "box", "sandwich", "plain", "none"]),
        ("divider", "Divider character", ["─", "━", "═", "┄", "┈", "▬", "·", "-", "~"]),
        ("dividerlen", "Divider length", ["10", "14", "18", "20", "22", "26"]),
        ("sectionstyle", "Section headings", ["plain", "deco", "dashes", "caps", "brackets"]),
    ]),
    "buttons": ("Buttons", "How toggle buttons look", [
        ("marks", "State marks", list(MARKS)),
        ("markpos", "Mark position", ["right", "left"]),
        ("cols", "Buttons per row", ["1", "2", "3"]),
        ("case", "Label case", ["normal", "upper", "lower", "title"]),
        ("compact", "Short labels", ["off", "on"]),
        ("bullet", "Label bullet", ["none", "•", "▸", "›", "·", "◦", "–"]),
        ("fontcols", "Font page columns", ["2", "3", "4"]),
    ]),
    "header": ("Header", "What the top of every page shows", [
        ("user", "Show account", ["on", "off"]),
        ("stats", "Show counters", ["on", "off"]),
        ("bar", "Show progress bar", ["on", "off"]),
        ("barstyle", "Bar style", list(BAR_STYLES)),
        ("barlen", "Bar length", ["6", "8", "10", "12", "16"]),
        ("percent", "Show percent", ["on", "off"]),
        ("desc", "Show page description", ["on", "off"]),
        ("hint", "Show hint line", ["on", "off"]),
        ("overview", "Category overview", ["on", "off"]),
        ("status", "System status on dashboard", ["on", "off"]),
    ]),
    "nav": ("Navigation", "Previous, next, home and close buttons", [
        ("navlabels", "Previous and next labels", list(NAV_LABELS)),
        ("navdiv", "Divider above navigation", ["on", "off"]),
        ("navdivlabel", "Divider button text", ["————", "– – – –", "• • •", "▬▬▬▬", "· · ·", "═════"]),
        ("indicator", "Page indicator", ["on", "off"]),
        ("homebtn", "Main menu button", ["on", "off"]),
        ("wrap", "Wrap around at the ends", ["on", "off"]),
        ("close", "Close button", ["on", "off"]),
    ]),
    "layout": ("Layout", "Home page and general behavior", [
        ("icons", "Emoji level", ["none", "minimal"]),
        ("homecols", "Home sections per row", ["1", "2", "3"]),
        ("hometoggles", "Quick toggles on home", ["on", "off"]),
        ("notice", "Change notice above panel", ["on", "off"]),
    ]),
    "sections": ("Sections", "Choose which sections appear on the home page", [
        (f"p{n}", PAGE_NAMES[n], ["on", "off"]) for n in range(1, 10)
    ]),
}
DEFAULTS = {
    "title": "TNT Self · Control Center", "deco": "◆", "frame": "line", "divider": "─", "dividerlen": "20",
    "sectionstyle": "dashes", "marks": "ring", "markpos": "left", "cols": "2", "case": "normal", "compact": "off",
    "bullet": "none", "fontcols": "3", "user": "on", "stats": "on", "bar": "on", "barstyle": "blocks",
    "barlen": "10", "percent": "on", "desc": "on", "hint": "on", "overview": "on", "status": "on",
    "navlabels": "tri", "navdiv": "on", "navdivlabel": "————", "indicator": "on", "homebtn": "on",
    "wrap": "on", "close": "on", "icons": "minimal", "homecols": "2", "hometoggles": "on", "notice": "on",
    **{f"p{n}": "on" for n in range(1, 10)},
}
PRESETS = {
    "default": {},
    "clean": {"frame": "plain", "marks": "check", "deco": "none", "sectionstyle": "plain", "hint": "off", "overview": "off"},
    "compact": {"cols": "3", "homecols": "3", "desc": "off", "hint": "off", "bar": "off", "compact": "on", "navdiv": "off", "frame": "plain"},
    "boxed": {"frame": "box", "divider": "═", "dividerlen": "18", "marks": "blocks", "sectionstyle": "dashes", "barstyle": "squares"},
    "minimal": {"frame": "none", "stats": "off", "bar": "off", "desc": "off", "hint": "off", "overview": "off",
                "icons": "none", "marks": "dot", "sectionstyle": "plain", "deco": "none"},
    "retro": {"frame": "sandwich", "divider": "~", "marks": "text", "case": "upper", "bullet": "›", "barstyle": "shades",
              "sectionstyle": "brackets", "deco": "※", "title": "Self Panel"},
}
GROUP_ORDER = ["theme", "buttons", "header", "nav", "layout", "sections"]
_LABEL_SHORT = (("Mark ", ""), (" in this chat", " here"), ("Anti-spam ", "AS "), ("Anti ", "A. "),
                ("private", "pv"), ("Private", "Pv"), ("messages", "msgs"), ("Delete ", "Del "))


def _mp():
    return importlib.import_module("TNTSelf.plugins.MainPanel")


def _stored(event):
    db = _mp()._db(event)
    data = db.get_key("PANEL_STYLE") if db else None
    return dict(data) if isinstance(data, dict) else {}


def _save(event, data):
    _mp()._db(event).set_key("PANEL_STYLE", data)


def style(event):
    valid = {key: set(values) for _, (_, _, opts) in GROUPS.items() for key, _, values in opts}
    result = dict(DEFAULTS)
    for key, value in _stored(event).items():
        if key in valid and str(value) in valid[key]:
            result[key] = str(value)
    return result


def _bar(enabled, total, st):
    on, off = BAR_STYLES.get(st["barstyle"], BAR_STYLES["blocks"])
    length = int(st["barlen"])
    if total <= 0:
        return off * length
    filled = max(0, min(length, round(enabled / total * length)))
    return on * filled + off * (length - filled)


def _case(text, mode):
    return {"upper": text.upper(), "lower": text.lower(), "title": text.title()}.get(mode, text)


def columns(event):
    return int(style(event)["cols"])


def font_columns(event):
    return int(style(event)["fontcols"])


def show_close(event):
    return style(event)["close"] == "on"


def show_notice(event):
    return style(event)["notice"] == "on"


def fmt_label(event, label, active):
    st = style(event)
    label = str(label)
    if st["compact"] == "on":
        for old, new in _LABEL_SHORT:
            label = label.replace(old, new)
    label = _case(label, st["case"])
    bullet = "" if st["bullet"] == "none" else st["bullet"] + " "
    on, off = MARKS.get(st["marks"], MARKS["dot"])
    mark = on if active else off
    if st["markpos"] == "left":
        return f"{mark}  {bullet}{label}"
    return f"{bullet}{label}  ·  {mark}"


def fmt_section(event, label):
    st = style(event)
    deco = "" if st["deco"] == "none" else st["deco"]
    kind = st["sectionstyle"]
    if kind == "deco" and deco:
        return f"{deco} {label}"
    if kind == "dashes":
        return f"── {label} ──"
    if kind == "caps":
        return label.upper()
    if kind == "brackets":
        return f"[ {label} ]"
    return label


def header(event, page):
    mp = _mp()
    st = style(event)
    deco = "" if st["deco"] == "none" else st["deco"] + " "
    div = st["divider"] * int(st["dividerlen"])
    title = st["title"]
    frame = st["frame"]
    if frame == "box":
        head = f"╭{div}╮\n  {deco}**{title}**\n╰{div}╯\n"
    elif frame == "sandwich":
        head = f"{div}\n{deco}**{title}**\n{div}\n"
    elif frame == "plain":
        head = f"{deco}**{title}**\n"
    elif frame == "none":
        head = ""
    else:
        head = f"{deco}**{title}**\n{div}\n"
    enabled, disabled = mp._counts(event)
    total = enabled + disabled
    lines = []
    if st["user"] == "on" and page == 0:
        icon = "👤 " if st["icons"] == "minimal" else ""
        lines.append(f"{icon}{mp._mention(event)}")
    stat_parts = []
    if st["bar"] == "on":
        stat_parts.append(_bar(enabled, total, st))
    if st["percent"] == "on":
        stat_parts.append(f"**{round(enabled / total * 100) if total else 0}%**")
    if st["stats"] == "on":
        stat_parts.append(f"**{enabled}** active  ·  **{disabled}** inactive")
    if stat_parts:
        lines.append("  ·  ".join(stat_parts))
    body = []
    if page == 0:
        if st["hint"] == "on":
            body.append(mp._tx("intro"))
    else:
        heading = f"**{mp._tx(f'page_{page}_name')}**"
        if st["desc"] == "on":
            heading += f"  ·  {mp._tx(f'page_{page}_desc')}"
        body.append(heading)
        if st["hint"] == "on":
            body.append(mp._tx("tap"))
    text = head + "\n".join(lines)
    if body:
        text += ("\n\n" if text else "") + "\n\n".join(body)
    return text


def _overview(event, st):
    mp = _mp()
    rows = []
    for key, enabled, total in mp._category_stats(event):
        bar = (_bar(enabled, total, st) + "  ") if st["bar"] == "on" else ""
        rows.append(f"{mp._tx('category_' + key)}  {bar}{enabled}/{total}")
    return "\n\n**" + mp._tx("categories_overview") + "**\n" + "\n".join(rows) if rows else ""


def render_extra(event, page):
    mp = _mp()
    st = style(event)
    text = ""
    if page == 0 and st["overview"] == "on":
        text += _overview(event, st)
    if page == 8:
        if st["status"] == "on":
            text += "\n\n" + mp._system_status(event)
        if st["overview"] == "on":
            text += _overview(event, st)
    if page == 9:
        snap = (mp._db(event).get_key("PANEL_SNAPSHOT") or {}).get("_time")
        text += "\n\n" + (mp._tx("snap_info", time=snap) if snap else mp._tx("snap_empty"))
    return text


def _visible(st):
    pages = [n for n in range(1, 10) if st[f"p{n}"] == "on"]
    return pages or list(range(1, 10))


def _divider(event, st):
    return [_mp()._button(event, st["navdivlabel"], "Empty")]


def home_buttons(event, chatid):
    mp = _mp()
    st = style(event)
    event._panel_chatid, event._panel_page = int(chatid), 0
    rows = []
    if st["hometoggles"] == "on":
        toggles = [mp._mode_button(event, key, default="ON" if key in ("SELFALL", "ANTI_SPAM", "QUICK_MODE") else "OFF")
                   for key in ("SELFALL", "ANTI_SPAM", "QUICK_MODE", "ONLINE_MODE")]
        rows += mp._chunks(toggles, 2)
    size = int(st["homecols"])
    lead = "❯ " if st["bullet"] == "none" else st["bullet"] + " "
    sections = [mp._button(event, lead + _case(mp._tx(f"page_{n}_name"), st["case"]), f"Page:{chatid}:{n}") for n in _visible(st)]
    rows += [sections[i:i + size] for i in range(0, len(sections), size)]
    rows.append(_divider(event, st))
    rows.append([mp._button(event, "Style settings", f"MS:home:{chatid}"),
                 mp._button(event, mp._tx("switch_classic"), f"UI:classic:{chatid}")])
    return rows


def nav(event, chatid, page):
    mp = _mp()
    st = style(event)
    pages = _visible(st)
    prev_label, next_label = NAV_LABELS.get(st["navlabels"], NAV_LABELS["arrows"])
    if page in pages:
        index = pages.index(page)
        prev_page = pages[index - 1] if index > 0 else (pages[-1] if st["wrap"] == "on" else None)
        next_page = pages[index + 1] if index < len(pages) - 1 else (pages[0] if st["wrap"] == "on" else None)
        position = f"{index + 1}/{len(pages)}"
    else:
        prev_page, next_page, position = pages[-1], pages[0], f"{page}/{mp.PAGES_COUNT}"
    rows = []
    if st["navdiv"] == "on":
        rows.append(_divider(event, st))
    moves = []
    if prev_page is not None:
        moves.append(mp._button(event, prev_label, f"Page:{chatid}:{prev_page}"))
    if next_page is not None:
        moves.append(mp._button(event, next_label, f"Page:{chatid}:{next_page}"))
    if moves:
        rows.append(moves)
    bottom = []
    if st["indicator"] == "on":
        bottom.append(mp._button(event, f"{mp._tx('page_label')} {position}", "Empty"))
    if st["homebtn"] == "on":
        bottom.append(mp._button(event, mp._tx("home"), f"Page:{chatid}:0"))
    if bottom:
        rows.append(bottom)
    return rows


# ---------- style settings area ----------

def _display(key, value):
    if key == "marks":
        on, off = MARKS[value]
        return f"{on} {off}"
    if key == "navlabels":
        return " ".join(NAV_LABELS[value])
    if key == "barstyle":
        on, off = BAR_STYLES[value]
        return on * 3 + off * 3
    return str(value)


def _sample(event):
    return f"{header(event, 1)}\n\n{fmt_label(event, 'Anti spam', True)}\n{fmt_label(event, 'Online', False)}"


def style_screen(event, chatid, group):
    mp = _mp()
    st = style(event)
    rows = []

    def button(label, data):
        return mp._button(event, label, data)

    def pack(items, width):
        return [items[i:i + width] for i in range(0, len(items), width)]

    if group == "home":
        text = "**Style settings**\n\nChoose a part to edit. Each part is separate and only affects the Modern panel."
        rows += pack([button(GROUPS[name][0], f"MS:{name}:{chatid}") for name in GROUP_ORDER], 2)
        rows.append([button("Presets", f"MS:presets:{chatid}"), button("Preview", f"MS:preview:{chatid}")])
        rows.append([button("Reset all", f"MR:all:{chatid}")])
    elif group == "presets":
        text = "**Style presets**\n\nApply a ready-made look. You can adjust it afterwards."
        rows += pack([button(name.title(), f"MP:{name}:{chatid}") for name in PRESETS], 2)
    elif group == "preview":
        text = "**Preview**\n\n" + _sample(event)
    elif group in GROUPS:
        title, desc, options = GROUPS[group]
        text = f"**{title}**  ·  {desc}\n\n" + _sample(event)
        if group == "sections":
            items = [button(fmt_label(event, name, st[key] == "on"), f"MV:{group}:{key}:{1 if st[key] == 'on' else 0}:{chatid}")
                     for key, name, _values in options]
            rows += pack(items, 2)
        else:
            for key, name, values in options:
                rows.append([button(fmt_section(event, name), "Empty")])
                items = [button(("● " if st[key] == value else "") + _display(key, value), f"MV:{group}:{key}:{index}:{chatid}")
                         for index, value in enumerate(values)]
                rows += pack(items, 2 if key in ("title", "navlabels", "navdivlabel") else 3)
        rows.append([button("Reset this part", f"MR:{group}:{chatid}")])
    else:
        text, group = "**Style settings**", "home"
    rows.append([button("————", "Empty")])
    rows.append([button("‹ Back" if group != "home" else "Back to panel", f"MS:home:{chatid}" if group != "home" else f"Page:{chatid}:0")])
    rows.append([button(mp._tx("close"), "ClosePanel")])
    return text, mp._inline_only(rows)


async def _show(event, chatid, group, notice=""):
    text, buttons = style_screen(event, chatid, group)
    await event.edit(text=(notice + "\n\n" if notice else "") + text, buttons=buttons)


@client.Callback(data=r"^TP:(\d+):MS:([a-z]+):(-?\d+)$")
async def style_open(event):
    await _show(event, int(event.data_match.group(3)), event.data_match.group(2).decode("utf-8"))


@client.Callback(data=r"^TP:(\d+):MV:([a-z]+):([a-z0-9]+):(\d+):(-?\d+)$")
async def style_set(event):
    group, key, index, chatid = [event.data_match.group(i).decode("utf-8") for i in (2, 3, 4, 5)]
    options = {k: values for k, _, values in GROUPS[group][2]} if group in GROUPS else {}
    if key not in options or int(index) >= len(options[key]):
        return await event.answer("Invalid style option.", alert=True)
    data = _stored(event)
    data[key] = options[key][int(index)]
    _save(event, data)
    await _show(event, int(chatid), group)


@client.Callback(data=r"^TP:(\d+):MP:([a-z]+):(-?\d+)$")
async def style_preset(event):
    name, chatid = event.data_match.group(2).decode("utf-8"), int(event.data_match.group(3))
    if name not in PRESETS:
        return await event.answer("Invalid style preset.", alert=True)
    _save(event, dict(PRESETS[name]))
    await _show(event, chatid, "presets", f"Preset applied: {name.title()}")


@client.Callback(data=r"^TP:(\d+):MR:([a-z]+):(-?\d+)$")
async def style_reset(event):
    group, chatid = event.data_match.group(2).decode("utf-8"), int(event.data_match.group(3))
    if group == "all":
        _save(event, {})
        return await _show(event, chatid, "home", "All style settings were reset.")
    if group not in GROUPS:
        return await event.answer("Invalid style option.", alert=True)
    data = _stored(event)
    for key, _, _values in GROUPS[group][2]:
        data.pop(key, None)
    _save(event, data)
    await _show(event, chatid, group, "This part was reset.")
