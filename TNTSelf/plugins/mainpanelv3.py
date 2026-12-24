"""Panel 3: a layered control room.

Panels 1 and 2 treat every switch as an isolated cell. Panel 3 replaces that
with layers and time:

* each setting has a base value, optional daily windows and temporary
  overrides, and the effective value is shown together with its source;
* the real database keys are still written, so every other plugin keeps
  working, and changes made outside Panel 3 are adopted into the base layer;
* a 24-hour forecast lists upcoming transitions before they happen;
* the Dial composes a coherent setup from three goals (protection, presence,
  noise) and can apply it permanently or for a while;
* the Advisor detects conflicting settings and fixes them in one tap;
* a journal records what changed, when and why.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.plugins.MainPanel import (
    BASE_BOOL_DEFAULTS, CATEGORY_KEYS, MODE_INFO, STRINGS as V1,
)
from TNTSelf.functions.strings import themed

__NAME__ = "Panel3"
__INFO__ = {
    "Help": "Layered Control Room: Effective Values, Timers, Daily Windows, 24h Forecast, Dial And Advisor.",
    "Commands": {
        "{CMD}Panel3": {"Help": "Open The Layered Control Room."},
        "{CMD}Panel3Pv": {"Help": "Open It In Saved Messages."},
        "{CMD}Panel3 <setting>": {"Help": "Open The Card Of One Setting.",
                                  "Input": {"<setting>": "Name Or Part Of It"}},
        "{CMD}Panel3 <on|off> <setting> [30m|2h|1d]": {
            "Help": "Set The Base Value, Or Force It For A While With A Timer.",
            "Input": {"<setting>": "Name Or Part Of It", "[30m|2h|1d]": "Optional Duration For A Temporary Override"},
        },
        "{CMD}Panel3 set <setting> on|off": {"Help": "Set The Base Value Of A Setting.",
                                            "Input": {"<setting>": "Name Or Part Of It"}},
        "{CMD}Panel3 schedule [on|off] <HH:MM-HH:MM> <setting> [weekdays|weekend]": {
            "Help": "Add A Daily Window For A Setting.",
            "Input": {"<HH:MM-HH:MM>": "Window Start And End", "<setting>": "Name Or Part Of It",
                      "[weekdays|weekend]": "Optional Day Scope, Default Every Day"},
        },
        "{CMD}Panel3 clear <setting>": {"Help": "Remove Timers And Daily Windows Of A Setting."},
        "{CMD}Panel3 why <setting>": {"Help": "Explain Which Layer Sets A Setting And What Comes Next."},
        "{CMD}Panel3 now": {"Help": "Text Summary Of Effective State, Layers And Next Transitions."},
    },
}
client.HELP.update({__NAME__: __INFO__})

TZ = ZoneInfo("Asia/Tehran")
BASE, MIRROR, OVERRIDES, RULES, JOURNAL, DIAL, BUILD = (
    "P3_BASE", "P3_MIRROR", "P3_OVERRIDES", "P3_RULES", "P3_JOURNAL", "P3_DIAL", "P3_BUILD",
)
DURATIONS = (15, 60, 480, 1440)
WINDOWS = (
    ("Night", "23:00", "07:00"),
    ("Morning", "07:00", "12:00"),
    ("Work", "09:00", "17:00"),
    ("Evening", "18:00", "23:00"),
)
DAY_SCOPES = (
    ("Every Day", [0, 1, 2, 3, 4, 5, 6]),
    ("Weekdays", [0, 1, 2, 3, 4]),
    ("Weekend", [5, 6]),
)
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

# The Dial: three goals, each level sets a concrete group of switches.
AXES = (
    {
        "id": "protect", "name": "🛡 Protection", "levels": ("Open", "Balanced", "Strict"),
        "maps": (
            {"ANTI_SPAM": "ON", "ANTIFORWARD_MODE": "OFF", "ANTIEDIT_MODE": "OFF", "DELENEMY_MSGS": "OFF",
             "ANTISPAMPV_MODE": "OFF", "ANTISPAMPVWARN_MODE": "OFF", "LOVKPV_MODE": "OFF", "MUTEPV_MODE": "OFF"},
            {"ANTI_SPAM": "ON", "ANTIFORWARD_MODE": "ON", "ANTIEDIT_MODE": "ON", "DELENEMY_MSGS": "OFF",
             "ANTISPAMPV_MODE": "ON", "ANTISPAMPVWARN_MODE": "ON", "LOVKPV_MODE": "OFF", "MUTEPV_MODE": "OFF"},
            {"ANTI_SPAM": "ON", "ANTIFORWARD_MODE": "ON", "ANTIEDIT_MODE": "ON", "DELENEMY_MSGS": "ON",
             "ANTISPAMPV_MODE": "ON", "ANTISPAMPVWARN_MODE": "ON", "LOVKPV_MODE": "ON", "MUTEPV_MODE": "ON"},
        ),
    },
    {
        "id": "presence", "name": "👁 Presence", "levels": ("Online", "Quiet", "Stealth"),
        "maps": (
            {"ONLINE_MODE": "ON", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF", "READPV_MODE": "OFF",
             "READGP_MODE": "OFF", "READCH_MODE": "OFF"},
            {"ONLINE_MODE": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "ON", "READPV_MODE": "ON",
             "READGP_MODE": "ON", "READCH_MODE": "ON"},
            {"ONLINE_MODE": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF", "READPV_MODE": "OFF",
             "READGP_MODE": "OFF", "READCH_MODE": "OFF"},
        ),
    },
    {
        "id": "noise", "name": "🎭 Noise", "levels": ("Silent", "Balanced", "Lively"),
        "maps": (
            {"WELCOME_MODE": "OFF", "GOODBY_MODE": "OFF", "LOVE_MODE": "OFF", "REACTION_ALL": "OFF",
             "REPEAT_ALL": "OFF", "POKER_ALL": "OFF", "RMUSIC_MODE": "OFF", "ALARM_MODE": "OFF",
             "COMMENT_MODE": "OFF", "AUTOTR_MODE": "OFF"},
            {"WELCOME_MODE": "ON", "GOODBY_MODE": "ON", "LOVE_MODE": "OFF", "REACTION_ALL": "ON",
             "REPEAT_ALL": "OFF", "POKER_ALL": "OFF", "RMUSIC_MODE": "OFF", "ALARM_MODE": "OFF",
             "COMMENT_MODE": "ON", "AUTOTR_MODE": "OFF"},
            {"WELCOME_MODE": "ON", "GOODBY_MODE": "ON", "LOVE_MODE": "ON", "REACTION_ALL": "ON",
             "REPEAT_ALL": "ON", "POKER_ALL": "ON", "RMUSIC_MODE": "ON", "ALARM_MODE": "ON",
             "COMMENT_MODE": "ON", "AUTOTR_MODE": "ON"},
        ),
    },
)


# ------------------------------------------------------------------ model
def _load(app, key, kind):
    value = app.DB.get_key(key)
    return value if isinstance(value, kind) else kind()


def _defaults():
    values = dict(BASE_BOOL_DEFAULTS)
    for key in getattr(client.functions, "PVFILTERS", []):
        values.setdefault(key, "OFF")
    return values


def _keys():
    return list(_defaults())


def _label(key):
    if key.startswith("FILTERPV_"):
        return "Filter Private " + key.split("_", 1)[1].lower()
    return V1.get("mode_" + key, key)


def _about(key):
    if key.startswith("FILTERPV_"):
        return f"Private Messages Containing {key.split('_', 1)[1].lower()} Are Filtered."
    return MODE_INFO.get(key, "")


def _name_of(key):
    if key in CHOICES:
        return CHOICES[key][0]
    return _label(key)


def _get_base(app, key):
    base = _load(app, BASE, dict)
    return base.get(key, _defaults().get(key, "OFF"))


def _layers(app):
    return _load(app, BASE, dict), _load(app, OVERRIDES, dict), _load(app, RULES, list)


def _minutes_of(hhmm):
    try:
        h, m = str(hhmm).split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return -1


def _days_label(days):
    if not isinstance(days, list) or not days:
        return "Every Day"
    wanted = sorted({int(d) % 7 for d in days if isinstance(d, int) or str(d).isdigit()})
    for name, values in DAY_SCOPES:
        if wanted == values:
            return name
    return ", ".join("Mon Tue Wed Thu Fri Sat Sun".split()[d] for d in wanted)


def _rule_inside(rule, dt):
    start, end = _minutes_of(rule.get("start")), _minutes_of(rule.get("end"))
    if start < 0 or end < 0 or start == end:
        return False
    days = rule.get("days")
    days = {int(d) for d in days} if isinstance(days, list) and days else set(range(7))
    now = dt.hour * 60 + dt.minute
    day = dt.weekday()
    if start < end:
        return day in days and start <= now < end
    return (day in days and now >= start) or (((day - 1) % 7) in days and now < end)


def _effective_at(key, base, overrides, rules, now, dt):
    entry = overrides.get(key)
    if isinstance(entry, dict):
        try:
            until = float(entry.get("until", 0) or 0)
        except (TypeError, ValueError):
            until = 0
        if until > now:
            return ("ON" if entry.get("v") == "ON" else "OFF"), "override"
    for rule in reversed(rules):
        if isinstance(rule, dict) and rule.get("key") == key and _rule_inside(rule, dt):
            return ("ON" if rule.get("value", "ON") == "ON" else "OFF"), "schedule"
    return base.get(key, _defaults().get(key, "OFF")), "base"


def _ensure(app):
    if not isinstance(app.DB.get_key(BASE), dict):
        _sync(app, auto_journal=False)


def _snapshot(app, now=None):
    _ensure(app)
    now = time.time() if now is None else now
    dt = datetime.fromtimestamp(now, TZ)
    base, overrides, rules = _layers(app)
    return {key: _effective_at(key, base, overrides, rules, now, dt) for key in _defaults()}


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
    match = re.fullmatch(r"(\d{1,4})([mhd])", str(text).strip().lower())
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
    words = [w for w in str(query).lower().split() if len(w) > 2]
    return [k for k in keys if words and all(w in _about(k).lower() for w in words)]


def _ambiguous(query, found):
    if not found:
        return f"No Setting Matches `{query}`. Open `{client.CMD}Panel3` To Browse."
    return "Which One? " + ", ".join(f"`{_label(k)}`" for k in found[:12])


def _journal(app, origin, why, changes):
    entry = {
        "t": int(time.time()), "o": str(origin), "w": str(why)[:140],
        "c": [[("" if x is None else str(x)) for x in list(ch)[:3]] for ch in (changes or [])][:24],
    }
    history = _load(app, JOURNAL, list)
    history.insert(0, entry)
    app.DB.set_key(JOURNAL, history[:40])


def _sync(app, now=None, auto_journal=True):
    """Adopt outside changes, expire timers, compute the effective state and write real keys."""
    now = time.time() if now is None else now
    dt = datetime.fromtimestamp(now, TZ)
    db = app.DB
    defaults = _defaults()
    keys = list(defaults)
    raw_base = db.get_key(BASE)
    first = not isinstance(raw_base, dict)
    base = dict(raw_base) if isinstance(raw_base, dict) else {}
    mirror = _load(app, MIRROR, dict)
    overrides = _load(app, OVERRIDES, dict)
    rules = _load(app, RULES, list)
    external = []
    mirror_dirty = False
    if first:
        for key in keys:
            real = db.get_key(key)
            current = real if real in ("ON", "OFF") else defaults.get(key, "OFF")
            base[key] = current
            mirror[key] = current
        db.set_key(BASE, base)
        mirror_dirty = True
    else:
        for key in keys:
            real = db.get_key(key)
            current = real if real in ("ON", "OFF") else defaults.get(key, "OFF")
            previous = mirror.get(key, base.get(key, defaults.get(key, "OFF")))
            if current != previous:
                base[key] = current
                mirror[key] = current
                mirror_dirty = True
                external.append([key, previous, current])
        if external:
            db.set_key(BASE, base)
            if auto_journal:
                _journal(app, "sync", "Outside Change Taken Into Base", external)
    expired = []
    for key in list(overrides):
        entry = overrides[key]
        if not isinstance(entry, dict):
            overrides.pop(key, None)
            expired.append(key)
            continue
        try:
            until = float(entry.get("until", 0) or 0)
        except (TypeError, ValueError):
            until = 0
        if until <= now:
            overrides.pop(key, None)
            expired.append(key)
    if expired:
        db.set_key(OVERRIDES, overrides)
    changes, touched = [], []
    for key in keys:
        eff, source = _effective_at(key, base, overrides, rules, now, dt)
        real = db.get_key(key)
        current = real if real in ("ON", "OFF") else defaults.get(key, "OFF")
        if current != eff:
            db.set_key(key, eff)
            changes.append([key, current, eff])
            touched.append(key)
        elif real is None and eff != defaults.get(key, "OFF"):
            db.set_key(key, eff)
        if mirror.get(key) != eff:
            mirror[key] = eff
            mirror_dirty = True
    if mirror_dirty:
        db.set_key(MIRROR, mirror)
    if auto_journal and changes and not first and not external:
        why = "Temporary Override Ended" if any(k in expired for k in touched) else "Daily Window"
        _journal(app, "auto", why, changes)
    return changes


def _set_base(app, changes, why):
    _ensure(app)
    base = _load(app, BASE, dict)
    defaults = _defaults()
    diffs = []
    for key, value in changes.items():
        if key not in defaults or value not in ("ON", "OFF"):
            continue
        old = base.get(key, defaults.get(key, "OFF"))
        if old != value:
            base[key] = value
            diffs.append([key, old, value])
    if diffs:
        app.DB.set_key(BASE, base)
        _journal(app, "base", why, diffs)
    _sync(app, auto_journal=False)
    return len(diffs)


def _set_override(app, key, value, minutes, why=None):
    if key not in _defaults() or value not in ("ON", "OFF"):
        return 0
    _ensure(app)
    now = time.time()
    before = _snapshot(app, now).get(key, ("OFF", "base"))[0]
    overrides = _load(app, OVERRIDES, dict)
    overrides[key] = {"v": value, "until": int(now + max(1, minutes) * 60)}
    app.DB.set_key(OVERRIDES, overrides)
    after, _source = _effective_at(key, _load(app, BASE, dict), overrides, _load(app, RULES, list),
                                   now, datetime.fromtimestamp(now, TZ))
    _journal(app, "override", why or f"{_label(key)} {value} for {_span(minutes * 60)}", [[key, before, after]])
    _sync(app, auto_journal=False)
    return 1 if before != after else 0


def _clear_override(app, key):
    _ensure(app)
    overrides = _load(app, OVERRIDES, dict)
    if key not in overrides:
        return 0
    now = time.time()
    before = _snapshot(app, now).get(key, ("OFF", "base"))[0]
    overrides.pop(key, None)
    app.DB.set_key(OVERRIDES, overrides)
    _sync(app, auto_journal=False)
    after = _snapshot(app, now).get(key, ("OFF", "base"))[0]
    _journal(app, "override", f"Timer Cancelled For {_label(key)}", [[key, before, after]])
    return 1


def _add_rule(app, key, start, end, value, days, why=None):
    if key not in _defaults() or value not in ("ON", "OFF"):
        return False
    _ensure(app)
    if _minutes_of(start) < 0 or _minutes_of(end) < 0 or start == end:
        return False
    days = sorted({int(d) % 7 for d in (days or range(7))})
    rule = {"key": key, "start": start, "end": end, "value": value, "days": days}
    rules = _load(app, RULES, list)
    rules = [r for r in rules if r != rule]
    rules.append(rule)
    now = time.time()
    before = _snapshot(app, now).get(key, ("OFF", "base"))[0]
    app.DB.set_key(RULES, rules[-60:])
    _sync(app, auto_journal=False)
    after = _snapshot(app, now).get(key, ("OFF", "base"))[0]
    _journal(app, "schedule", why or f"Window {start}-{end} {value} for {_label(key)}", [[key, before, after]])
    return True


def _del_rule(app, index):
    _ensure(app)
    rules = _load(app, RULES, list)
    if not 0 <= index < len(rules):
        return ""
    rule = rules.pop(index)
    app.DB.set_key(RULES, rules)
    key = rule.get("key", "") if isinstance(rule, dict) else ""
    _journal(app, "schedule", f"Removed Window For {_label(key)}", [])
    _sync(app, auto_journal=False)
    return key


def _clear_rules(app, key):
    _ensure(app)
    rules = _load(app, RULES, list)
    kept = [r for r in rules if not (isinstance(r, dict) and r.get("key") == key)]
    removed = len(rules) - len(kept)
    if removed:
        app.DB.set_key(RULES, kept)
        _journal(app, "schedule", f"Cleared Windows For {_label(key)}", [])
    _sync(app, auto_journal=False)
    return removed


def _set_build(app, index, key, value=None, scope=None):
    build = _load(app, BUILD, dict)
    current = build.get(str(index))
    current = dict(current) if isinstance(current, dict) else {"v": "ON", "d": 0}
    if value is not None:
        current["v"] = "ON" if value == "ON" else "OFF"
    if scope is not None:
        current["d"] = int(scope) % len(DAY_SCOPES)
    build[str(index)] = current
    app.DB.set_key(BUILD, build)
    return current


def _get_build(app, index):
    build = _load(app, BUILD, dict)
    entry = build.get(str(index))
    if not isinstance(entry, dict):
        return {"v": "ON", "d": 0}
    return {"v": "ON" if entry.get("v", "ON") == "ON" else "OFF",
            "d": int(entry.get("d", 0) or 0) % len(DAY_SCOPES)}


def _dial_levels(app):
    raw = app.DB.get_key(DIAL)
    levels = []
    for i in range(len(AXES)):
        value = raw[i] if isinstance(raw, list) and i < len(raw) else 1
        try:
            value = int(value)
        except (TypeError, ValueError):
            value = 1
        levels.append(max(0, min(2, value)))
    return levels


def _dial_values(levels):
    values = {}
    for i, axis in enumerate(AXES):
        values.update(axis["maps"][levels[i]])
    return values


def _dial_summary(levels):
    return " · ".join(f"{axis['name'].split(' ', 1)[-1]} {axis['levels'][levels[i]]}"
                      for i, axis in enumerate(AXES))


def _apply_dial(app, mode):
    _ensure(app)
    levels = _dial_levels(app)
    values = _dial_values(levels)
    now = time.time()
    snap = _snapshot(app, now)
    if mode == "b":
        return _set_base(app, values, "Dial Applied: " + _dial_summary(levels))
    minutes = 60 if mode == "h1" else 480
    diffs = {k: v for k, v in values.items() if snap.get(k, ("OFF", ""))[0] != v}
    if not diffs:
        return 0
    overrides = _load(app, OVERRIDES, dict)
    until = int(now + minutes * 60)
    for key, value in diffs.items():
        overrides[key] = {"v": value, "until": until}
    app.DB.set_key(OVERRIDES, overrides)
    changes = [[k, snap.get(k, ("", ""))[0], v] for k, v in diffs.items()][:24]
    _journal(app, "dial", f"Dial For {_span(minutes * 60)}: " + _dial_summary(levels), changes)
    _sync(app, auto_journal=False)
    return len(diffs)


def _findings(app):
    snap = _snapshot(app)
    on = lambda key: snap.get(key, ("OFF", ""))[0] == "ON"
    found = []
    if on("READALL_MODE"):
        redundant = [k for k in ("READPV_MODE", "READGP_MODE", "READCH_MODE", "READMENTION_MODE") if on(k)]
        if redundant:
            found.append({
                "title": "'Mark All Read' Already Covers The Other Read Switches",
                "action": "Turn Off The Redundant Read Switches",
                "fix": {k: "OFF" for k in redundant},
            })
    if on("ANTISPAMPVWARN_MODE") and not on("ANTISPAMPV_MODE"):
        found.append({
            "title": "Anti-spam Warning Does Nothing While Anti-spam Private Is Off",
            "action": "Turn On Anti-spam Private",
            "fix": {"ANTISPAMPV_MODE": "ON"},
        })
    if on("AUTOEDIT_MODE") and on("SMEDIT_MODE"):
        found.append({
            "title": "Auto Edit And Smart Edit Both Rewrite Your Messages",
            "action": "Turn Off Smart Edit",
            "fix": {"SMEDIT_MODE": "OFF"},
        })
    if on("NAME_MODE") and on("RANDPROF_MODE"):
        found.append({
            "title": "Name Clock And Random Profile Both Change Your Name",
            "action": "Turn Off Random Profile",
            "fix": {"RANDPROF_MODE": "OFF"},
        })
    if on("SIMILAR_MODE") and (on("NAME_MODE") or on("BIO_MODE")):
        fix = {k: "OFF" for k in ("NAME_MODE", "BIO_MODE") if on(k)}
        found.append({
            "title": "Similar Mode Can Be Overwritten By The Name Or Bio Clock",
            "action": "Turn Off The Clock",
            "fix": fix,
        })
    if on("AUTOJOIN_MODE") and on("AUTOLEAVE_MODE"):
        found.append({
            "title": "Auto Join And Auto Leave Are Both On",
            "action": "Turn Off Auto Leave",
            "fix": {"AUTOLEAVE_MODE": "OFF"},
        })
    return found


def _apply_fix(app, changes, why):
    _ensure(app)
    now = time.time()
    before = _snapshot(app, now)
    overrides = _load(app, OVERRIDES, dict)
    for key in changes:
        overrides.pop(key, None)
    app.DB.set_key(OVERRIDES, overrides)
    base = _load(app, BASE, dict)
    for key, value in changes.items():
        if key in _defaults():
            base[key] = value
    app.DB.set_key(BASE, base)
    _sync(app, auto_journal=False)
    after = _snapshot(app, now)
    diffs = [[k, before.get(k, ("", ""))[0], after.get(k, ("", ""))[0]]
             for k in changes if before.get(k, ("", ""))[0] != after.get(k, ("", ""))[0]]
    _journal(app, "advisor", why, diffs)
    return len(diffs)


# ------------------------------------------------------------------ forecast
def _candidate_times(overrides, rules, start, end):
    times = set()
    for entry in overrides.values():
        if not isinstance(entry, dict):
            continue
        try:
            until = float(entry.get("until", 0) or 0)
        except (TypeError, ValueError):
            continue
        if start < until <= end:
            times.add(int(until))
    start_dt = datetime.fromtimestamp(start, TZ)
    span_days = int((end - start) // 86400) + 2
    for rule in rules:
        if not isinstance(rule, dict):
            continue
        s, e = _minutes_of(rule.get("start")), _minutes_of(rule.get("end"))
        if s < 0 or e < 0 or s == e:
            continue
        days = rule.get("days")
        days = [int(d) % 7 for d in days] if isinstance(days, list) and days else list(range(7))
        for offset in range(0, span_days):
            day = start_dt.date() + timedelta(days=offset)
            if day.weekday() not in days:
                continue
            sh, sm = divmod(s, 60)
            t_on = datetime(day.year, day.month, day.day, sh, sm, tzinfo=TZ).timestamp()
            if start < t_on <= end:
                times.add(int(t_on))
            end_day = day + timedelta(days=1) if e <= s else day
            eh, em = divmod(e, 60)
            t_off = datetime(end_day.year, end_day.month, end_day.day, eh, em, tzinfo=TZ).timestamp()
            if start < t_off <= end:
                times.add(int(t_off))
    return sorted(times)


def _upcoming_events(app, now, limit=None):
    base, overrides, rules = _layers(app)
    keys = _keys()
    end = now + 86400
    events = []
    for stamp in _candidate_times(overrides, rules, now, end):
        dt = datetime.fromtimestamp(stamp, TZ)
        before_dt = datetime.fromtimestamp(stamp - 1, TZ)
        for key in keys:
            before_val, before_src = _effective_at(key, base, overrides, rules, stamp - 1, before_dt)
            after_val, _after_src = _effective_at(key, base, overrides, rules, stamp, dt)
            if before_val != after_val:
                kind = "timer" if before_src == "override" else "schedule"
                events.append((stamp, key, after_val, kind))
    events.sort(key=lambda item: item[0])
    return events[:limit] if limit else events


def _event_line(stamp, key, value, kind, now):
    dt = datetime.fromtimestamp(stamp, TZ)
    today = datetime.fromtimestamp(now, TZ).date()
    when = dt.strftime("%H:%M") if dt.date() == today else "Tomorrow " + dt.strftime("%H:%M")
    icon = "⏳" if kind == "timer" else "⏰"
    tail = "Timer Ends" if kind == "timer" else "window"
    return f"{icon} `{when}` › **{_label(key)}** {value} · {tail}"


def _active_overrides(app, now):
    overrides = _load(app, OVERRIDES, dict)
    result = []
    for key, entry in overrides.items():
        if not isinstance(entry, dict):
            continue
        try:
            until = float(entry.get("until", 0) or 0)
        except (TypeError, ValueError):
            continue
        if until > now:
            result.append((key, entry, until))
    result.sort(key=lambda item: item[2])
    return result


def _bar(enabled, total, length=10):
    if total <= 0:
        return "▱" * length
    filled = max(0, min(length, round(enabled / total * length)))
    return "▰" * filled + "▱" * (length - filled)


# ------------------------------------------------------------------ views
_ALPH = "0123456789abcdefghijklmnopqrstuvwxyz"


def _b36(number):
    number = int(number)
    if number == 0:
        return "0"
    sign = "-" if number < 0 else ""
    number = abs(number)
    out = ""
    while number:
        number, rest = divmod(number, 36)
        out = _ALPH[rest] + out
    return sign + out


def _ub36(text):
    text = str(text or "")
    sign = -1 if text.startswith("-") else 1
    body = text[1:] if sign < 0 else text
    if not body or any(ch not in _ALPH for ch in body):
        return 0
    try:
        return sign * int(body, 36)
    except ValueError:
        return 0


def _int(text, default=0):
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


def _btn(o, c, label, action, *args, style="primary"):
    data = f"TP:{o}:P3:{_b36(c)}:{action}"
    for arg in args:
        data += f":{arg}"
    return Button.inline(label, data=data, style=style)


def _grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def _foot(o, c, *middle):
    rows = list(middle)
    rows.append([_btn(o, c, "⌂ Home", "home"), _btn(o, c, "✕ Close", "close", style="danger")])
    return rows


def _areas():
    defaults = _defaults()
    seen = set()
    areas = []
    for key, (_icon, members) in CATEGORY_KEYS.items():
        title = V1.get("category_" + key, key.replace("_", " ").title())
        keys = [k for k in members if k in defaults and k not in seen]
        seen.update(keys)
        if keys:
            areas.append((title, keys))
    extras = [k for k in defaults if k not in seen and not k.startswith("FILTERPV_")]
    if extras:
        areas.append(("Actions & More", extras))
    filters = [k for k in defaults if k.startswith("FILTERPV_")]
    if filters:
        areas.append(("Private Filters", filters))
    return areas


def _area_of(key):
    for i, (_title, keys) in enumerate(_areas()):
        if key in keys:
            return i
    return 0


def _source_line(key, source, overrides, rules, now):
    if source == "override":
        entry = overrides.get(key, {}) if isinstance(overrides, dict) else {}
        until = _int(entry.get("until"), int(now))
        return f"⏳ Timer Until {datetime.fromtimestamp(until, TZ):%H:%M}"
    if source == "schedule":
        dt = datetime.fromtimestamp(now, TZ)
        for rule in reversed(rules):
            if isinstance(rule, dict) and rule.get("key") == key and _rule_inside(rule, dt):
                return f"⏰ Window {rule.get('start')}–{rule.get('end')} ({_days_label(rule.get('days'))})"
        return "⏰ Daily Window"
    return "⚙️ Base Layer"


def view_home(app, o, c):
    now = time.time()
    snap = _snapshot(app, now)
    keys = _keys()
    active = [k for k in keys if snap.get(k, ("OFF", ""))[0] == "ON"]
    total = len(keys)
    rules = _load(app, RULES, list)
    active_ovr = _active_overrides(app, now)
    levels = _dial_levels(app)
    findings = _findings(app)
    percent = round(len(active) / total * 100) if total else 0
    lines = [
        "**P3 · LAYERED CONTROL**",
        f"`{datetime.fromtimestamp(now, TZ):%H:%M}` · Tehran · **{len(active)}/{total}** Effective ON",
        f"{_bar(len(active), total)}  {percent}%",
        "",
        f"Layers: **{len(active_ovr)}** Timer(s) · **{len(rules)}** Window(s) · **{len(findings)}** Finding(s)",
        "Dial: " + _dial_summary(levels),
    ]
    if active_ovr:
        lines += ["", "**Timers Running**"]
        for key, entry, until in active_ovr[:5]:
            lines.append(f"**֍ {_label(key)}** → {entry.get('v')} · {_span(until - now)} Left")
    events = _upcoming_events(app, now, 3)
    if events:
        lines += ["", "**Next Up**"] + [_event_line(t, k, v, kind, now) for t, k, v, kind in events]
    if findings:
        lines += ["", "**Needs Attention**"] + [f"⚠️ {f['title']}" for f in findings[:2]]
    lines += ["", "Pick A Layer To Work With, Or Search For Any Setting."]
    rows = [
        [_btn(o, c, "🎚 Dial", "dial"), _btn(o, c, "🕒 Forecast", "fcst")],
        [_btn(o, c, "⚙️ Settings", "cats"), _btn(o, c, "🧩 Active Now", "now")],
        [_btn(o, c, "💬 This Chat", "chat"), _btn(o, c, "🛠 Styles", "sty")],
        [_btn(o, c, f"🧭 Advisor · {len(findings)}", "adv", style="success" if findings else "primary"),
         _btn(o, c, "📜 Journal", "jrn")],
        [Button.switch_inline("🔎 Find A Setting", query=f"P3F #{_b36(c)} ", same_peer=True)],
        [_btn(o, c, "⟳ Refresh", "home"), _btn(o, c, "✕ Close", "close", style="danger")],
    ]
    return "\n".join(lines)[:3900], rows


def view_now(app, o, c):
    now = time.time()
    snap = _snapshot(app, now)
    keys = _keys()
    lines = ["**ACTIVE NOW**", f"`{datetime.fromtimestamp(now, TZ):%H:%M}` · Effective State And Its Source", ""]
    rows = []
    any_on = False
    for title, members in _areas():
        active = [k for k in members if snap.get(k, ("OFF", ""))[0] == "ON"]
        if not active:
            continue
        any_on = True
        lines.append(f"**{title}**")
        for key in active:
            _value, source = snap.get(key, ("OFF", "base"))
            tag = "⏳" if source == "override" else ("⏰" if source == "schedule" else "⚙️")
            lines.append(f"• {tag} {_label(key)}")
            rows.append(_btn(o, c, f"🟢 {_label(key)}", "card", keys.index(key), style="success"))
    if not any_on:
        lines.append("Nothing Is On.")
    lines.append("\nTap A Setting To Open Its Card And See Which Layer Sets It.")
    return "\n".join(lines)[:3900], _grid(rows) + _foot(o, c)


def view_cats(app, o, c):
    now = time.time()
    snap = _snapshot(app, now)
    lines = ["**SETTINGS**", "Open An Area To See Effective States And Open A Setting Card.", ""]
    rows = []
    for i, (title, members) in enumerate(_areas()):
        on = sum(1 for k in members if snap.get(k, ("OFF", ""))[0] == "ON")
        lines.append(f"**{title}**: {on}/{len(members)} On")
        rows.append(_btn(o, c, f"{title} · {on}/{len(members)}", "cat", i))
    rows = _grid(rows)
    rows.append([_btn(o, c, "🛠 Styles (Font, Edit, Actions)", "sty")])
    rows += _foot(o, c)
    return "\n".join(lines)[:3900], rows


def view_cat(app, o, c, index):
    areas = _areas()
    if not 0 <= index < len(areas):
        raise IndexError(index)
    title, members = areas[index]
    now = time.time()
    snap = _snapshot(app, now)
    keys = _keys()
    lines = [f"**{title.upper()}**", ""]
    for key in members:
        value, source = snap.get(key, ("OFF", "base"))
        tag = "⏳" if source == "override" else ("⏰" if source == "schedule" else "⚙️")
        lines.append(f"{'🟢' if value == 'ON' else '⚪'} {_label(key)} · {tag}")
    lines += ["", "Open A Setting To Change Its Base, Timer Or Window."]
    rows = _grid([_btn(o, c, f"{'🟢' if snap.get(k, ('OFF', ''))[0] == 'ON' else '⚪'} {_label(k)}",
                           "card", keys.index(k),
                           style="success" if snap.get(k, ("OFF", ""))[0] == "ON" else "default")
                  for k in members])
    rows.append([_btn(o, c, "‹ Settings", "cats"), _btn(o, c, "⌂ Home", "home")])
    rows.append([_btn(o, c, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_card(app, o, c, index):
    keys = _keys()
    if not 0 <= index < len(keys):
        raise IndexError(index)
    key = keys[index]
    now = time.time()
    snap = _snapshot(app, now)
    value, source = snap.get(key, ("OFF", "base"))
    overrides = _load(app, OVERRIDES, dict)
    rules = _load(app, RULES, list)
    base = _get_base(app, key)
    own_rules = [r for r in rules if isinstance(r, dict) and r.get("key") == key]
    lines = [
        f"**{_label(key).upper()}**",
        f"Effective: **{'🟢 ON' if value == 'ON' else '⚪ OFF'}** · {_source_line(key, source, overrides, rules, now)}",
        f"Base Layer: **{base}**",
    ]
    about = _about(key)
    if about:
        lines += ["", about]
    entry = overrides.get(key) if isinstance(overrides, dict) else None
    timer_until = _int(entry.get("until"), 0) if isinstance(entry, dict) else 0
    if timer_until > now:
        lines += ["", f"**֍ Timer:** Forces **{entry.get('v')}**, Returns To Lower Layers In {_span(timer_until - now)}"]
    if own_rules:
        lines += ["", "**Daily Windows**"]
        for rule in own_rules:
            lines.append(f"• {rule.get('start')}–{rule.get('end')} → {rule.get('value')} ({_days_label(rule.get('days'))})")
    last = next((h for h in _load(app, JOURNAL, list)
                 if isinstance(h, dict) and any(isinstance(ch, list) and ch and ch[0] == key for ch in (h.get("c") or []))), None)
    if last:
        lines.append(f"\nLast Change: {datetime.fromtimestamp(_int(last.get('t')), TZ):%d %b %H:%M} · {last.get('w', '')}")
    lines += ["", f"Quick Command: `{client.CMD}Panel3 {'off' if base == 'ON' else 'on'} {_label(key).lower()}`"]
    rows = []
    target = "OFF" if base == "ON" else "ON"
    rows.append([_btn(o, c, f"⚙️ Base: {base} → Tap For {target}", "base", index, "F" if target == "OFF" else "O",
                      style="danger" if target == "OFF" else "success")])
    force = "OFF" if value == "ON" else "ON"
    word = "Pause" if force == "OFF" else "Start"
    codes = "F" if force == "OFF" else "O"
    dur_buttons = [_btn(o, c, f"⏳ {word} {_span(m * 60)}", "ovr", index, codes, i) for i, m in enumerate(DURATIONS)]
    rows.append(dur_buttons[:2])
    rows.append(dur_buttons[2:])
    if timer_until > now:
        rows.append([_btn(o, c, "✖ Cancel Timer (Keep Lower Layers)", "unovr", index, style="danger")])
    rows.append([_btn(o, c, f"⏰ Schedule ({len(own_rules)})", "sched", index)])
    if own_rules:
        rows.append([_btn(o, c, "🗑 Clear Its Windows", "shclr", index, style="danger")])
    area_idx = _area_of(key)
    rows.append([_btn(o, c, f"‹ {_areas()[area_idx][0]}", "cat", area_idx), _btn(o, c, "⌂ Home", "home")])
    rows.append([_btn(o, c, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_sched(app, o, c, index):
    keys = _keys()
    if not 0 <= index < len(keys):
        raise IndexError(index)
    key = keys[index]
    build = _get_build(app, index)
    value, scope = build["v"], build["d"]
    rules = _load(app, RULES, list)
    own = [(i, r) for i, r in enumerate(rules) if isinstance(r, dict) and r.get("key") == key]
    lines = [
        f"**SCHEDULE · {_label(key).upper()}**",
        f"Adding A Window That Keeps It **{value}** — {DAY_SCOPES[scope][0].lower()}.",
        "A Window Only Speaks While Active; Outside It The Lower Layers Apply.",
        "",
    ]
    if own:
        lines.append("**Existing Windows**")
        for _i, rule in own:
            lines.append(f"• {rule.get('start')}–{rule.get('end')} → {rule.get('value')} ({_days_label(rule.get('days'))})")
    else:
        lines.append("No Windows For This Setting Yet.")
    lines += ["", f"Custom: `{client.CMD}Panel3 Schedule {value.lower()} 01:00-08:30 {_label(key).lower()}`"]
    rows = [
        [_btn(o, c, f"During Window: {value}", "shv", index, style="success" if value == "ON" else "danger")],
        [_btn(o, c, f"Days: {DAY_SCOPES[scope][0]}", "shd", index, style="success")],
    ]
    window_buttons = [_btn(o, c, f"＋ {name} {start}–{end}", "shw", index, wi)
                      for wi, (name, start, end) in enumerate(WINDOWS)]
    rows += _grid(window_buttons, 2)
    for rule_index, rule in own:
        rows.append([_btn(o, c, f"✕ {rule.get('start')}–{rule.get('end')} {rule.get('value')}",
                           "shdel", index, rule_index, style="danger")])
    rows.append([_btn(o, c, "‹ Back To Setting", "card", index), _btn(o, c, "⌂ Home", "home")])
    rows.append([_btn(o, c, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_dial(app, o, c):
    now = time.time()
    levels = _dial_levels(app)
    values = _dial_values(levels)
    snap = _snapshot(app, now)
    diffs = [(k, v) for k, v in values.items() if snap.get(k, ("OFF", ""))[0] != v]
    base = _load(app, BASE, dict)
    base_diffs = sum(1 for k, v in values.items() if base.get(k, _defaults().get(k, "OFF")) != v)
    lines = ["**DIAL**", "Three Goals, One Coherent Setup. Pick A Level For Each Axis, Then Apply.", ""]
    for i, axis in enumerate(AXES):
        lines.append(f"{axis['name']}: **{axis['levels'][levels[i]]}**")
    lines += ["", f"Preview Against Current State: **{len(diffs)}** Change(s) · Base Would Change **{base_diffs}**"]
    if diffs:
        lines += [f"{'▶ Start' if v == 'ON' else '■ Stop'} {_label(k)}" for k, v in diffs[:16]]
        if len(diffs) > 16:
            lines.append(f"…And {len(diffs) - 16} More")
    elif not base_diffs:
        lines.append("The Effective State Already Matches This Composition.")
    rows = []
    for i, axis in enumerate(AXES):
        row = []
        for level, name in enumerate(axis["levels"]):
            active = level == levels[i]
            row.append(_btn(o, c, ("● " if active else "") + name, "dset", i, level,
                            style="success" if active else "default"))
        rows.append(row)
    if base_diffs:
        rows.append([_btn(o, c, f"✓ Apply As Base ({base_diffs})", "dgo", "b", style="success")])
    if diffs:
        rows.append([_btn(o, c, "⏳ Apply For 1h", "dgo", "h1"), _btn(o, c, "⏳ Apply For 8h", "dgo", "h8")])
    rows += _foot(o, c)
    return "\n".join(lines)[:3900], rows


def view_forecast(app, o, c):
    now = time.time()
    _snapshot(app, now)
    rules = _load(app, RULES, list)
    events = _upcoming_events(app, now)
    lines = ["**FORECAST · NEXT 24 HOURS**",
             f"Now `{datetime.fromtimestamp(now, TZ):%H:%M}` · Time Zone {TZ.key}", ""]
    active_ovr = _active_overrides(app, now)
    if active_ovr:
        lines.append("**Countdowns**")
        for key, entry, until in active_ovr[:8]:
            lines.append(f"⏳ {_label(key)} → {entry.get('v')} · {_span(until - now)} Left")
        lines.append("")
    if rules:
        lines.append(f"**֍ Daily Windows:** {len(rules)}")
        for rule in rules[:8]:
            lines.append(f"• {rule.get('start')}–{rule.get('end')} {rule.get('value')} · "
                         f"{_label(rule.get('key'))} ({_days_label(rule.get('days'))})")
        if len(rules) > 8:
            lines.append(f"…And {len(rules) - 8} More")
        lines.append("")
    if events:
        lines.append("**Upcoming Transitions**")
        for stamp, key, value, kind in events[:24]:
            lines.append(_event_line(stamp, key, value, kind, now))
        if len(events) > 24:
            lines.append(f"…And {len(events) - 24} More")
    else:
        lines.append("No Automatic Transitions In The Next 24 Hours.")
    rows = [[_btn(o, c, "⟳ Refresh", "fcst"), _btn(o, c, "🎚 Dial", "dial")]]
    rows += _foot(o, c)
    return "\n".join(lines)[:3900], rows


def view_advisor(app, o, c):
    findings = _findings(app)
    lines = ["**ADVISOR**", "Conflicts And Redundant Switches Found In The Effective State.", ""]
    rows = []
    if not findings:
        lines.append("No Conflicts Found. Every Layer Is Consistent.")
    for i, finding in enumerate(findings):
        lines.append(f"**{i + 1}.** {finding['title']}")
        changes = ", ".join(f"{_label(k)} → {v}" for k, v in finding["fix"].items())
        lines.append(f"   Fix: {changes}")
        rows.append([_btn(o, c, f"🔧 {finding['action']} (#{i + 1})", "fix", i, style="success")])
    if len(findings) > 1:
        rows.append([_btn(o, c, f"🔧 Fix All ({len(findings)})", "fixall", style="success")])
    rows += _foot(o, c)
    return "\n".join(lines)[:3900], rows


def _origin_icon(origin):
    return {"base": "⚙️", "override": "⏳", "schedule": "⏰", "dial": "🎚", "advisor": "🧭",
            "sync": "🔄", "chat": "💬", "auto": "🔁"}.get(str(origin), "•")


def view_journal(app, o, c):
    history = _load(app, JOURNAL, list)
    lines = ["**JOURNAL**", "Latest Layer Activity, Newest First.", ""]
    if not history:
        lines.append("Nothing Recorded Yet.")
    for i, entry in enumerate(history[:12], 1):
        if not isinstance(entry, dict):
            continue
        stamp = datetime.fromtimestamp(_int(entry.get("t")), TZ)
        lines.append(f"**{i}.** `{stamp:%d %b %H:%M}` {_origin_icon(entry.get('o'))} {entry.get('w', '')}")
        changes = entry.get("c") or []
        for change in changes[:4]:
            if isinstance(change, list) and len(change) >= 3:
                lines.append(f"      {_name_of(change[0])}: {change[1] or '-'} → {change[2] or '-'}")
        if len(changes) > 4:
            lines.append(f"      …And {len(changes) - 4} More")
    rows = [[_btn(o, c, "⟳ Refresh", "jrn")]]
    rows += _foot(o, c)
    return "\n".join(lines)[:3900], rows


def view_chat(app, o, c):
    if not c:
        return "**THIS CHAT**\n\nSend The Command Inside The Chat You Want To Configure.", _foot(o, c)
    lines = ["**THIS CHAT**", f"`{c}`", ""]
    rows = []
    for i, (key, label) in enumerate(PER_CHAT):
        chats = [int(x) for x in _load(app, key, list) if str(x).lstrip("-").isdigit()]
        listed = c in chats
        active = (not listed) if key == "SELFCHATS" else listed
        lines.append(f"{'🟢' if active else '⚪'} {label}")
        rows.append(_btn(o, c, f"{'🟢' if active else '⚪'} {label}", "chg", i,
                         style="success" if active else "default"))
    rows = _grid(rows)
    rows += _foot(o, c)
    return "\n".join(lines), rows


def _toggle_chat(app, chat, index):
    key, label = PER_CHAT[index]
    chats = [int(x) for x in _load(app, key, list) if str(x).lstrip("-").isdigit()]
    if chat in chats:
        chats = [x for x in chats if x != chat]
        listed = False
    else:
        chats.append(chat)
        listed = True
    app.DB.set_key(key, chats)
    active = (not listed) if key == "SELFCHATS" else listed
    _journal(app, "chat", f"{label}: {'ON' if active else 'OFF'} In Chat {chat}", [])
    return active


def _options(key):
    f = client.functions
    if key == "TIME_FONT":
        now = datetime.now(TZ).strftime("%H:%M")
        return [("random", "Random"), ("random2", "Mixed")] + [
            (str(n), f.create_font(now, n)) for n in getattr(f, "FONTS", {})]
    if key == "EDIT_MODE":
        return [("", "Off")] + [(name, name) for name in getattr(f, "EDITS", {})]
    if key == "ACTION_TYPE":
        return [(a, a.replace("record-", "rec ").title()) for a in getattr(f, "ACTIONS", [])]
    return [("Mute", "Mute"), ("Block", "Block")]


def _choice(app, key):
    value = app.DB.get_key(key)
    if value is None or value == "":
        return CHOICES[key][1]
    return value


def view_styles(app, o, c):
    lines = ["**STYLES**", "Direct Choices That Are Not On/Off Switches.", ""]
    rows = []
    for i, key in enumerate(CHOICE_KEYS):
        title = CHOICES[key][0]
        current = _choice(app, key)
        shown = dict(_options(key)).get(str(current), str(current)) or "Off"
        lines.append(f"**֍ {title}:** {shown}")
        rows.append(_btn(o, c, f"{title} · {shown}"[:60], "styl", i))
    rows = _grid(rows)
    rows += _foot(o, c)
    return "\n".join(lines), rows


def view_style(app, o, c, index):
    key = CHOICE_KEYS[index]
    current = str(_choice(app, key))
    options = _options(key)
    buttons = []
    for n, (value, label) in enumerate(options):
        active = str(value) == current
        buttons.append(_btn(o, c, ("● " if active else "") + str(label)[:40], "styp", index, n,
                            style="success" if active else "default"))
    lines = [f"**{CHOICES[key][0].upper()}**", "", MODE_INFO.get(key, ""), "",
             f"Current: **{dict(options).get(current, current) or 'Off'}**"]
    rows = _grid(buttons, 3 if key != "TIME_FONT" else 4)
    rows.append([_btn(o, c, "‹ Styles", "sty"), _btn(o, c, "⌂ Home", "home")])
    rows.append([_btn(o, c, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


# ------------------------------------------------------------------ callbacks
def _perform(app, c, action, args):
    """Run a button action and return (view function, view args, toast)."""
    keys = _keys()
    a = [_int(x) for x in args]
    if action == "home":
        return view_home, (), ""
    if action == "card":
        return view_card, (a[0],), ""
    if action == "base":
        index, code = a[0], args[1]
        value = "ON" if code == "O" else "OFF"
        _set_base(app, {keys[index]: value}, f"Base Changed To {value} From Card")
        return view_card, (index,), f"Base: {value}"
    if action == "ovr":
        index, code, dur = a[0], args[1], a[2]
        value = "ON" if code == "O" else "OFF"
        minutes = DURATIONS[dur]
        _set_override(app, keys[index], value, minutes)
        return view_card, (index,), f"Forced {value} for {_span(minutes * 60)}"
    if action == "unovr":
        index = a[0]
        _clear_override(app, keys[index])
        return view_card, (index,), "Timer Cancelled"
    if action == "sched":
        return view_sched, (a[0],), ""
    if action == "shv":
        index = a[0]
        current = _get_build(app, index)["v"]
        _set_build(app, index, keys[index], value="OFF" if current == "ON" else "ON")
        return view_sched, (index,), ""
    if action == "shd":
        index = a[0]
        scope = (_get_build(app, index)["d"] + 1) % len(DAY_SCOPES)
        _set_build(app, index, keys[index], scope=scope)
        return view_sched, (index,), DAY_SCOPES[scope][0]
    if action == "shw":
        index, wi = a[0], a[1]
        name, start, end = WINDOWS[wi]
        build = _get_build(app, index)
        _add_rule(app, keys[index], start, end, build["v"], DAY_SCOPES[build["d"]][1],
                  why=f"Window {name} {start}-{end} {build['v']} for {_label(keys[index])}")
        return view_sched, (index,), f"Added {start}–{end}"
    if action == "shdel":
        index, rule_index = a[0], a[1]
        _del_rule(app, rule_index)
        return view_sched, (index,), "Window Removed"
    if action == "shclr":
        index = a[0]
        removed = _clear_rules(app, keys[index])
        return view_card, (index,), f"{removed} Window(s) Cleared"
    if action == "dial":
        return view_dial, (), ""
    if action == "dset":
        axis, level = a[0], a[1]
        if not (0 <= axis < len(AXES)) or not (0 <= level < 3):
            raise ValueError("dial")
        levels = _dial_levels(app)
        levels[axis] = level
        app.DB.set_key(DIAL, levels)
        return view_dial, (), AXES[axis]["levels"][level]
    if action == "dgo":
        mode = args[0]
        if mode not in ("b", "h1", "h8"):
            raise ValueError("Dial Mode")
        count = _apply_dial(app, mode)
        return view_dial, (), f"{count} change(s)"
    if action == "fcst":
        return view_forecast, (), ""
    if action == "adv":
        return view_advisor, (), ""
    if action == "fix":
        findings = _findings(app)
        chosen = findings[a[0]]
        count = _apply_fix(app, dict(chosen["fix"]), chosen["title"])
        return view_advisor, (), f"{count} Change(s) Fixed"
    if action == "fixall":
        findings = _findings(app)
        merged = {}
        for finding in findings:
            merged.update(finding["fix"])
        count = _apply_fix(app, merged, "Advisor Fixed All Findings") if merged else 0
        return view_advisor, (), f"{count} Change(s) Fixed"
    if action == "jrn":
        return view_journal, (), ""
    if action == "cats":
        return view_cats, (), ""
    if action == "cat":
        return view_cat, (a[0],), ""
    if action == "now":
        return view_now, (), ""
    if action == "chat":
        return view_chat, (), ""
    if action == "chg":
        i = a[0]
        active = _toggle_chat(app, c, i)
        return view_chat, (), f"{PER_CHAT[i][1]}: {'ON' if active else 'OFF'}"
    if action == "sty":
        return view_styles, (), ""
    if action == "styl":
        return view_style, (a[0],), ""
    if action == "styp":
        index, option = a[0], a[1]
        key = CHOICE_KEYS[index]
        value = _options(key)[option][0]
        app.DB.set_key(key, value)
        _journal(app, "base", f"{CHOICES[key][0]} Set To {value or 'Off'}", [[key, "", str(value)]])
        return view_style, (index,), "Saved"
    return view_home, (), ""


@client.Callback(data=r"^TP:(\d+):P3:(-?[0-9a-z]+):([a-z]+)((?::[A-Za-z0-9_-]+)*)$")
async def panel3_callback(event):
    owner = int(event.data_match.group(1))
    chat = _ub36(event.data_match.group(2))
    action = str(event.data_match.group(3))
    args = [x for x in str(event.data_match.group(4)).split(":") if x]
    if action == "close":
        return await event.edit(f"**֍ Control Room Closed. Send {client.CMD}Panel3 To Reopen It.**")
    app = event.user
    try:
        view, params, toast = _perform(app, chat, action, args)
        text, rows = view(app, owner, chat, *params)
    except (IndexError, ValueError, TypeError, KeyError):
        return await event.answer("This Button Is Out Of Date. Open The Panel Again.", alert=True)
    if toast:
        await event.answer(toast)
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^P3:(-?[0-9a-z]+):(-?\d+)$")
async def panel3_inline(event):
    chat = _ub36(event.pattern_match.group(1))
    index = int(event.pattern_match.group(2))
    app, owner = event.user, event.sender_id
    _sync(app, auto_journal=True)
    if 0 <= index < len(_keys()):
        text, rows = view_card(app, owner, chat, index)
    else:
        text, rows = view_home(app, owner, chat)
    await event.answer([event.builder.article("Layered Control Room", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern=r"^P3F(?:\s+(.*))?$")
async def panel3_search(event):
    raw = (event.pattern_match.group(1) or "").strip()
    chat = 0
    if raw.startswith("#"):
        token, _, rest = raw[1:].partition(" ")
        chat = _ub36(token)
        raw = rest.strip()
    app, owner = event.user, event.sender_id
    _sync(app, auto_journal=False)
    keys = _keys()
    snap = _snapshot(app)
    if raw:
        matches = _find(raw)
    else:
        matches = sorted(keys, key=lambda k: snap.get(k, ("OFF", ""))[0] != "ON")
    results = []
    for key in matches[:25]:
        index = keys.index(key)
        text, rows = view_card(app, owner, chat, index)
        on = snap.get(key, ("OFF", ""))[0] == "ON"
        results.append(event.builder.article(
            f"{'🟢' if on else '⚪'} {_label(key)}", text=text, buttons=rows, description=_about(key)[:90]))
    if not results:
        text, rows = view_home(app, owner, chat)
        results.append(event.builder.article("No Setting Matches", text=text, buttons=rows))
    await event.answer(results, cache_time=0)


# ------------------------------------------------------------------ command
def _base_reply(app, key, state):
    _set_base(app, {key: state}, f"Set {_label(key)} {state} From Command")
    value, source = _snapshot(app).get(key, ("OFF", "base"))
    if source != "base" and value != state:
        return f"Base Of **{_label(key)}** Is Now **{state}**, But Its {source} Layer Keeps It **{value}** Right Now."
    return f"**{_label(key)}** Base Is Now **{state}**."


def _why_text(app, key):
    now = time.time()
    snap = _snapshot(app, now)
    value, source = snap.get(key, ("OFF", "base"))
    overrides = _load(app, OVERRIDES, dict)
    rules = _load(app, RULES, list)
    lines = [
        f"**WHY · {_label(key)}**",
        f"Effective **{value}** Because Of {_source_line(key, source, overrides, rules, now)}.",
        f"Base Layer Is **{_get_base(app, key)}**.",
    ]
    own = [r for r in rules if isinstance(r, dict) and r.get("key") == key]
    if own:
        lines.append("Windows: " + ", ".join(
            f"{r.get('start')}–{r.get('end')}→{r.get('value')} ({_days_label(r.get('days'))})" for r in own))
    events = [e for e in _upcoming_events(app, now) if e[1] == key][:2]
    if events:
        lines.append("Next: " + "; ".join(f"{datetime.fromtimestamp(t, TZ):%H:%M} → {v}" for t, _k, v, _kind in events))
    return "\n".join(lines)


def _command_text(app, query):
    """Handle the text form of the panel. Returns a reply, or None to open the UI."""
    word, _, rest = query.partition(" ")
    word, rest = word.lower(), rest.strip()
    if word in ("on", "off") and rest:
        state = word.upper()
        name, _, tail = rest.rpartition(" ")
        minutes = _minutes(tail) if name else 0
        if minutes:
            found = _find(name)
            if len(found) != 1:
                return _ambiguous(name, found)
            key = found[0]
            _set_override(app, key, state, minutes)
            return f"**{_label(key)}** Is Forced **{state}** For {_span(minutes * 60)}."
        found = _find(rest)
        if len(found) != 1:
            return _ambiguous(rest, found)
        return _base_reply(app, found[0], state)
    if word == "set" and rest:
        name, _, state = rest.rpartition(" ")
        state = state.upper()
        if not name or state not in ("ON", "OFF"):
            return f"Use: `{client.CMD}Panel3 Set <setting> On|Off`"
        found = _find(name)
        if len(found) != 1:
            return _ambiguous(name, found)
        return _base_reply(app, found[0], state)
    if word in ("window", "schedule") and rest:
        match = re.fullmatch(
            r"(?:(on|off)\s+)?([01]?\d|2[0-3]):([0-5]\d)\s*-\s*([01]?\d|2[0-3]):([0-5]\d)\s+(.+)",
            rest, re.IGNORECASE)
        if not match:
            return f"Use: `{client.CMD}Panel3 Schedule 23:00-07:00 <setting>`"
        value = (match.group(1) or "on").upper()
        start = f"{int(match.group(2)):02d}:{match.group(3)}"
        end = f"{int(match.group(4)):02d}:{match.group(5)}"
        if start == end:
            return "Start And End Must Differ."
        tail = match.group(6).strip()
        scope, name = 0, tail
        parts = tail.rsplit(" ", 1)
        scopes = {"weekdays": 1, "weekday": 1, "weekend": 2, "every": 0, "daily": 0, "all": 0}
        if len(parts) == 2 and parts[1].lower() in scopes:
            scope, name = scopes[parts[1].lower()], parts[0].strip()
        found = _find(name)
        if len(found) != 1:
            return _ambiguous(name, found)
        key = found[0]
        if not _add_rule(app, key, start, end, value, DAY_SCOPES[scope][1]):
            return "Could not add that window."
        return (f"**{_label(key)}** Will Be **{value}** {DAY_SCOPES[scope][0].lower()} "
                f"From **{start}** To **{end}**.")
    if word == "clear" and rest:
        found = _find(rest)
        if len(found) != 1:
            return _ambiguous(rest, found)
        key = found[0]
        timers = _clear_override(app, key)
        windows = _clear_rules(app, key)
        return f"Cleared **{timers}** Timer(s) And **{windows}** Window(s) For **{_label(key)}**."
    if word == "why" and rest:
        found = _find(rest)
        if len(found) != 1:
            return _ambiguous(rest, found)
        return _why_text(app, found[0])
    if word == "now":
        return view_home(app, app.me.id, 0)[0]
    return None


@client.Command(command=r"Panel3(?:\s+(.+))?")
async def panel3(event):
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
        result = await app.inline_query(client.bot.me.username, f"P3:{_b36(event.chat_id)}:{index}")
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        _sync(app, auto_journal=False)
        if index >= 0:
            text = view_card(app, app.me.id, event.chat_id, index)[0]
        else:
            text = view_home(app, app.me.id, event.chat_id)[0]
        await event.edit(f"**֍ {text}**\n\n⚠️ Buttons Unavailable: {str(exc)[:120]}")


@client.Command(command=r"Panel3Pv")
async def panel3_pv(event):
    app = event.client
    target = app.me.id
    await event.edit(client.STRINGS["wait"])
    try:
        result = await app.inline_query(client.bot.me.username, f"P3:{_b36(target)}:-1")
        await result[0].click(target)
        await event.delete()
    except Exception as exc:
        text = view_home(app, app.me.id, target)[0]
        await event.edit(f"**֍ {text}**\n\n⚠️ Buttons Unavailable: {str(exc)[:120]}")


# ------------------------------------------------------------------ scheduler
async def panel3_tick():
    for uid, app in list(client.clients.items()):
        try:
            _sync(app, auto_journal=True)
        except Exception:
            client.LOGS.warning("Panel3 tick failed for %s", uid, exc_info=True)


client.scheduler.add_job(panel3_tick, "interval", seconds=30, id="panel3_tick", replace_existing=True)
