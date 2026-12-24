"""Manage 2: the People Console.

Manage 1 is a single-person card with two tabs of toggles. Manage 2 turns
people management into a small CRM cockpit:

* a dashboard with list counts, a local health score and recent people;
* a dossier per person with memberships, tags, note, timeline and quick
  membership / tag toggles;
* a tag system stored beside the real lists, with a tag cloud and filters;
* bulk operations that move or remove several selected users at once;
* an audit that finds conflicting memberships, orphan notes and orphan tags;
* local search across IDs, tags and notes;
* a timeline journal of list and tag changes per person.

All data stays compatible with the existing plugins: WHITE_LIST, BLACK_LIST,
LOVE_LIST, ECHO_USERS and MUTEPV_USERS keep their real shapes and USER_NOTES
keeps its dict of str(userid) -> text. New data lives in MANAGE2_* keys.
"""
from __future__ import annotations

import re
import secrets
import time
from collections import Counter, OrderedDict

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Manage2"
__INFO__ = {
    "Help": "People Console: A Cockpit For Lists, Tags, Notes, Timelines, Bulk Cleanup And Audits.",
    "Commands": {
        "{CMD}Manage2": {"Help": "Open The People Console Dashboard."},
        "{CMD}Manage2 <id|@username>": {
            "Help": "Open One Person's Dossier Directly.",
            "Input": {"<id|@username>": "User ID Or Username"},
        },
        "{CMD}Manage2 tag <target> <tags>": {
            "Help": "Set Or Change Tags For A User, e.g. Tag @user +Vip -warn Or Tag 123 Vip,Warn.",
            "Input": {"<target>": "Reply Target, User ID Or @username", "<tags>": "Tags, Or +Tag / -tag"},
        },
        "{CMD}Manage2 find <query>": {
            "Help": "Search People By ID, Tag Or Note Text.",
            "Input": {"<query>": "Text To Search For"},
        },
        "{CMD}Manage2 audit": {"Help": "Show List Conflicts, Orphan Notes And Orphan Tags."},
        "{CMD}M2Tag [tags]": {
            "Help": "Show Or Edit Tags For A User (Reply / ID / @username, Or Current Private Chat).",
            "Getid": "Reply, User ID Or @username. Use +Tag / -tag To Add Or Remove, '-' To Clear.",
        },
        "{CMD}M2Find <query>": {"Help": "Search People By ID, Tag Or Note Text."},
        "{CMD}M2Audit": {"Help": "Show The People Audit As Text."},
    },
}
client.HELP.update({__NAME__: __INFO__})

KINDS = OrderedDict([
    ("white", ("WHITE_LIST", "White List")),
    ("black", ("BLACK_LIST", "Black List")),
    ("love", ("LOVE_LIST", "Love")),
    ("echo", ("ECHO_USERS", "Echo")),
    ("mutepv", ("MUTEPV_USERS", "Mute Private")),
])
TAGS_KEY = "MANAGE2_TAGS"
LOG_KEY = "MANAGE2_LOG"
RECENT_KEY = "MANAGE2_RECENT"
PRESET_TAGS = ("vip", "warn", "friend", "family", "buyer", "spam", "test")
PAGE = 5
TAG_PAGE = 8

_SEL = OrderedDict()
_TTAGS = OrderedDict()
_TAGKEYS = {}


# ------------------------------------------------------------------ basics
def _app(obj):
    return getattr(obj, "user", None) or getattr(obj, "client", None) or obj


def _db(obj):
    account = _app(obj)
    db = getattr(account, "DB", None)
    if db is None:
        db = getattr(getattr(obj, "client", None), "DB", None)
    return db


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _who(uid):
    return f"[User {uid}](tg://user?id={uid})"


def _fmt_time(stamp):
    try:
        return time.strftime("%m-%d %H:%M", time.gmtime(int(stamp)))
    except (TypeError, ValueError, OSError):
        return "--"


def _grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def _btn(owner, label, action, *args, style=None):
    data = f"TP:{owner}:M2:{action}"
    for arg in args:
        data += f":{arg}"
    kwargs = {"data": data}
    if style:
        kwargs["style"] = style
    return Button.inline(str(label)[:60], **kwargs)


def _foot(owner, *middle, refresh=None):
    rows = list(middle)
    tail = []
    if refresh:
        tail.append(_btn(owner, "⟳ Refresh", *refresh))
    tail.append(_btn(owner, "✕ Close", "close", style="danger"))
    rows.append(tail)
    return rows


# ------------------------------------------------------------------ storage
def _list_ids(db, key):
    """Read the real list keys without changing their stored shape."""
    raw = db.get_key(key)
    if not raw:
        return []
    ids = []
    if isinstance(raw, dict):
        values = list(raw.keys())
    elif isinstance(raw, (list, tuple, set)):
        values = list(raw)
    else:
        return []
    for value in values:
        uid = _int(value, 0)
        if uid > 0 and uid not in ids:
            ids.append(uid)
    if isinstance(raw, dict):
        return sorted(ids)
    return ids


def _has_member(db, key, uid):
    uid = int(uid)
    raw = db.get_key(key)
    if isinstance(raw, dict):
        if key == "ECHO_USERS":
            return uid in raw or str(uid) in raw
        return uid in raw or str(uid) in raw
    return uid in _list_ids(db, key)


