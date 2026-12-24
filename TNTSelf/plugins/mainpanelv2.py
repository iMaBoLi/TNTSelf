"""Panel 2: an automation centre for Self settings.

Panel 1 is a grid of on/off switches split into pages. Panel 2 is built around
what is happening right now:

* a live home screen that lists only what is running, pending and conflicting;
* a card per setting with temporary switching (auto revert) and daily windows;
* scenes (saved setups) with a preview of every change before it is applied;
* a change timeline with per-change undo;
* search and text commands, so no page browsing is needed.
"""
from __future__ import annotations

import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.plugins.MainPanel import (
    BASE_BOOL_DEFAULTS, CATEGORY_KEYS, MODE_INFO, PRESETS, STRINGS as V1,
)
from TNTSelf.functions.strings import themed

__NAME__ = "Panel2"
__INFO__ = {
    "Help": "Automation Centre: Live Status, Timers, Daily Schedules, Scenes And Undo.",
    "Commands": {
        "{CMD}Panel2": {"Help": "Open The Live Automation Centre."},
        "{CMD}Panel2 <setting>": {"Help": "Open The Card Of One Setting.", "Input": {"<setting>": "Name Or Part Of It"}},
        "{CMD}Panel2 on <setting> [30m|2h|1d]": {"Help": "Turn A Setting On, Optionally Only For A While."},
        "{CMD}Panel2 off <setting> [30m|2h|1d]": {"Help": "Turn A Setting Off, Optionally Only For A While."},
        "{CMD}Panel2 window <HH:MM-HH:MM> <setting>": {"Help": "Keep A Setting On During A Daily Time Window."},
        "{CMD}Panel2 save <name>": {"Help": "Save The Current Setup As A Scene."},
        "{CMD}Panel2 run <name>": {"Help": "Apply A Scene."},
        "{CMD}Panel2 drop <name>": {"Help": "Delete One Of Your Scenes."},
        "{CMD}Panel2 undo": {"Help": "Undo The Last Change Made Here."},
    },
}
client.HELP.update({__NAME__: __INFO__})

TZ = ZoneInfo("Asia/Tehran")
TIMERS, RULES, HISTORY, SCENES = "P2_TIMERS", "P2_RULES", "P2_HISTORY", "P2_SCENES"
DURATIONS = (15, 60, 480, 1440)
WINDOWS = (("Night", "23:00", "07:00"), ("Work", "09:00", "17:00"), ("Evening", "18:00", "23:00"))

PER_CHAT = (
    ("SELFCHATS", "Self Commands Here"),
    ("REPEAT_CHATS", "Repeat Here"),
    ("REACTION_CHATS", "Reaction Here"),
    ("POKER_CHATS", "Poker Here"),
    ("READ_CHATS", "Mark Read Here"),
    ("COPYACTION_CHATS", "Copy Action Here"),
    ("ACTION_CHATS", "Send Action Here"),
)
CHOICES = {
    "TIME_FONT": ("Clock Font", 1),
    "EDIT_MODE": ("Edit Style", ""),
    "ACTION_TYPE": ("Chat Action", "random"),
    "ANTISPAMPV_TYPE": ("Anti-spam Action", "Mute"),
}
CHOICE_KEYS = tuple(CHOICES)


# ------------------------------------------------------------------ model
def _keys():
    keys = list(BASE_BOOL_DEFAULTS)
    keys += [k for k in getattr(client.functions, "PVFILTERS", []) if k not in keys]
    return keys


def _label(key):
    if key.startswith("FILTERPV_"):
        return "Block Private " + key.split("_", 1)[1].lower()
    return V1.get("mode_" + key, key)


def _about(key):
    if key.startswith("FILTERPV_"):
        return f"Private Messages Containing {key.split('_', 1)[1].lower()} Are Filtered."
    return MODE_INFO.get(key, "")


def _db(app):
    return app.DB


