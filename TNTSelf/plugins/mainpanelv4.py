"""Panel 4: scenes.

Panels 1 and 2 flip single switches and Panel 3 layers them over time. Panel 4
works with whole setups:

* scenes: save the current setup under a name, preview the difference, apply it,
  or run it every day at a set time;
* undo: every change made here can be reverted;
* pins: a personal dashboard of the switches you use most;
* locks: locked switches are never changed by scenes or bulk actions.
"""
from __future__ import annotations

import re
import time
from datetime import datetime

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.plugins.mainpanelv3 import TZ, _about, _areas, _defaults, _find, _label
from TNTSelf.functions.strings import themed

__NAME__ = "Panel4"
__INFO__ = {
    "Help": "Scene Panel: Save And Apply Whole Setups, Undo, Pins, Locks And Daily Scenes.",
    "Commands": {
        "{CMD}Panel4": {"Help": "Open The Scene Panel."},
        "{CMD}Panel4 save <name>": {"Help": "Save The Current Settings As A Scene."},
        "{CMD}Panel4 apply <name>": {"Help": "Apply A Scene."},
        "{CMD}Panel4 delete <name>": {"Help": "Delete A Scene."},
        "{CMD}Panel4 daily <HH:MM> <name>": {"Help": "Apply A Scene Every Day At This Time ( Tehran )."},
        "{CMD}Panel4 nodaily <name>": {"Help": "Remove The Daily Time Of A Scene."},
        "{CMD}Panel4 pin <setting>": {"Help": "Pin Or Unpin A Setting On The Dashboard."},
        "{CMD}Panel4 lock <setting>": {"Help": "Lock Or Unlock A Setting."},
        "{CMD}Panel4 undo": {"Help": "Revert The Last Change Made By Panel 4."},
    },
}
client.HELP.update({__NAME__: __INFO__})

SCENES, UNDO, PINS, LOCKS = "P4_SCENES", "P4_UNDO", "P4_PINS", "P4_LOCKS"
MAX_SCENES, MAX_UNDO, PER_PAGE = 12, 15, 10


# ------------------------------------------------------------------ model
def _state(app):
    values = {}
    for key, default in _defaults().items():
        value = app.DB.get_key(key)
        values[key] = value if value in ("ON", "OFF") else default
    return values


def _builtin():
    base = _defaults()
    off = {k: "OFF" for k in base}
    off.update({k: "ON" for k in ("SELFALL", "QUICK_MODE", "ANTI_SPAM") if k in base})
    guard = dict(off)
    for k in ("ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE", "ANTIFORWARD_MODE", "ANTIEDIT_MODE",
              "MUTEPV_MODE", "LOVKPV_MODE"):
        if k in base:
            guard[k] = "ON"
    return {"Minimal": off, "Guard": guard}


def _scenes(app):
    return app.DB.get_key(SCENES) or {}


def _values_of(app, name):
    saved = _scenes(app).get(name)
    return saved["values"] if saved else _builtin().get(name)


def _diff(app, values):
    current, locks = _state(app), set(app.DB.get_key(LOCKS) or [])
    return {k: v for k, v in values.items() if k in current and k not in locks and current[k] != v}


def _apply(app, changes, why):
    """Write changes and remember the previous values for undo."""
    if not changes:
        return 0
    current = _state(app)
    history = app.DB.get_key(UNDO) or []
    history.insert(0, {"t": int(time.time()), "why": why, "old": {k: current[k] for k in changes}})
    app.DB.set_key(UNDO, history[:MAX_UNDO])
    for key, value in changes.items():
        app.DB.set_key(key, value)
    return len(changes)


def _undo(app):
    history = app.DB.get_key(UNDO) or []
    if not history:
        return "Nothing To Undo."
    entry = history.pop(0)
    for key, value in entry["old"].items():
        app.DB.set_key(key, value)
    app.DB.set_key(UNDO, history)
    return f"Reverted: {entry['why']}"


def _toggle_list(app, db_key, key):
    items = app.DB.get_key(db_key) or []
    added = key not in items
    if added:
        items.append(key)
    else:
        items.remove(key)
    app.DB.set_key(db_key, items)
    return added