def _set_member(db, key, uid, on):
    """Toggle membership preserving the real plugin data format."""
    uid = int(uid)
    raw = db.get_key(key)
    if key == "ECHO_USERS":
        data = dict(raw) if isinstance(raw, dict) else {}
        if on:
            if uid not in data and str(uid) not in data:
                data[uid] = ["All"]
        else:
            data.pop(uid, None)
            data.pop(str(uid), None)
        db.set_key(key, data)
        return
    if isinstance(raw, dict):
        ids = []
        for value in raw.keys():
            parsed = _int(value, 0)
            if parsed > 0 and parsed not in ids:
                ids.append(parsed)
    elif isinstance(raw, (list, tuple, set)):
        ids = []
        for value in raw:
            parsed = _int(value, 0)
            if parsed > 0 and parsed not in ids:
                ids.append(parsed)
    else:
        ids = []
    if on:
        if uid not in ids:
            ids.append(uid)
    else:
        ids = [value for value in ids if value != uid]
    db.set_key(key, ids)


def _memberships(db, uid):
    return [label for label, (key, _title) in KINDS.items() if _has_member(db, key, uid)]


def _notes(db):
    raw = db.get_key("USER_NOTES")
    if not isinstance(raw, dict):
        return {}
    return {str(key): str(value) for key, value in raw.items() if value}


def _note(db, uid):
    return _notes(db).get(str(uid))


def _tags_map(db):
    raw = db.get_key(TAGS_KEY)
    if not isinstance(raw, dict):
        return {}
    result = {}
    for key, value in raw.items():
        uid = _int(key, 0)
        if uid <= 0:
            continue
        if isinstance(value, str):
            tags = _clean_tags(value)
        elif isinstance(value, (list, tuple)):
            tags = _clean_tags(" ".join(str(item) for item in value))
        else:
            tags = []
        if tags:
            result[uid] = tags
    return result


def _tags(db, uid):
    return list(_tags_map(db).get(int(uid), []))


def _clean_tags(text):
    out = []
    for word in re.split(r"[\s,]+", str(text or "").strip()):
        word = word.strip().lstrip("#").lower()
        if not word:
            continue
        if len(word) > 20 or not re.fullmatch(r"[\w-]+", word, re.UNICODE):
            continue
        if word not in out:
            out.append(word)
    return out[:8]


def _set_tags(db, uid, tags):
    uid = int(uid)
    data = {}
    raw = db.get_key(TAGS_KEY)
    for key, value in (raw.items() if isinstance(raw, dict) else []):
        parsed = _int(key, 0)
        if parsed <= 0 or parsed == uid:
            continue
        if isinstance(value, str):
            cleaned = _clean_tags(value)
        elif isinstance(value, (list, tuple)):
            cleaned = _clean_tags(" ".join(str(item) for item in value))
        else:
            cleaned = []
        if cleaned:
            data[str(parsed)] = cleaned
    if isinstance(tags, (list, tuple)):
        merged = []
        for tag in tags:
            for item in _clean_tags(tag):
                if item not in merged:
                    merged.append(item)
        cleaned = merged[:8]
    else:
        cleaned = _clean_tags(tags)
    if cleaned:
        data[str(uid)] = cleaned
    db.set_key(TAGS_KEY, data)


def _tag_token(owner, tag):
    owner = int(owner)
    key = (owner, tag)
    cached = _TAGKEYS.get(key)
    if cached and cached in _TTAGS and _TTAGS[cached] == key:
        return cached
    token = secrets.token_hex(3)
    while token in _TTAGS:
        token = secrets.token_hex(3)
    _TTAGS[token] = key
    _TAGKEYS[key] = token
    _TTAGS.move_to_end(token)
    while len(_TTAGS) > 500:
        old, _value = _TTAGS.popitem(last=False)
        for cache_key, cache_token in list(_TAGKEYS.items()):
            if cache_token == old:
                _TAGKEYS.pop(cache_key, None)
                break
    return token


def _resolve_tag(owner, token):
    value = _TTAGS.get(str(token))
    if not value or value[0] != int(owner):
        return None
    return value[1]


def _logs(db, uid):
    raw = db.get_key(LOG_KEY)
    if not isinstance(raw, dict):
        return []
    entries = raw.get(str(int(uid)))
    if not isinstance(entries, list):
        return []
    return [entry for entry in entries if isinstance(entry, dict)]


def _log(db, uid, kind, text):
    raw = db.get_key(LOG_KEY)
    data = dict(raw) if isinstance(raw, dict) else {}
    key = str(int(uid))
    entries = list(data.get(key)) if isinstance(data.get(key), list) else []
    entries.insert(0, {"t": int(time.time()), "k": str(kind), "x": str(text)[:120]})
    data[key] = entries[:25]
    if len(data) > 400:
        def latest(item):
            values = item[1] if isinstance(item[1], list) else []
            return _int(values[0].get("t"), 0) if values and isinstance(values[0], dict) else 0
        data = dict(sorted(data.items(), key=latest, reverse=True)[:400])
    db.set_key(LOG_KEY, data)