def _get(app, key):
    return _db(app).get_key(key) or BASE_BOOL_DEFAULTS.get(key, "OFF")


def _is_on(app, key):
    return _get(app, key) == "ON"


def _load(app, key, kind):
    value = _db(app).get_key(key)
    return value if isinstance(value, kind) else kind()


def _apply(app, changes, why):
    """Write several settings at once and record what really changed."""
    db, done = _db(app), []
    for key, value in changes.items():
        old = db.get_key(key)
        if old is None or old == "":
            old = BASE_BOOL_DEFAULTS.get(key, "OFF") if key in _keys() else None
        if str(old) == str(value):
            continue
        db.set_key(key, value)
        done.append([key, old, value])
    if done:
        history = _load(app, HISTORY, list)
        history.insert(0, {"t": int(time.time()), "why": why, "changes": done})
        db.set_key(HISTORY, history[:25])
    return len(done)


def _undo(app, index=0):
    history = _load(app, HISTORY, list)
    if not 0 <= index < len(history):
        return 0
    entry = history.pop(index)
    for key, old, _new in entry["changes"]:
        _db(app).set_key(key, old)
    _db(app).set_key(HISTORY, history)
    return len(entry["changes"])


def _switch(app, key, state, minutes=0):
    """Turn a setting on/off; with ``minutes`` it goes back to the previous state later."""
    timers = _load(app, TIMERS, dict)
    previous = timers[key]["back"] if key in timers else _get(app, key)
    timers.pop(key, None)
    if minutes:
        timers[key] = {"until": int(time.time()) + minutes * 60, "back": previous}
    _db(app).set_key(TIMERS, timers)
    _apply(app, {key: state}, f"{_label(key)} {state.lower()}" + (f" for {_span(minutes * 60)}" if minutes else ""))


def _span(seconds):
    seconds = max(0, int(seconds))
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = (rest + 59) // 60
    if minutes == 60:
        hours, minutes = hours + 1, 0
    parts = [f"{days}d" if days else "", f"{hours}h" if hours else "", f"{minutes}m" if minutes else ""]
    return " ".join(p for p in parts if p) or "0m"


def _minutes(text):
    match = re.fullmatch(r"(\d{1,4})([mhd])", text.strip().lower())
    if not match:
        return 0
    return int(match.group(1)) * {"m": 1, "h": 60, "d": 1440}[match.group(2)]


def _norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _find(query):
    wanted = _norm(query)
    if not wanted:
        return []
    keys = _keys()
    exact = [k for k in keys if wanted in (_norm(_label(k)), _norm(k), _norm(k.replace("_MODE", "")))]
    if exact:
        return exact
    found = [k for k in keys if wanted in _norm(_label(k)) or wanted in _norm(k)]
    if found:
        return found
    words = [w for w in query.lower().split() if len(w) > 2]
    return [k for k in keys if words and all(w in _about(k).lower() for w in words)]


def _add_rule(app, key, start, end):
    rules = [r for r in _load(app, RULES, list) if not (r["key"] == key and r["on"] == start and r["off"] == end)]
    rules.append({"key": key, "on": start, "off": end})
    _db(app).set_key(RULES, rules[-20:])
    now = datetime.now(TZ).strftime("%H:%M")
    inside = start <= now < end if start < end else (now >= start or now < end)
    _switch(app, key, "ON" if inside else "OFF")