def _scene_names(app):
    return list(_scenes(app)) + [n for n in _builtin() if n not in _scenes(app)]


def _clean_name(text):
    return re.sub(r"[^\w\- ]", "", text).strip()[:20]


def _save_scene(app, name):
    scenes = _scenes(app)
    if name not in scenes and len(scenes) >= MAX_SCENES:
        return False
    daily = scenes.get(name, {}).get("daily", "")
    scenes[name] = {"values": _state(app), "daily": daily}
    app.DB.set_key(SCENES, scenes)
    return True


# ------------------------------------------------------------------ views
def _btn(o, label, action, arg=0, extra=0, style="primary"):
    return Button.inline(label, data=f"TP:{o}:P4:{action}:{arg}:{extra}", style=style)


def _foot(o):
    return [_btn(o, "⌂ Home", "home"), _btn(o, "✕ Close", "close", style="danger")]


def _switch(app, o, key, back, page=0):
    on = _state(app)[key] == "ON"
    lock = "🔒 " if key in (app.DB.get_key(LOCKS) or []) else ""
    index = list(_defaults()).index(key)
    return _btn(o, f"{lock}{'🟢' if on else '⚪'} {_label(key)}", f"{back}t", index, page,
                style="success" if on else "default")


def view_home(app, o):
    state = _state(app)
    on = sum(v == "ON" for v in state.values())
    scenes = _scenes(app)
    active = [n for n in _scene_names(app) if _values_of(app, n) and not _diff(app, _values_of(app, n))]
    daily = sorted((s["daily"], n) for n, s in scenes.items() if s.get("daily"))
    lines = ["**P4 · SCENES**", f"**{on}/{len(state)}** Switches ON",
             f"Matching Scene: **{', '.join(active) or 'none'}**",
             f"Saved Scenes: **{len(scenes)}/{MAX_SCENES}** · Locked: **{len(app.DB.get_key(LOCKS) or [])}**"]
    if daily:
        lines += ["", "**Daily**"] + [f"⏰ `{t}` › {n}" for t, n in daily[:6]]
    pins = [k for k in app.DB.get_key(PINS) or [] if k in state]
    rows = [[_switch(app, o, k, "home") for k in pins[i:i + 2]] for i in range(0, len(pins), 2)]
    rows += [
        [_btn(o, "🎬 Scenes", "scenes"), _btn(o, "🧩 All Settings", "areas")],
        [_btn(o, "↩️ Undo", "undo"), _btn(o, "📜 History", "history")],
        [_btn(o, "⟳ Refresh", "home"), _btn(o, "✕ Close", "close", style="danger")],
    ]
    return "\n".join(lines), rows


def view_scenes(app, o):
    lines = ["**SCENES**", "Tap A Scene To Preview It.", "",
             f"Save The Current Setup: `{client.CMD}Panel4 Save <name>`"]
    buttons = [_btn(o, f"🎬 {n}", "scene", i) for i, n in enumerate(_scene_names(app))]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    free = next(f"Scene {i}" for i in range(1, MAX_SCENES + 2) if f"Scene {i}" not in _scenes(app))
    rows.append([_btn(o, f"💾 Save Current As '{free}'", "quicksave", style="success")])
    rows.append(_foot(o))
    return "\n".join(lines), rows


def view_scene(app, o, index):
    name = _scene_names(app)[index]
    changes = _diff(app, _values_of(app, name))
    saved = _scenes(app).get(name)
    lines = [f"**SCENE · {name}**", f"Daily: `{(saved or {}).get('daily') or '-'}`", "",
             f"Applying Changes **{len(changes)}** Switch(Es):"]
    lines += [f"{'▶' if v == 'ON' else '■'} {_label(k)} → {v}" for k, v in list(changes.items())[:25]]
    if len(changes) > 25:
        lines.append(f"…And {len(changes) - 25} More")
    rows = []
    if changes:
        rows.append([_btn(o, f"✓ Apply ({len(changes)})", "apply", index, style="success")])
    if saved:
        rows.append([_btn(o, "💾 Overwrite With Current", "over", index),
                     _btn(o, "🗑 Delete", "del", index, style="danger")])
    rows.append([_btn(o, "‹ Scenes", "scenes")])
    rows.append(_foot(o))
    return "\n".join(lines)[:3900], rows