def _recent(db):
    raw = db.get_key(RECENT_KEY)
    if not isinstance(raw, (list, tuple)):
        return []
    result = []
    for value in raw:
        uid = _int(value, 0)
        if uid > 0 and uid not in result:
            result.append(uid)
    return result[:8]


def _touch_recent(db, uid):
    uid = int(uid)
    recent = _recent(db)
    if uid in recent:
        recent.remove(uid)
    recent.insert(0, uid)
    db.set_key(RECENT_KEY, recent[:8])


def _sel_get(owner, label):
    key = (int(owner), label)
    sel = _SEL.get(key)
    if sel is None:
        sel = set()
        _SEL[key] = sel
    _SEL.move_to_end(key)
    while len(_SEL) > 100:
        _SEL.popitem(last=False)
    return sel


def _apply_tags(db, uid, text):
    raw = str(text or "").strip()
    if not raw:
        return None
    if raw.lower() in ("-", "clear", "none"):
        _set_tags(db, uid, [])
        _log(db, uid, "tag", "Tags Cleared")
        return []
    parts = [part for part in re.split(r"[\s,]+", raw) if part]
    if parts and all(part[:1] in "+-" for part in parts):
        current = _tags(db, uid)
        for part in parts:
            cleaned = _clean_tags(part[1:])
            if not cleaned:
                continue
            tag = cleaned[0]
            if part[0] == "+":
                if tag not in current and len(current) < 8:
                    current.append(tag)
            else:
                if tag in current:
                    current.remove(tag)
        out = current
    else:
        out = _clean_tags(raw)
    _set_tags(db, uid, out)
    _log(db, uid, "tag", "Tags -> " + (", ".join(out) or "none"))
    return _tags(db, uid)


# ------------------------------------------------------------------ audit / search
_SEV_ICON = {"high": "🔴", "medium": "🟠", "low": "⚪"}
_SEV_ORDER = {"high": 0, "medium": 1, "low": 2}


def _audit(db):
    sets = {label: set(_list_ids(db, key)) for label, (key, _title) in KINDS.items()}
    all_ids = set()
    for values in sets.values():
        all_ids |= values
    findings = []
    pairs = (
        ("white", "black", "high", "In Both White And Black Lists"),
        ("black", "love", "high", "Blocked But Still On Love List"),
        ("white", "mutepv", "medium", "On White List But Muted In Private"),
        ("love", "mutepv", "medium", "Loved But Muted In Private"),
        ("black", "echo", "medium", "Echo Is Enabled For A Black List User"),
        ("black", "mutepv", "low", "Blocked And Also Muted In Private"),
    )
    seen = set()
    for left, right, severity, message in pairs:
        if left not in sets or right not in sets:
            continue
        for uid in sorted(sets[left] & sets[right]):
            marker = (uid, message)
            if marker in seen:
                continue
            seen.add(marker)
            findings.append({"sev": severity, "uid": uid, "msg": message})
    for key in _notes(db):
        uid = _int(key, 0)
        if uid > 0 and uid not in all_ids:
            findings.append({"sev": "low", "uid": uid, "msg": "Has A Note But Is Not In Any List"})
    for uid, tags in _tags_map(db).items():
        if tags and uid not in all_ids:
            findings.append({"sev": "low", "uid": uid, "msg": "Tagged But Is Not In Any List"})
    findings.sort(key=lambda item: (_SEV_ORDER.get(item["sev"], 2), item["uid"], item["msg"]))
    return findings


def _health(findings):
    weights = {"high": 12, "medium": 6, "low": 2}
    return max(0, 100 - sum(weights.get(item["sev"], 2) for item in findings))


def _search_people(db, query, limit=20):
    query = str(query or "").strip().lower()
    tags_map = _tags_map(db)
    notes = _notes(db)
    candidates = set()
    for label, (key, _title) in KINDS.items():
        candidates.update(_list_ids(db, key))
    candidates.update(tags_map.keys())
    for key in notes:
        uid = _int(key, 0)
        if uid > 0:
            candidates.add(uid)
    scored = []
    for uid in candidates:
        score = 0
        if not query:
            score = 1
        else:
            if str(uid) == query:
                score += 100
            elif query in str(uid):
                score += 30
            tags = tags_map.get(uid, [])
            for tag in tags:
                if query == tag:
                    score += 45
                elif query in tag:
                    score += 20
            note = notes.get(str(uid), "").lower()
            if query in note:
                score += 25
        if score:
            scored.append((uid, score))
    scored.sort(key=lambda item: (-item[1], item[0]))
    return scored[:limit]