def _warnings(app):
    notes = []
    if _is_on(app, "READALL_MODE") and any(_is_on(app, k) for k in ("READPV_MODE", "READGP_MODE", "READCH_MODE", "READMENTION_MODE")):
        notes.append("'Mark All Read' Already Covers The Other Read Switches.")
    if _is_on(app, "ANTISPAMPVWARN_MODE") and not _is_on(app, "ANTISPAMPV_MODE"):
        notes.append("Anti-spam Warning Does Nothing While Anti-spam Private Is Off.")
    if _is_on(app, "AUTOEDIT_MODE") and _is_on(app, "SMEDIT_MODE"):
        notes.append("Auto Edit And Smart Edit Both Rewrite Your Messages.")
    if _is_on(app, "NAME_MODE") and _is_on(app, "RANDPROF_MODE"):
        notes.append("Name Clock And Random Profile Both Change Your Name.")
    if _is_on(app, "SIMILAR_MODE") and (_is_on(app, "NAME_MODE") or _is_on(app, "BIO_MODE")):
        notes.append("Similar Mode Can Be Overwritten By The Name/Bio Clock.")
    if _is_on(app, "AUTOJOIN_MODE") and _is_on(app, "AUTOLEAVE_MODE"):
        notes.append("Auto Join And Auto Leave Are Both On.")
    return notes


def _scenes(app):
    """Built-in scenes first, then the user's own. Each is (name, changes, own)."""
    items = [(name.title(), changes, False) for name, changes in PRESETS.items()]
    items += [(name, changes, True) for name, changes in _load(app, SCENES, dict).items()]
    return items


def _diff(app, changes):
    return [(k, v) for k, v in changes.items() if k in _keys() and _get(app, k) != v]


def _save_scene(app, name):
    scenes = _load(app, SCENES, dict)
    scenes[name[:24]] = {key: _get(app, key) for key in _keys()}
    _db(app).set_key(SCENES, scenes)


# ------------------------------------------------------------------ views
# Every view returns (text, rows). ``o`` is the owner id, ``c`` the chat id (0 = unknown).
def _btn(o, c, label, *parts, style="primary"):
    return Button.inline(label, data=":".join(["TP", str(o), "P2", str(c), *map(str, parts)]), style=style)


def _grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def _home_row(o, c):
    return [_btn(o, c, "Dashboard", "home", style="success"), _btn(o, c, "Close", "close", style="danger")]


def view_home(app, o, c):
    timers, rules = _load(app, TIMERS, dict), _load(app, RULES, list)
    keys = _keys()
    active = [k for k in keys if _is_on(app, k)]
    lines = ["**AUTOMATION CENTRE**", f"`{datetime.now(TZ):%H:%M}`  ·  {len(active)} of {len(keys)} running", ""]
    lines.append("**Running Now**")
    for key in active[:14]:
        tail = f"  ⏳ {_span(timers[key]['until'] - time.time())} Left" if key in timers else ""
        lines.append(f"🟢 {_label(key)}{tail}")
    if len(active) > 14:
        lines.append(f"…And {len(active) - 14} More")
    if not active:
        lines.append("Nothing. Your Account Is Quiet.")
    paused = [(k, t) for k, t in timers.items() if not _is_on(app, k)]
    if paused:
        lines += ["", "**Paused For A While**"]
        lines += [f"⏸ {_label(k)} Back In {_span(t['until'] - time.time())}" for k, t in paused[:6]]
    if rules:
        lines += ["", f"**֍ Daily Windows:** {len(rules)}"]
    warnings = _warnings(app)
    if warnings:
        lines += ["", "**Needs Attention**"] + [f"⚠️ {w}" for w in warnings]
    lines += ["", "Tap A Running Item To Manage It, Or Search For Any Setting."]

    rows = _grid([_btn(o, c, f"🟢 {_label(k)}", "card", keys.index(k), style="success") for k in active[:8]])
    rows.append([Button.switch_inline("🔎 Find Any Setting", query="P2F ", same_peer=True)])
    rows.append([_btn(o, c, "🎬 Scenes", "scenes"), _btn(o, c, "⏰ Schedule", "sched")])
    rows.append([_btn(o, c, "🕘 Timeline", "hist"), _btn(o, c, "💬 This Chat", "chat")])
    rows.append([_btn(o, c, "🎛 Styles", "styles"), _btn(o, c, "🗺 All Areas", "areas")])
    rows.append([_btn(o, c, "⟳ Refresh", "home"), _btn(o, c, "Close", "close", style="danger")])
    return "\n".join(lines), rows