def view_areas(app, o):
    state = _state(app)
    rows = [[_btn(o, f"{title} · {sum(state[k] == 'ON' for k in keys)}/{len(keys)}", "area", i)]
            for i, (title, keys) in enumerate(_areas())]
    rows.append(_foot(o))
    return "**ALL SETTINGS**\n\nPick An Area.", rows


def view_area(app, o, index, page=0):
    title, keys = _areas()[index]
    pages = max(1, (len(keys) + PER_PAGE - 1) // PER_PAGE)
    page %= pages
    shown = keys[page * PER_PAGE:(page + 1) * PER_PAGE]
    lines = [f"**{title.upper()}** · {page + 1}/{pages}", ""]
    lines += [f"• **{_label(k)}**: {_about(k)}" for k in shown]
    buttons = [_switch(app, o, k, "area", page) for k in shown]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    if pages > 1:
        rows.append([_btn(o, "◀", "area", index, page - 1), _btn(o, "▶", "area", index, page + 1)])
    rows.append([_btn(o, "All ON", "bulk", index, 1, "success"), _btn(o, "All OFF", "bulk", index, 0, "danger")])
    rows.append([_btn(o, "‹ Areas", "areas")])
    rows.append(_foot(o))
    return "\n".join(lines)[:3900], rows


def view_history(app, o):
    lines = ["**HISTORY**", ""]
    for entry in app.DB.get_key(UNDO) or []:
        stamp = datetime.fromtimestamp(entry["t"], TZ)
        lines.append(f"`{stamp:%d %b %H:%M}` {entry['why']} ({len(entry['old'])})")
    if len(lines) == 2:
        lines.append("Nothing Recorded Yet.")
    return "\n".join(lines), [[_btn(o, "↩️ Undo Last", "undo")], _foot(o)]


def _perform(app, o, action, arg, extra):
    """Return (text, rows, toast) for a button action."""
    toast = ""
    if action in ("homet", "areat"):
        key = list(_defaults())[arg]
        if key in (app.DB.get_key(LOCKS) or []):
            toast, changes = "This Setting Is Locked.", {}
        else:
            changes = {key: "OFF" if _state(app)[key] == "ON" else "ON"}
        _apply(app, changes, f"Toggle {_label(key)}")
        if action == "homet":
            return (*view_home(app, o), toast)
        area = next(i for i, (_t, keys) in enumerate(_areas()) if key in keys)
        return (*view_area(app, o, area, extra), toast)
    if action == "scenes":
        return (*view_scenes(app, o), "")
    if action == "scene":
        return (*view_scene(app, o, arg), "")
    if action == "apply":
        name = _scene_names(app)[arg]
        count = _apply(app, _diff(app, _values_of(app, name)), f"Scene {name}")
        return (*view_scene(app, o, arg), f"{count} change(s)")
    if action == "over":
        _save_scene(app, _scene_names(app)[arg])
        return (*view_scene(app, o, arg), "Saved")
    if action == "quicksave":
        name = next(f"Scene {i}" for i in range(1, MAX_SCENES + 2) if f"Scene {i}" not in _scenes(app))
        toast = f"Saved {name}" if _save_scene(app, name) else "Scene Limit Reached."
        return (*view_scenes(app, o), toast)
    if action == "del":
        scenes = _scenes(app)
        scenes.pop(_scene_names(app)[arg], None)
        app.DB.set_key(SCENES, scenes)
        return (*view_scenes(app, o), "Deleted")
    if action == "areas":
        return (*view_areas(app, o), "")
    if action == "area":
        return (*view_area(app, o, arg, extra), "")
    if action == "bulk":
        title, keys = _areas()[arg]
        value = "ON" if extra else "OFF"
        count = _apply(app, _diff(app, {k: value for k in keys}), f"{title} all {value}")
        return (*view_area(app, o, arg), f"{count} change(s)")
    if action == "undo":
        toast = _undo(app)
        return (*view_home(app, o), toast)
    if action == "history":
        return (*view_history(app, o), "")
    return (*view_home(app, o), "")


# ------------------------------------------------------------------ handlers
@client.Callback(data=r"^TP:(\d+):P4:([a-z]+):(-?\d+):(-?\d+)$")
async def panel4_callback(event):
    owner = int(event.data_match.group(1))
    action = event.data_match.group(2).decode("utf-8")
    if action == "close":
        return await event.edit(f"**֍ Panel Closed. Send {client.CMD}Panel4 To Reopen It.**")
    try:
        text, rows, toast = _perform(event.user, owner, action,
                                     int(event.data_match.group(3)), int(event.data_match.group(4)))
    except (IndexError, KeyError, StopIteration, TypeError):
        return await event.answer("This Button Is Out Of Date. Open The Panel Again.", alert=True)
    if toast:
        await event.answer(toast[:190])
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^P4$")
async def panel4_inline(event):
    text, rows = view_home(event.user, event.sender_id)
    await event.answer([event.builder.article("TNTSelf - Scenes", text=text, buttons=rows)], cache_time=0)


def _command_text(app, word, rest):
    if word == "undo":
        return _undo(app)
    if word == "save":
        name = _clean_name(rest)
        if not name:
            return "Give The Scene A Name."
        return f"Scene **{name}** Saved." if _save_scene(app, name) else "Scene Limit Reached."
    if word in ("apply", "delete", "nodaily", "daily"):
        stamp = ""
        if word == "daily":
            stamp, _, rest = rest.partition(" ")
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", stamp):
                return f"Use: `{client.CMD}Panel4 Daily 23:00 <name>`"
        name = next((n for n in _scene_names(app) if n.lower() == rest.strip().lower()), None)
        if not name:
            return "No Scene Has That Name."
        if word == "apply":
            return f"**{name}** Applied: {_apply(app, _diff(app, _values_of(app, name)), f'Scene {name}')} Change(s)."
        scenes = _scenes(app)
        if word == "delete":
            if scenes.pop(name, None) is None:
                return "Built-in Scenes Cannot Be Deleted."
            app.DB.set_key(SCENES, scenes)
            return f"Scene **{name}** Deleted."
        scene = scenes.setdefault(name, {"values": _values_of(app, name), "daily": ""})
        scene["daily"] = stamp
        app.DB.set_key(SCENES, scenes)
        return f"**{name}** Will Run Daily At `{stamp}`." if stamp else f"Daily Run Of **{name}** Removed."
    if word in ("pin", "lock"):
        found = _find(rest)
        if len(found) != 1:
            return "Matches: " + (", ".join(f"`{_label(k)}`" for k in found[:12]) or "none")
        added = _toggle_list(app, PINS if word == "pin" else LOCKS, found[0])
        return f"**{_label(found[0])}** {'' if added else 'un'}{word}{'ned' if word == 'pin' else 'ed'}."
    return f"Unknown Action. See Help For `{client.CMD}Panel4`."


@client.Command(command=r"Panel4(?:\s+(.+))?")
async def panel4(event):
    query = (event.pattern_match.group(1) or "").strip()
    if query:
        word, _, rest = query.partition(" ")
        return await event.edit(themed(_command_text(event.client, word.lower(), rest.strip())))
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "P4")
    await result[0].click(event.chat_id)
    await event.delete()


async def panel4_daily():
    now = datetime.now(TZ)
    stamp = now.strftime("%H:%M")
    for app in list(client.clients.values()):
        try:
            for name, scene in _scenes(app).items():
                if scene.get("daily") == stamp:
                    _apply(app, _diff(app, scene["values"]), f"Daily Scene {name}")
        except Exception:
            client.LOGS.warning("Panel4 daily scene failed", exc_info=True)


client.scheduler.add_job(panel4_daily, "cron", second=5, id="panel4_daily", replace_existing=True)