# ------------------------------------------------------------------ views
def view_home(db, owner):
    counts = {label: len(_list_ids(db, key)) for label, (key, _title) in KINDS.items()}
    notes = _notes(db)
    tags_map = _tags_map(db)
    findings = _audit(db)
    score = _health(findings)
    recent = _recent(db)
    lines = [
        "**֍ PEOPLE CONSOLE**",
        "Lists, Notes, Tags And History For The People You Manage.",
        "",
        f"White **{counts['white']}** · Black **{counts['black']}** · Love **{counts['love']}**",
        f"Echo **{counts['echo']}** · Mute Private **{counts['mutepv']}**",
        f"Notes **{len(notes)}** · Tagged People **{len(tags_map)}**",
        f"Health **{score}/100** · Audit Findings **{len(findings)}**",
    ]
    cloud = Counter(tag for tags in tags_map.values() for tag in tags)
    if cloud:
        top = sorted(cloud.items(), key=lambda item: (-item[1], item[0]))[:6]
        lines.append("Top Tags: " + " · ".join(f"#{tag} ({number})" for tag, number in top))
    if findings:
        first = findings[0]
        lines.append(f"{_SEV_ICON.get(first['sev'], '•')} {first['msg']} — {_who(first['uid'])}")
    lines.append(f"Tip: `{client.CMD}Manage2 <id>` Opens A Dossier, `{client.CMD}M2Tag` Edits Tags.")
    rows = [
        [_btn(owner, "🗂 Lists", "lists", style="success"), _btn(owner, "🏷 Tags", "tags")],
        [_btn(owner, "🔍 Audit", "audit"), _btn(owner, "⟳ Refresh", "home")],
        [Button.switch_inline("🔎 Search People", query="M2F ", same_peer=True)],
    ]
    if recent:
        lines += ["", "**֍ Recent People**"]
        rows += _grid([_btn(owner, f"👤 {uid}", "u", uid) for uid in recent[:4]], 2)
    rows.append([_btn(owner, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_lists(db, owner):
    lines = ["**֍ LISTS**", "Open A List To Inspect People, Select Users Or Move Them In Bulk.", ""]
    buttons = []
    for label, (key, title) in KINDS.items():
        ids = _list_ids(db, key)
        lines.append(f"• **{title}**: {len(ids)}")
        buttons.append(_btn(owner, f"{title} · {len(ids)}", "lst", label, 0))
    lines += ["", "Membership Toggles Are Also On Every Person Dossier."]
    rows = _grid(buttons, 2)
    rows.append([_btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("lists",))
    return "\n".join(lines)[:3900], rows


def view_list(db, owner, label, page=0):
    if label not in KINDS:
        raise KeyError(label)
    key, title = KINDS[label]
    ids = _list_ids(db, key)
    pages = max(1, (len(ids) + PAGE - 1) // PAGE)
    page = max(0, min(_int(page), pages - 1))
    chunk = ids[page * PAGE:(page + 1) * PAGE]
    selected = _sel_get(owner, label)
    lines = [f"**֍ {title}**", f"{len(ids)} Member(s) · {len(selected)} Selected · Page {page + 1}/{pages}", ""]
    if not ids:
        lines.append("This List Is Empty.")
    for number, uid in enumerate(chunk, page * PAGE + 1):
        mark = "☑" if uid in selected else "☐"
        lines.append(f"{number}. {mark} {_who(uid)} · `{uid}`")
        tags = _tags(db, uid)
        note = _note(db, uid)
        extra = []
        if tags:
            extra.append(" ".join("#" + tag for tag in tags))
        if note:
            extra.append("note: " + note[:60])
        if extra:
            lines.append("   " + " · ".join(extra))
    if selected:
        lines += ["", f"Selected: {len(selected)} User(s). Tap Bulk Actions To Move Or Remove Them."]
    rows = []
    per_user = []
    for uid in chunk:
        mark = "☑" if uid in selected else "☐"
        per_user.append(_btn(owner, f"{mark} {uid}", "sel", label, uid, page))
        per_user.append(_btn(owner, "👤 Open", "u", uid))
    rows += _grid(per_user, 2)
    nav = []
    if page > 0:
        nav.append(_btn(owner, "‹ Prev", "lst", label, page - 1))
    nav.append(_btn(owner, f"{page + 1}/{pages}", "lst", label, page))
    if page < pages - 1:
        nav.append(_btn(owner, "Next ›", "lst", label, page + 1))
    rows.append(nav)
    rows.append([_btn(owner, f"🧰 Bulk Actions ({len(selected)})", "bul", label, page,
                      style="success" if selected else None)])
    rows.append([_btn(owner, "‹ Lists", "lists"), _btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("lst", label, page))
    return "\n".join(lines)[:3900], rows


def view_bulk(db, owner, label, page=0):
    if label not in KINDS:
        raise KeyError(label)
    key, title = KINDS[label]
    selected = _sel_get(owner, label)
    ids = sorted(selected)
    lines = ["**֍ BULK ACTIONS**", f"Source: **{title}**", f"Selected: **{len(ids)}**", ""]
    if ids:
        shown = ", ".join(f"`{uid}`" for uid in ids[:20])
        lines.append("Users: " + shown + (" ..." if len(ids) > 20 else ""))
        lines += ["", "Move Removes Each User From The Source List And Adds Them To The Target List."]
    else:
        lines.append("No Users Selected. Go Back To The List And Tap The ☐ Buttons First.")
    rows = []
    if ids:
        rows.append([_btn(owner, f"🗑 Remove From {title}", "bop", label, "rm", page, style="danger")])
        targets = [(lbl, target) for lbl, (_k, target) in KINDS.items() if lbl != label]
        rows += _grid([_btn(owner, f"Move → {target}", "bop", label, "mv" + lbl, page)
                       for lbl, target in targets], 2)
        rows.append([_btn(owner, "Clear Selection", "bc", label, page)])
    rows.append([_btn(owner, "‹ Back To List", "lst", label, page), _btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("bul", label, page))
    return "\n".join(lines)[:3900], rows


def view_person(db, owner, uid):
    uid = _int(uid, 0)
    if uid <= 0:
        raise ValueError(uid)
    memberships = set(_memberships(db, uid))
    tags = _tags(db, uid)
    note = _note(db, uid)
    logs = _logs(db, uid)
    lines = [
        "**֍ PERSON DOSSIER**",
        "",
        f"{_who(uid)} · `{uid}`",
        "**֍ Tags:** " + (", ".join("#" + tag for tag in tags) if tags else "none"),
        "",
        "**Memberships**",
    ]
    for label, (key, title) in KINDS.items():
        mark = "✅" if label in memberships else "⬜"
        lines.append(f"{mark} {title}")
    lines += ["", "**Note**",
              note[:300] if note else f"No Note Saved. Use `{client.CMD}MNote <text>` On This User."]
    lines += ["", "**Timeline**"]
    if logs:
        for entry in logs[:6]:
            kind = entry.get("k") or "event"
            lines.append(f"• `{_fmt_time(entry.get('t'))}` [{kind}] {str(entry.get('x') or '')[:110]}")
    else:
        lines.append("• No Events Recorded By The Console Yet.")
    lines += ["", "Tap Membership Or Tag Buttons Below To Change Them Instantly."]
    rows = []
    membership_buttons = []
    for label, (key, title) in KINDS.items():
        on = label in memberships
        membership_buttons.append(_btn(owner, ("✔ " if on else "＋ ") + title, "t", uid, label,
                                       style="success" if on else None))
    rows += _grid(membership_buttons, 2)
    options = list(tags)
    for preset in PRESET_TAGS:
        if preset not in options:
            options.append(preset)
    tag_buttons = []
    for tag in options[:8]:
        token = _tag_token(owner, tag)
        on = tag in tags
        tag_buttons.append(_btn(owner, ("✔ #" if on else "＋ #") + tag[:16], "gt", uid, token,
                                style="success" if on else None))
    if tag_buttons:
        rows += _grid(tag_buttons, 2)
    rows.append([_btn(owner, "‹ Lists", "lists"), _btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("u", uid))
    return "\n".join(lines)[:3900], rows


def view_tags(db, owner, page=0):
    tags_map = _tags_map(db)
    counts = Counter(tag for tags in tags_map.values() for tag in tags)
    cloud = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    pages = max(1, (len(cloud) + TAG_PAGE - 1) // TAG_PAGE)
    page = max(0, min(_int(page), pages - 1))
    chunk = cloud[page * TAG_PAGE:(page + 1) * TAG_PAGE]
    lines = ["**֍ TAGS**", f"{len(cloud)} Tag(s) Across {len(tags_map)} People · Page {page + 1}/{pages}", ""]
    if not cloud:
        lines.append("No Tags Yet. Add Some With `" + client.CMD + "M2Tag @user Vip,Warn`.")
    for tag, number in chunk:
        users = sorted(uid for uid, values in tags_map.items() if tag in values)
        sample = ", ".join(str(uid) for uid in users[:5]) + (" ..." if len(users) > 5 else "")
        lines.append(f"• **#{tag}** · {number} User(s): {sample}")
    buttons = []
    for tag, number in chunk:
        token = _tag_token(owner, tag)
        buttons.append(_btn(owner, f"#{tag} · {number}", "tv", token, 0))
    rows = _grid(buttons, 2)
    nav = []
    if page > 0:
        nav.append(_btn(owner, "‹ Prev", "tags", page - 1))
    nav.append(_btn(owner, f"{page + 1}/{pages}", "tags", page))
    if page < pages - 1:
        nav.append(_btn(owner, "Next ›", "tags", page + 1))
    rows.append(nav)
    rows.append([_btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("tags", page))
    return "\n".join(lines)[:3900], rows


def view_tag(db, owner, tag, page=0):
    tags_map = _tags_map(db)
    users = sorted(uid for uid, values in tags_map.items() if tag in values)
    pages = max(1, (len(users) + PAGE - 1) // PAGE)
    page = max(0, min(_int(page), pages - 1))
    chunk = users[page * PAGE:(page + 1) * PAGE]
    token = _tag_token(owner, tag)
    lines = ["**🏷 #" + tag + "**", f"{len(users)} User(s) · Page {page + 1}/{pages}", ""]
    if not users:
        lines.append("Nobody Carries This Tag Right Now.")
    for number, uid in enumerate(chunk, page * PAGE + 1):
        note = _note(db, uid)
        line = f"{number}. {_who(uid)} · `{uid}`"
        if note:
            line += f" — {note[:70]}"
        lines.append(line)
    buttons = []
    for uid in chunk:
        buttons.append(_btn(owner, f"👤 {uid}", "u", uid))
    rows = _grid(buttons, 2)
    nav = []
    if page > 0:
        nav.append(_btn(owner, "‹ Prev", "tv", token, page - 1))
    nav.append(_btn(owner, f"{page + 1}/{pages}", "tv", token, page))
    if page < pages - 1:
        nav.append(_btn(owner, "Next ›", "tv", token, page + 1))
    rows.append(nav)
    rows.append([_btn(owner, "‹ Tags", "tags", 0), _btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("tv", token, page))
    return "\n".join(lines)[:3900], rows


def view_audit(db, owner, page=0):
    findings = _audit(db)
    score = _health(findings)
    pages = max(1, (len(findings) + PAGE - 1) // PAGE)
    page = max(0, min(_int(page), pages - 1))
    chunk = findings[page * PAGE:(page + 1) * PAGE]
    lines = ["**֍ PEOPLE AUDIT**", f"Health **{score}/100** · {len(findings)} Finding(s) · Page {page + 1}/{pages}", ""]
    if not findings:
        lines.append("Everything Looks Consistent: No Conflicts, Orphan Notes Or Orphan Tags.")
    for number, finding in enumerate(chunk, page * PAGE + 1):
        icon = _SEV_ICON.get(finding["sev"], "•")
        lines.append(f"{number}. {icon} {finding['msg']} — {_who(finding['uid'])}")
    rows = []
    buttons = [_btn(owner, f"👤 {finding['uid']}", "u", finding["uid"]) for finding in chunk]
    rows += _grid(buttons, 2)
    nav = []
    if page > 0:
        nav.append(_btn(owner, "‹ Prev", "audit", page - 1))
    nav.append(_btn(owner, f"{page + 1}/{pages}", "audit", page))
    if page < pages - 1:
        nav.append(_btn(owner, "Next ›", "audit", page + 1))
    rows.append(nav)
    rows.append([_btn(owner, "🏠 Home", "home")])
    rows = _foot(owner, *rows, refresh=("audit", page))
    return "\n".join(lines)[:3900], rows


# ------------------------------------------------------------------ routing
def _route(db, owner, action, args):
    if action == "home":
        return (*view_home(db, owner), "")
    if action == "lists":
        return (*view_lists(db, owner), "")
    if action == "lst":
        page = _int(args[1], 0) if len(args) > 1 else 0
        return (*view_list(db, owner, args[0], page), "")
    if action == "u":
        uid = _int(args[0], 0)
        if uid <= 0:
            raise ValueError(uid)
        _touch_recent(db, uid)
        return (*view_person(db, owner, uid), "")
    if action == "t":
        uid = _int(args[0], 0)
        label = args[1]
        if uid <= 0 or label not in KINDS:
            raise KeyError(label)
        key, title = KINDS[label]
        on = not _has_member(db, key, uid)
        _set_member(db, key, uid, on)
        _log(db, uid, "list", ("+ " if on else "- ") + title)
        return (*view_person(db, owner, uid), ("Added To " if on else "Removed From ") + title)
    if action == "gt":
        uid = _int(args[0], 0)
        tag = _resolve_tag(owner, args[1])
        if uid <= 0 or tag is None:
            raise KeyError(tag)
        current = _tags(db, uid)
        if tag in current:
            current.remove(tag)
            added = False
        else:
            if len(current) >= 8:
                return (*view_person(db, owner, uid), "Tag Limit Reached (8)")
            current.append(tag)
            added = True
        _set_tags(db, uid, current)
        _log(db, uid, "tag", ("+ #" if added else "- #") + tag)
        return (*view_person(db, owner, uid), "Tag Updated: #" + tag)
    if action == "tags":
        page = _int(args[0], 0) if args else 0
        return (*view_tags(db, owner, page), "")
    if action == "tv":
        tag = _resolve_tag(owner, args[0])
        if tag is None:
            raise KeyError(args[0])
        page = _int(args[1], 0) if len(args) > 1 else 0
        return (*view_tag(db, owner, tag, page), "")
    if action == "audit":
        page = _int(args[0], 0) if args else 0
        return (*view_audit(db, owner, page), "")
    if action == "bul":
        page = _int(args[1], 0) if len(args) > 1 else 0
        return (*view_bulk(db, owner, args[0], page), "")
    if action == "sel":
        label = args[0]
        uid = _int(args[1], 0)
        page = _int(args[2], 0) if len(args) > 2 else 0
        if label not in KINDS or uid <= 0:
            raise KeyError(label)
        selected = _sel_get(owner, label)
        if uid in selected:
            selected.discard(uid)
            toast = f"Unselected {uid}"
        else:
            if len(selected) >= 500:
                return (*view_list(db, owner, label, page), "Selection Is Full (500)")
            selected.add(uid)
            toast = f"Selected {uid}"
        return (*view_list(db, owner, label, page), toast)
    if action == "bc":
        label = args[0]
        page = _int(args[1], 0) if len(args) > 1 else 0
        if label not in KINDS:
            raise KeyError(label)
        _sel_get(owner, label).clear()
        return (*view_list(db, owner, label, page), "Selection Cleared")
    if action == "bop":
        label = args[0]
        op = args[1]
        page = _int(args[2], 0) if len(args) > 2 else 0
        if label not in KINDS:
            raise KeyError(label)
        selected = _sel_get(owner, label)
        if not selected:
            return (*view_bulk(db, owner, label, page), "Nothing Selected")
        source_key, source_title = KINDS[label]
        uids = sorted(selected)
        if op == "rm":
            for uid in uids:
                _set_member(db, source_key, uid, False)
                _log(db, uid, "bulk", "Removed From " + source_title)
            done = f"Removed {len(uids)} from {source_title}"
        elif op.startswith("mv") and op[2:] in KINDS:
            target = op[2:]
            target_key, target_title = KINDS[target]
            for uid in uids:
                _set_member(db, source_key, uid, False)
                _set_member(db, target_key, uid, True)
                _log(db, uid, "bulk", f"moved {source_title} -> {target_title}")
            done = f"Moved {len(uids)} to {target_title}"
        else:
            raise KeyError(op)
        selected.clear()
        return (*view_list(db, owner, label, page), done)
    return (*view_home(db, owner), "")


@client.Callback(data=r"^TP:(\d+):M2:([a-z]+)((?::[A-Za-z0-9_-]+)*)$")
async def manage2_callback(event):
    owner = int(event.data_match.group(1))
    action = str(event.data_match.group(2))
    args = [part for part in str(event.data_match.group(3) or "").split(":") if part]
    if action == "close":
        return await event.edit(f"**֍ People Console Closed. Send {client.CMD}Manage2 To Reopen It.**")
    try:
        text, rows, toast = _route(_db(event), owner, action, args)
    except (IndexError, KeyError, ValueError, TypeError):
        return await event.answer("This Button Is Out Of Date. Open Manage2 Again.", alert=True)
    if toast:
        await event.answer(toast)
    await event.edit(text, buttons=rows)


# ------------------------------------------------------------------ inline
@client.Inline(pattern=r"^M2(?::([a-z]+))?(?::([A-Za-z0-9_-]+))?(?::(\d+))?$")
async def manage2_inline(event):
    kind = event.pattern_match.group(1) or "home"
    arg = event.pattern_match.group(2) or ""
    arg2 = event.pattern_match.group(3)
    app, owner = event.user, event.sender_id
    db = _db(app)
    try:
        if kind == "lists":
            text, rows = view_lists(db, owner)
        elif kind == "list" and arg in KINDS:
            text, rows = view_list(db, owner, arg, _int(arg2, 0))
        elif kind == "user":
            uid = _int(arg, 0)
            if uid <= 0:
                raise ValueError(arg)
            _touch_recent(db, uid)
            text, rows = view_person(db, owner, uid)
        elif kind == "tags":
            text, rows = view_tags(db, owner, _int(arg, 0) if arg else 0)
        elif kind == "tag":
            tag = _resolve_tag(owner, arg)
            if tag is None:
                raise KeyError(arg)
            text, rows = view_tag(db, owner, tag, _int(arg2, 0))
        elif kind == "audit":
            text, rows = view_audit(db, owner, _int(arg, 0) if arg else 0)
        elif kind == "bulk" and arg in KINDS:
            text, rows = view_bulk(db, owner, arg, _int(arg2, 0))
        else:
            text, rows = view_home(db, owner)
    except (IndexError, KeyError, ValueError, TypeError):
        text, rows = view_home(db, owner)
    await event.answer([event.builder.article("TNTSelf · People", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern=r"^M2F(?:\s+(.*))?$")
async def manage2_find_inline(event):
    query = (event.pattern_match.group(1) or "").strip()
    app, owner = event.user, event.sender_id
    db = _db(app)
    results = []
    for uid, _score in _search_people(db, query, limit=20):
        text, rows = view_person(db, owner, uid)
        tags = _tags(db, uid)
        note = _note(db, uid) or ""
        desc = ", ".join("#" + tag for tag in tags)
        if note:
            desc = (desc + " · Note: " + note[:70]).strip(" ·")
        results.append(event.builder.article(
            f"User {uid}", text=text, buttons=rows, description=desc[:90]))
    if not results:
        if query:
            text = (f"**֍ No People Match**\n\n`{query[:100]}`\n\n"
                    f"Try An ID, A Tag Or Words From A Note.")
            rows = _foot(owner, [_btn(owner, "🏠 Home", "home")])
        else:
            text, rows = view_home(db, owner)
        results.append(event.builder.article("People Console", text=text, buttons=rows))
    await event.answer(results, cache_time=0)


# ------------------------------------------------------------------ commands
async def _split_target(event, text):
    """Resolve reply / private chat / leading numeric ID or @username."""
    text = str(text or "").strip()
    first, _, rest = text.partition(" ")
    first = first.strip()
    if first and (first.lstrip("-").isdigit() or first.startswith("@")):
        try:
            entity = await event.client.get_entity(int(first) if first.lstrip("-").isdigit() else first)
            uid = _int(getattr(entity, "id", entity), 0)
            if uid > 0:
                return uid, rest.strip()
        except Exception:
            return 0, text
    reply = getattr(event, "reply_message", None)
    if reply and getattr(reply, "sender_id", None):
        return int(reply.sender_id), text
    if getattr(event, "is_private", False):
        return int(event.chat_id or 0), text
    return 0, text


def _tags_line(db, uid):
    tags = _tags(db, uid)
    if not tags:
        return "none"
    return ", ".join("#" + tag for tag in tags)


async def _open_inline(app, event, query):
    await event.edit(client.STRINGS["wait"])
    try:
        result = await app.inline_query(client.bot.me.username, query)
        if not result:
            return await event.edit("**֍ The Helper Bot Returned No Inline Result.**")
        if event.is_reply:
            await result[0].click(event.chat_id, reply_to=event.reply_message.id)
        else:
            await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(f"**֍ Could Not Open The People Console: {str(exc)[:140]}\n"
                         f"Open It With `{client.CMD}Manage2`.**")


@client.Command(command=r"Manage2(?:\s+(.+))?")
async def manage2_cmd(event):
    raw = (event.pattern_match.group(1) or "").strip()
    app = _app(event)
    db = _db(app)
    if not raw:
        return await _open_inline(event.client, event, "M2:home")
    word, _, rest = raw.partition(" ")
    word = word.lower()
    rest = rest.strip()
    if word == "tag":
        if not rest:
            return await event.edit(f"**֍ Usage: `{client.CMD}Manage2 Tag <target> <tags>`**\n"
                                    f"Example: `{client.CMD}Manage2 Tag @user +Vip -warn`")
        uid, tags_text = await _split_target(event, rest)
        if not uid:
            return await event.edit("**֍ No User Target. Reply To A User Or Use `@username` / Numeric ID.**")
        if not tags_text:
            return await event.edit(f"**֍ Tags For {_who(uid)}: {_tags_line(db, uid)}\n\n"
                                    f"Add Tags: `{client.CMD}M2Tag {uid} +Vip -warn`**")
        out = _apply_tags(db, uid, tags_text)
        return await event.edit(f"**֍ Tags For {_who(uid)}: {_tags_line(db, uid)}\n\n"
                                f"Saved {len(out or [])} Tag(s).**")
    if word == "find":
        if not rest:
            return await _open_inline(event.client, event, "M2:home")
        return await _find_reply(event, db, rest)
    if word == "audit":
        return await _open_inline(event.client, event, "M2:audit:0")
    if word == "user" or word.startswith("@") or word.lstrip("-").isdigit():
        target_text = rest if word == "user" else raw
        uid, extra = await _split_target(event, target_text)
        if uid and not extra and word != "user":
            _touch_recent(db, uid)
            return await _open_inline(event.client, event, f"M2:user:{uid}")
        if word == "user" and uid:
            _touch_recent(db, uid)
            return await _open_inline(event.client, event, f"M2:user:{uid}")
        return await _open_inline(event.client, event, "M2:home")
    return await _open_inline(event.client, event, "M2:home")


async def _find_reply(event, db, query):
    found = _search_people(db, query, limit=15)
    if not found:
        return await event.edit(f"**֍ No People Match** `{query[:100]}`\n\n"
                                f"Search Checks IDs, Tags And Note Text.")
    lines = [f"**֍ Search: {query[:60]}**", f"{len(found)} Match(Es)", ""]
    for uid, _score in found:
        tags = _tags(db, uid)
        note = _note(db, uid)
        line = f"• {_who(uid)} · `{uid}`"
        if tags:
            line += " · " + " ".join("#" + tag for tag in tags)
        if note:
            line += " · " + note[:50]
        lines.append(line)
    lines += ["", f"Open A Dossier: `{client.CMD}Manage2 <id>` · Console: `{client.CMD}Manage2`"]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"M2Find(?:\s+(.+))?")
async def m2_find_cmd(event):
    query = (event.pattern_match.group(1) or "").strip()
    db = _db(event)
    if not query:
        return await event.edit(f"**֍ Usage: `{client.CMD}M2Find <id|tag|note text>`**")
    return await _find_reply(event, db, query)


@client.Command(command=r"M2Audit")
async def m2_audit_cmd(event):
    db = _db(event)
    findings = _audit(db)
    score = _health(findings)
    lines = ["**֍ PEOPLE AUDIT**", f"Health Score: **{score}/100** · {len(findings)} Finding(s)", ""]
    if not findings:
        lines.append("No Conflicts Or Orphans Found. Every List Looks Consistent.")
    for finding in findings[:25]:
        icon = _SEV_ICON.get(finding["sev"], "•")
        lines.append(f"• {icon} {finding['msg']} — {_who(finding['uid'])}")
    if len(findings) > 25:
        lines.append(f"... And {len(findings) - 25} More.")
    lines += ["", f"Open The Full Console With `{client.CMD}Manage2`."]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"M2Tag(?:\s+(.+))?")
async def m2_tag_cmd(event):
    raw = (event.pattern_match.group(1) or "").strip()
    db = _db(event)
    uid, tags_text = await _split_target(event, raw)
    if not uid:
        return await event.edit("**֍ No User Target. Reply To A User Or Use `@username` / Numeric ID.**")
    if not tags_text:
        return await event.edit(
            f"**֍ Tags For {_who(uid)}: {_tags_line(db, uid)}\n\n"
            f"Set: `{client.CMD}M2Tag {uid} Vip, Warn`**\n"
            f"Add/Remove: `{client.CMD}M2Tag {uid} +Vip -warn`\n"
            f"Clear: `{client.CMD}M2Tag {uid} -`")
    out = _apply_tags(db, uid, tags_text)
    await event.edit(f"**֍ Tags For {_who(uid)}: {_tags_line(db, uid)}\n\nSaved {len(out or [])} Tag(s).**")