def view_card(app, o, c, index):
    keys = _keys()
    key = keys[index]
    on = _is_on(app, key)
    timers, rules = _load(app, TIMERS, dict), _load(app, RULES, list)
    lines = [f"**{_label(key).upper()}**", "🟢 Running" if on else "⚪ Stopped", "", _about(key)]
    if key in timers:
        lines += ["", f"⏳ Goes Back To **{timers[key]['back']}** In {_span(timers[key]['until'] - time.time())}"]
    own = [r for r in rules if r["key"] == key]
    if own:
        lines += ["", "**Daily Windows**"] + [f"• On From {r['on']} To {r['off']}" for r in own]
    last = next((h for h in _load(app, HISTORY, list) if any(ch[0] == key for ch in h["changes"])), None)
    if last:
        lines += ["", f"Last Change: {datetime.fromtimestamp(last['t'], TZ):%d %b %H:%M} ({last['why']})"]
    word = _label(key).lower()
    lines += ["", f"Quick Command: `{client.CMD}Panel2 {'off' if on else 'on'} {word} 1h`"]

    target = "OFF" if on else "ON"
    rows = [[_btn(o, c, "■ Stop" if on else "▶ Start", "set", index, target, 0, style="danger" if on else "success")]]
    rows.append([_btn(o, c, f"{'Pause' if on else 'Run'} {_span(m * 60)}", "set", index, target, m) for m in DURATIONS[:2]])
    rows.append([_btn(o, c, f"{'Pause' if on else 'Run'} {_span(m * 60)}", "set", index, target, m) for m in DURATIONS[2:]])
    rows.append([_btn(o, c, f"⏰ {name}", "win", index, i) for i, (name, _s, _e) in enumerate(WINDOWS)])
    if own:
        rows.append([_btn(o, c, "Remove Its Windows", "unwin", index, style="danger")])
    if key in timers:
        rows.append([_btn(o, c, "Keep Current State (Cancel Timer)", "keep", index)])
    rows.append(_home_row(o, c))
    return "\n".join(lines), rows


def view_areas(app, o, c):
    lines = ["**ALL AREAS**", ""]
    rows = []
    areas = _areas()
    for i, (name, keys) in enumerate(areas):
        running = sum(_is_on(app, k) for k in keys)
        lines.append(f"**{name}**  {'●' * running}{'○' * (len(keys) - running)}")
        rows.append(_btn(o, c, f"{name} {running}/{len(keys)}", "area", i))
    return "\n".join(lines), _grid(rows) + [_home_row(o, c)]


def _areas():
    areas = [(name.title(), list(keys)) for name, (_icon, keys) in CATEGORY_KEYS.items()]
    filters_ = [k for k in _keys() if k.startswith("FILTERPV_")]
    if filters_:
        areas.append(("Filters", filters_))
    return areas


def view_area(app, o, c, index):
    name, members = _areas()[index]
    keys = _keys()
    lines = [f"**{name.upper()}**", ""]
    lines += [f"{'🟢' if _is_on(app, k) else '⚪'} **{_label(k)}**: {_about(k)}" for k in members]
    lines += ["", "Open A Setting To Control It."]
    rows = _grid([_btn(o, c, f"{'🟢' if _is_on(app, k) else '⚪'} {_label(k)}", "card", keys.index(k),
                       style="success" if _is_on(app, k) else "default") for k in members])
    rows.append([_btn(o, c, "Stop Everything Here", "areaoff", index, style="danger")])
    rows.append([_btn(o, c, "‹ Areas", "areas")])
    rows.append(_home_row(o, c))
    return "\n".join(lines)[:3900], rows


def view_scenes(app, o, c):
    lines = ["**SCENES**", "A Scene Is A Whole Setup Applied In One Go.", ""]
    rows = []
    for i, (name, changes, own) in enumerate(_scenes(app)):
        count = len(_diff(app, changes))
        lines.append(f"{'⭐' if own else '🎬'} **{name}**: " + ("Active Now" if not count else f"{count} Change(s)"))
        rows.append(_btn(o, c, f"{'⭐' if own else '🎬'} {name}", "scene", i))
    lines += ["", f"Name Your Own: `{client.CMD}Panel2 Save Sleep`"]
    rows = _grid(rows) + [[_btn(o, c, "＋ Save Current Setup", "snap", style="success")], _home_row(o, c)]
    return "\n".join(lines), rows


def view_scene(app, o, c, index):
    name, changes, own = _scenes(app)[index]
    diff = _diff(app, changes)
    lines = [f"**SCENE: {name}**", ""]
    if diff:
        lines.append("Applying It Will:")
        lines += [f"{'▶ Start' if v == 'ON' else '■ Stop'} {_label(k)}" for k, v in diff[:30]]
        if len(diff) > 30:
            lines.append(f"…And {len(diff) - 30} More")
    else:
        lines.append("Your Setup Already Matches This Scene.")
    rows = []
    if diff:
        rows.append([_btn(o, c, f"Apply {len(diff)} Change(s)", "run", index, style="success")])
    if own:
        rows.append([_btn(o, c, "Delete Scene", "drop", index, style="danger")])
    rows.append([_btn(o, c, "‹ Scenes", "scenes")])
    rows.append(_home_row(o, c))
    return "\n".join(lines), rows


def view_sched(app, o, c):
    timers, rules = _load(app, TIMERS, dict), _load(app, RULES, list)
    lines = ["**SCHEDULE**", f"Time Zone: {TZ.key}", "", "**Countdowns**"]
    lines += [f"⏳ {_label(k)} → {t['back']} In {_span(t['until'] - time.time())}" for k, t in timers.items()] or ["None"]
    lines += ["", "**Daily Windows**"]
    lines += [f"{i}. {_label(r['key'])}: {r['on']} To {r['off']}" for i, r in enumerate(rules, 1)] or ["None"]
    lines += ["", f"Custom Window: `{client.CMD}Panel2 Window 01:00-08:30 Anti Spam`"]
    rows = _grid([_btn(o, c, f"✕ Window {i + 1}", "delwin", i, style="danger") for i in range(len(rules))], 3)
    rows.append(_home_row(o, c))
    return "\n".join(lines)[:3900], rows


def view_hist(app, o, c):
    history = _load(app, HISTORY, list)
    lines = ["**TIMELINE**", ""]
    rows = []
    for i, entry in enumerate(history[:8]):
        lines.append(f"**{i + 1}.** `{datetime.fromtimestamp(entry['t'], TZ):%d/%m %H:%M}` {entry['why']}")
        for key, old, new in entry["changes"][:4]:
            label = CHOICES[key][0] if key in CHOICES else _label(key)
            lines.append(f"      {label}: {old if old not in (None, '') else '-'} → {new if new not in (None, '') else '-'}")
        rows.append(_btn(o, c, f"↩ Undo {i + 1}", "undo", i))
    if not history:
        lines.append("No Changes Yet.")
    return "\n".join(lines)[:3900], _grid(rows, 4) + [_home_row(o, c)]


def _in_chat(app, key, chat):
    return chat in [int(x) for x in _load(app, key, list)]


def view_chat(app, o, c):
    if not c:
        return (f"**THIS CHAT**\n\nSend `{client.CMD}Panel2` Inside The Chat You Want To Set Up.", [_home_row(o, c)])
    lines = ["**THIS CHAT**", f"`{c}`", ""]
    rows = []
    for i, (key, label) in enumerate(PER_CHAT):
        listed = _in_chat(app, key, c)
        on = not listed if key == "SELFCHATS" else listed
        lines.append(f"{'🟢' if on else '⚪'} {label}")
        rows.append(_btn(o, c, f"{'🟢' if on else '⚪'} {label}", "chatset", i, style="success" if on else "default"))
    return "\n".join(lines), _grid(rows) + [_home_row(o, c)]


def _options(key):
    f = client.functions
    if key == "TIME_FONT":
        now = datetime.now(TZ).strftime("%H:%M")
        return [("random", "Random"), ("random2", "Mixed")] + [(str(n), f.create_font(now, n)) for n in getattr(f, "FONTS", {})]
    if key == "EDIT_MODE":
        return [("", "Off")] + [(name, name) for name in getattr(f, "EDITS", {})]
    if key == "ACTION_TYPE":
        return [(a, a.replace("record-", "rec ").title()) for a in getattr(f, "ACTIONS", [])]
    return [("Mute", "Mute"), ("Block", "Block")]


def _choice(app, key):
    value = app.DB.get_key(key)
    return CHOICES[key][1] if value is None or value == "" else value


def view_styles(app, o, c):
    lines = ["**STYLES**", "How Things Look And Behave When They Run.", ""]
    rows = []
    for i, key in enumerate(CHOICE_KEYS):
        shown = dict(_options(key)).get(str(_choice(app, key)), _choice(app, key)) or "Off"
        lines.append(f"**֍ {CHOICES[key][0]}:** {shown}")
        rows.append(_btn(o, c, CHOICES[key][0], "style", i))
    return "\n".join(lines), _grid(rows) + [_home_row(o, c)]


def view_style(app, o, c, index):
    key = CHOICE_KEYS[index]
    current = str(_choice(app, key))
    buttons = [_btn(o, c, ("● " if value == current else "") + label, "pick", index, n,
                    style="success" if value == current else "default")
               for n, (value, label) in enumerate(_options(key))]
    rows = _grid(buttons, 3) + [[_btn(o, c, "‹ Styles", "styles")], _home_row(o, c)]
    return f"**{CHOICES[key][0].upper()}**\n\n{MODE_INFO.get(key, '')}", rows


# ------------------------------------------------------------------ callbacks
def _perform(app, c, action, args):
    """Run a button action and return (view function, view args, toast)."""
    keys = _keys()
    nums = [int(a) if re.fullmatch(r"\d+", a) else a for a in args]
    if action == "home":
        return view_home, (), ""
    if action == "card":
        return view_card, (nums[0],), ""
    if action == "set":
        index, state, minutes = nums
        _switch(app, keys[index], state, minutes)
        return view_card, (index,), "Done"
    if action == "keep":
        timers = _load(app, TIMERS, dict)
        timers.pop(keys[nums[0]], None)
        app.DB.set_key(TIMERS, timers)
        return view_card, (nums[0],), "Timer Cancelled"
    if action == "win":
        _name, start, end = WINDOWS[nums[1]]
        _add_rule(app, keys[nums[0]], start, end)
        return view_card, (nums[0],), f"Daily Window {start}-{end} added"
    if action == "unwin":
        app.DB.set_key(RULES, [r for r in _load(app, RULES, list) if r["key"] != keys[nums[0]]])
        return view_card, (nums[0],), "Windows Removed"
    if action == "delwin":
        rules = _load(app, RULES, list)
        if nums[0] < len(rules):
            rules.pop(nums[0])
            app.DB.set_key(RULES, rules)
        return view_sched, (), "Removed"
    if action == "areas":
        return view_areas, (), ""
    if action == "area":
        return view_area, (nums[0],), ""
    if action == "areaoff":
        name, members = _areas()[nums[0]]
        count = _apply(app, {k: "OFF" for k in members}, f"Stopped All In {name}")
        return view_area, (nums[0],), f"{count} stopped"
    if action == "scenes":
        return view_scenes, (), ""
    if action == "scene":
        return view_scene, (nums[0],), ""
    if action == "run":
        name, changes, _own = _scenes(app)[nums[0]]
        count = _apply(app, dict(_diff(app, changes)), f"scene {name}")
        return view_home, (), f"{name}: {count} change(s)"
    if action == "drop":
        name, _changes, own = _scenes(app)[nums[0]]
        if own:
            scenes = _load(app, SCENES, dict)
            scenes.pop(name, None)
            app.DB.set_key(SCENES, scenes)
        return view_scenes, (), "Deleted"
    if action == "snap":
        name = f"My Scene {len(_load(app, SCENES, dict)) + 1}"
        _save_scene(app, name)
        return view_scenes, (), f"Saved As {name}"
    if action == "sched":
        return view_sched, (), ""
    if action == "hist":
        return view_hist, (), ""
    if action == "undo":
        return view_hist, (), f"Reverted {_undo(app, nums[0])} change(s)"
    if action == "chat":
        return view_chat, (), ""
    if action == "chatset":
        key, label = PER_CHAT[nums[0]]
        chats = [int(x) for x in _load(app, key, list)]
        chats = [x for x in chats if x != c] if c in chats else chats + [c]
        app.DB.set_key(key, chats)
        return view_chat, (), f"Updated: {label}"
    if action == "styles":
        return view_styles, (), ""
    if action == "style":
        return view_style, (nums[0],), ""
    if action == "pick":
        key = CHOICE_KEYS[nums[0]]
        value = _options(key)[nums[1]][0]
        _apply(app, {key: value}, f"{CHOICES[key][0]} changed")
        return view_style, (nums[0],), "Saved"
    return view_home, (), ""


@client.Callback(data=r"^TP:(\d+):P2:(-?\d+):([a-z]+)((?::[A-Za-z0-9]+)*)$")
async def panel2_callback(event):
    owner, chat = int(event.data_match.group(1)), int(event.data_match.group(2))
    action = str(event.data_match.group(3))
    args = [a for a in str(event.data_match.group(4)).split(":") if a]
    if action == "close":
        return await event.edit(f"**֍ Automation Centre Closed. Send {client.CMD}Panel2 To Reopen It.**")
    app = event.user
    try:
        view, params, toast = _perform(app, chat, action, args)
        text, rows = view(app, owner, chat, *params)
    except (IndexError, ValueError):
        return await event.answer("This Button Is Out Of Date. Open The Panel Again.", alert=True)
    if toast:
        await event.answer(toast)
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^P2:(-?\d+):(-?\d+)$")
async def panel2_inline(event):
    chat, index = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    app, owner = event.user, event.sender_id
    if 0 <= index < len(_keys()):
        text, rows = view_card(app, owner, chat, index)
    else:
        text, rows = view_home(app, owner, chat)
    await event.answer([event.builder.article("Automation Centre", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern=r"^P2F(?:\s+(.*))?$")
async def panel2_search(event):
    query = (event.pattern_match.group(1) or "").strip()
    app, owner, keys = event.user, event.sender_id, _keys()
    matches = _find(query) if query else sorted(keys, key=lambda k: not _is_on(app, k))
    results = []
    for key in matches[:25]:
        text, rows = view_card(app, owner, 0, keys.index(key))
        results.append(event.builder.article(f"{'🟢' if _is_on(app, key) else '⚪'} {_label(key)}",
                                             text=text, buttons=rows, description=_about(key)[:90]))
    if not results:
        results.append(event.builder.article("No Setting Matches", text="**֍ No Setting Matches That Search.**"))
    await event.answer(results, cache_time=0)


# ------------------------------------------------------------------ command
def _command_text(app, query):
    """Handle the text form of the panel. Returns a reply, or None to open the UI."""
    word, _, rest = query.partition(" ")
    word, rest = word.lower(), rest.strip()
    if word in ("on", "off") and rest:
        name, _, tail = rest.rpartition(" ")
        minutes = _minutes(tail) if name else 0
        found = _find(name if minutes else rest)
        if len(found) != 1:
            return _ambiguous(rest, found)
        _switch(app, found[0], word.upper(), minutes)
        return f"**{_label(found[0])}** Is Now **{word.upper()}**" + (f" for {_span(minutes * 60)}." if minutes else ".")
    if word == "window" and rest:
        match = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)\s*-\s*([01]?\d|2[0-3]):([0-5]\d)\s+(.+)", rest)
        if not match:
            return f"Use: `{client.CMD}Panel2 Window 23:00-07:00 <setting>`"
        start = f"{int(match[1]):02d}:{match[2]}"
        end = f"{int(match[3]):02d}:{match[4]}"
        if start == end:
            return "Start And End Must Differ."
        found = _find(match[5])
        if len(found) != 1:
            return _ambiguous(match[5], found)
        _add_rule(app, found[0], start, end)
        return f"**{_label(found[0])}** Will Be On Every Day From **{start}** To **{end}**."
    if word == "save" and rest:
        _save_scene(app, rest)
        return f"Scene **{rest[:24]}** Saved."
    if word in ("run", "drop") and rest:
        match = next((s for s in _scenes(app) if _norm(s[0]) == _norm(rest)), None)
        if not match:
            return "Scenes: " + ", ".join(f"`{s[0]}`" for s in _scenes(app))
        name, changes, own = match
        if word == "run":
            return f"Scene **{name}** Applied: {_apply(app, dict(_diff(app, changes)), 'scene ' + name)} Change(s)."
        if not own:
            return "Built-in Scenes Cannot Be Deleted."
        scenes = _load(app, SCENES, dict)
        scenes.pop(name, None)
        app.DB.set_key(SCENES, scenes)
        return f"Scene **{name}** Deleted."
    if word == "undo":
        return f"Reverted {_undo(app)} change(s)."
    return None


def _ambiguous(query, found):
    if not found:
        return f"No Setting Matches `{query}`."
    return "Which One? " + ", ".join(f"`{_label(k)}`" for k in found[:12])


@client.Command(command=r"Panel2(?:\s+(.+))?")
async def panel2(event):
    query = (event.pattern_match.group(1) or "").strip()
    app, index = event.client, -1
    if query:
        reply = _command_text(app, query)
        if reply:
            return await event.edit(themed(reply))
        found = _find(query)
        if len(found) != 1:
            return await event.edit(themed(_ambiguous(query, found)))
        index = _keys().index(found[0])
    await event.edit(client.STRINGS["wait"])
    try:
        result = await app.inline_query(client.bot.me.username, f"P2:{event.chat_id}:{index}")
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        text = view_home(app, app.me.id, event.chat_id)[0] if index < 0 else view_card(app, app.me.id, 0, index)[0]
        await event.edit(f"**֍ {text}**\n\n⚠️ Buttons Unavailable: {str(exc)[:120]}")


# ------------------------------------------------------------------ scheduler
_FIRED = set()


async def panel2_tick():
    now = datetime.now(TZ)
    clock, stamp = now.strftime("%H:%M"), now.strftime("%Y%m%d%H%M")
    for uid, app in list(client.clients.items()):
        try:
            timers = _load(app, TIMERS, dict)
            expired = [k for k, t in timers.items() if t["until"] <= time.time()]
            if expired:
                changes = {k: timers.pop(k)["back"] for k in expired}
                app.DB.set_key(TIMERS, timers)
                _apply(app, changes, "Timer Finished")
            for rule in _load(app, RULES, list):
                for edge, state in (("on", "ON"), ("off", "OFF")):
                    mark = (uid, rule["key"], edge, stamp)
                    if rule[edge] == clock and mark not in _FIRED:
                        _FIRED.add(mark)
                        _apply(app, {rule["key"]: state}, f"Daily Window {rule['on']}-{rule['off']}")
        except Exception:
            client.LOGS.warning("Panel2 schedule failed for %s", uid, exc_info=True)
    for mark in [m for m in _FIRED if m[3] != stamp]:
        _FIRED.discard(mark)


client.scheduler.add_job(panel2_tick, "interval", seconds=30, id="panel2_tick", replace_existing=True)
