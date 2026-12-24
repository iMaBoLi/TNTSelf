"""Help 3: a workbench that turns the docs into a ready command.

Help 1 is a catalogue of plugins. Help 2 finds commands from a question.
Help 3 is about doing:

* guided playbooks walk through complete tasks step by step and remember
  where you stopped;
* every command has a composer that pre-fills placeholders from the message
  or chat you are in and shows exactly what will be sent;
* a command card keeps requirements, cautions and companion commands together;
* recent commands and playbook progress are saved per account.

The composer never executes anything by itself; it prepares the command text
so you can copy it with one tap and send it when ready.
"""
from __future__ import annotations

import re
import secrets
from collections import OrderedDict
from difflib import get_close_matches

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.strings import themed

__NAME__ = "Help3"
__INFO__ = {
    "Help": "Turn A Task Into A Ready Command With Playbooks And A Context-aware Composer.",
    "Commands": {
        "{CMD}Help3": {"Help": "Open The Workbench; Reply To A Message To Use It As Context."},
        "{CMD}Help3 <query>": {"Help": "Find Commands And Open Their Cards.",
                               "Input": {"<query>": "Words From A Command Name Or Its Purpose"}},
        "{CMD}Help3 make <command> [values]": {
            "Help": "Build A Command, Filling Placeholders In Order From The Values You Give.",
            "Input": {"<command>": "Command Name", "[values]": "Optional Placeholder Values In Order"},
        },
        "{CMD}Help3 play <name>": {"Help": "Open A Guided Playbook By Name Or Id.",
                                   "Input": {"<name>": "Playbook Id, Or Leave Empty To List Them"}},
        "{CMD}Help3 progress": {"Help": "Show Your Playbook Progress And The Next Step."},
    },
}
client.HELP.update({__NAME__: __INFO__})

PROGRESS = "HELP3_PROGRESS"
RECENT = "HELP3_RECENT"
PAGE = 5

_CTX = OrderedDict()
_DRAFTS = OrderedDict()
_QUERIES = OrderedDict()
_INDEX = {"key": None, "items": []}

SYNONYMS = {
    "دانلود": "download", "اهنگ": "audio music", "آهنگ": "audio music", "موزیک": "audio music",
    "عکس": "photo image", "تصویر": "photo image", "فیلم": "video", "ویدیو": "video",
    "ترجمه": "translate", "لینک": "link url", "فایل": "file", "حذف": "delete clean",
    "پاک": "clean delete", "مسدود": "block", "بن": "ban", "سکوت": "mute", "قفل": "lock",
    "گروه": "group chat", "کاربر": "user", "پروفایل": "profile", "اسم": "name", "نام": "name",
    "ساعت": "time", "زمان": "time timer", "یادداشت": "note", "رمز": "password", "ساخت": "make create",
    "تبدیل": "convert", "جستجو": "search", "سرچ": "search", "بازی": "game", "تنظیمات": "panel setting",
    "پنل": "panel", "راهنما": "help", "list": "lists", "people": "user list manage",
}
STOP = {"a", "an", "the", "to", "of", "my", "i", "how", "do", "can", "for", "with", "and", "or",
        "یک", "یه", "را", "رو", "از", "به", "با", "در", "و", "کن", "کنم"}

PLAYBOOKS = {
    "control": {
        "title": "🎛 Control Room",
        "summary": "Take Over Your Account Settings Layer By Layer, Then Verify Them.",
        "steps": [
            ("open", "Panel3", "Open The Layered Control Room",
             "Check What Is Active Now, Which Timers Are Running And Any Advisor Findings.",
             "{CMD}Panel3"),
            ("dial", "Panel3", "Set A Coherent Baseline With The Dial",
             "Open Dial, Pick Levels For Protection, Presence And Noise, Then Apply As Base.",
             "{CMD}Panel3"),
            ("night", "Panel3", "Schedule A Quiet Night Window",
             "Force Anti-spam On During Night Hours On Weekdays With One Command.",
             "{CMD}Panel3 schedule 23:00-07:00 anti spam weekdays"),
            ("preset", "PanelPreset", "Or Apply A Classic Preset From Panel 1",
             "Useful If You Want A Known Starting Point Before Tuning Individual Settings.",
             "{CMD}PanelPreset privacy"),
            ("verify", "Panel3", "Ask Why A Setting Has Its Current Value",
             "This Shows The Winning Layer And The Next Transition For That Setting.",
             "{CMD}Panel3 why anti spam"),
        ],
    },
    "people": {
        "title": "👥 People And Lists",
        "summary": "Organise Trusted, Blocked And Special Users, Notes And Tags In One Place.",
        "steps": [
            ("open", "Manage2", "Open The People Console",
             "Overview Of Every List, Notes, Tags And Conflict Reminders.",
             "{CMD}Manage2"),
            ("tag", "Manage2", "Tag A Person",
             "Reply To The Person And Add Comma-separated Tags, Or Pass An ID Or @username.",
             "{CMD}Manage2 tag @username vip,warn"),
            ("review", "MList", "Review A Management List",
             "Lists Can Be Filtered By Type: White, Black, Love, Echo Or MutePv.",
             "{CMD}MList White"),
            ("status", "MStatus", "Check One Person's Memberships And Note",
             "Reply To Them Or Provide Their ID Or Username.",
             "{CMD}MStatus"),
            ("notes", "MNotes", "Review All Saved Notes",
             "Notes Are Shared With The Person Console And The Notes Plugin.",
             "{CMD}MNotes"),
            ("classic", "Manage", "Open The Single-person Manager",
             "Use It When You Need Instant Info, Block Or A Quick Profile Card.",
             "{CMD}Manage"),
        ],
    },
    "media": {
        "title": "🎵 Media Toolkit",
        "summary": "Find, Download And Convert Media With The Right Command For The Job.",
        "steps": [
            ("finder", "Help2", "Ask The Finder In Plain Words",
             "Describe The Media Task If You Are Not Sure Which Plugin Handles It.",
             "{CMD}Help2 download a song"),
            ("search", "YtSearch", "Search YouTube",
             "Get Results First, Then Pick A Video Link To Download.",
             "{CMD}YtSearch lofi music"),
            ("audio", "YtAudio", "Download Best Audio Directly",
             "Accepts A YouTube Link Or A Search Phrase.",
             "{CMD}YtAudio lofi music"),
            ("video", "YtVideo", "Download Best Video Directly",
             "Downloads Up To 720p When Available.",
             "{CMD}YtVideo https://youtu.be/example"),
            ("convert", "Help2", "Find A Converter For Another Format",
             "Image, Video, Audio And Document Converters Are All Searchable By Name.",
             "{CMD}Help2 convert photo to sticker"),
        ],
    },
    "privacy": {
        "title": "🛡 Privacy And Security",
        "summary": "Close Private Gaps And Keep Automation Active While You Are Away.",
        "steps": [
            ("preset", "PanelPreset", "Apply The Privacy Preset",
             "Turns On Anti-forward, Anti-edit, Anti-spam And Private Locks Together.",
             "{CMD}PanelPreset privacy"),
            ("room", "Panel3", "Inspect The Result And Fix Conflicts",
             "The Advisor Highlights Redundant Or Clashing Switches And Can Fix Them.",
             "{CMD}Panel3"),
            ("filter", "Help2", "Find Private Filters And Locks",
             "Search For Private Chat Filters, Mute Locks And Anti-spam Controls.",
             "{CMD}Help2 lock private"),
            ("status", "PanelStatus", "Read A Text Summary Of Enabled Modes",
             "Quick Check When You Do Not Want To Open The Panel.",
             "{CMD}PanelStatus"),
        ],
    },
    "groups": {
        "title": "👥 Group Guard",
        "summary": "Configure Greeting, Joining, Commenting And Moderation Helpers.",
        "steps": [
            ("finder", "Help2", "Find The Moderation Command You Need",
             "Ban, Kick, Mute, Slow Mode And Member Tools Are Listed By The Finder.",
             "{CMD}Help2 ban user"),
            ("welcome", "Welcome", "Toggle Welcome Messages",
             "Use On Or Off After Configuring The Welcome Text And Chat.",
             "{CMD}Welcome on"),
            ("join", "AutoJoin", "Toggle Automatic Joining",
             "Useful For Invite Links You Want The Account To Join.",
             "{CMD}AutoJoin on"),
            ("leave", "AutoLeave", "Toggle Automatic Leaving",
             "Pair It With AutoJoin Only When You Really Want Both.",
             "{CMD}AutoLeave on"),
            ("comment", "Comment", "Toggle Automatic Commenting",
             "Control Commenting On Channels Where It Is Enabled.",
             "{CMD}Comment off"),
        ],
    },
    "account": {
        "title": "👤 Profile And Time",
        "summary": "Shape Your Name, Bio, Clock Font And Profile Automation.",
        "steps": [
            ("finder", "Help2", "Find Profile Commands",
             "Search For Name, Bio, Username And Photo Tools In Your Own Words.",
             "{CMD}Help2 change profile name"),
            ("font", "TimeFont", "Pick A Clock Font",
             "Choose A Font Number For Name And Bio Time Plugins.",
             "{CMD}TimeFont <Font>"),
            ("room", "Panel3", "Open Profile Switches In The Control Room",
             "Set Base Values, Timers Or Daily Windows For Profile Automation.",
             "{CMD}Panel3"),
            ("manage", "Manage", "Inspect Your Own Account Card",
             "Review Your Account Details And List Memberships.",
             "{CMD}Manage"),
        ],
    },
}


# ------------------------------------------------------------------ index
def _norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _command_name(syntax):
    head = str(syntax).replace("{CMD}", "").strip()
    return re.split(r"[\s<\[(]", head, 1)[0]


def _tokens(syntax):
    found = re.findall(r"<[^>]+>|\[[^\]]+\]", str(syntax))
    return list(dict.fromkeys(found))


def _index():
    size = sum(len(info.get("Commands") or {}) for info in client.HELP.values() if isinstance(info, dict))
    key = (len(client.HELP), size)
    if _INDEX["key"] == key:
        return _INDEX["items"]
    items = []
    for plugin in sorted(client.HELP, key=str.casefold):
        info = client.HELP[plugin]
        if not isinstance(info, dict):
            continue
        for syntax, details in (info.get("Commands") or {}).items():
            details = details if isinstance(details, dict) else {"Help": str(details or "")}
            items.append({
                "plugin": plugin,
                "syntax": str(syntax),
                "name": _command_name(syntax),
                "details": details,
                "help": str(details.get("Help") or info.get("Help") or ""),
                "about": str(info.get("Help") or ""),
                "tokens": _tokens(syntax),
            })
    _INDEX.update(key=key, items=items)
    return items


def _candidates(name):
    wanted = _norm(str(name).lstrip(client.CMD))
    if not wanted:
        return []
    return [i for i, item in enumerate(_index()) if _norm(item["name"]) == wanted]


def _resolve(name):
    found = _candidates(name)
    return found[0] if found else None


def _resolve_make(name, values):
    found = _candidates(name)
    if not found:
        return None
    items = _index()
    if not values:
        flat = [i for i in found if not items[i]["tokens"]]
        if flat:
            return flat[0]
    exact = [i for i in found if len(items[i]["tokens"]) == len(values)]
    if exact:
        return exact[0]
    return min(found, key=lambda i: (len(items[i]["tokens"]), i))


def _meaning(item, token):
    inputs = item["details"].get("Input") or {}
    inner = token[1:-1] if token[:1] in "<[" and token[-1:] in ">]" else token
    variants = (token, inner, f"<{inner}>", f"[{inner}]")
    for variant in variants:
        if variant in inputs:
            return str(inputs[variant])
    for key, value in inputs.items():
        if str(key).strip("<>[]").casefold() == inner.casefold():
            return str(value)
    guessed = {
        "on-off": "on or off", "text": "Text To Send", "link": "A Link Or URL",
        "query": "Search words", "name": "A Name", "username": "A Username",
        "id": "A Numeric ID", "user": "A User", "count": "A Number", "number": "A Number",
    }
    low = inner.lower()
    for key, value in guessed.items():
        if key in low:
            return value
    return ""


def _split_args(text):
    parts = re.findall(r'"([^"]*)"|\'([^\']*)\'|(\S+)', str(text))
    return [next(group for group in part if group) for part in parts]


def _search(query):
    words = re.findall(r"[a-z0-9]+|[\u0600-\u06ff]+", str(query).lower())
    terms = []
    for word in words:
        if word in STOP:
            continue
        extra = SYNONYMS.get(word, "").split()
        terms.append([word] + extra)
    items = _index()
    if not terms:
        return []
    scored = []
    for i, item in enumerate(items):
        name = item["name"].lower()
        flat_name = _norm(item["name"] + " " + item["plugin"])
        help_text = item["help"].lower()
        syntax = item["syntax"].lower()
        meanings = " ".join(
            f"{token} {_meaning(item, token)}" for token in item["tokens"]).lower()
        total = 0
        matched = 0
        for group in terms:
            best = 0
            for word in group:
                if word == name:
                    best = max(best, 120)
                elif word and word in flat_name:
                    best = max(best, 40 if len(word) > 2 else 22)
                elif word in syntax:
                    best = max(best, 26)
                elif word in meanings:
                    best = max(best, 18)
                elif len(word) > 2 and word in help_text:
                    best = max(best, 10)
                elif len(word) > 2 and word in item["about"].lower():
                    best = max(best, 3)
            total += best
            if best:
                matched += 1
        if total:
            scored.append((total * matched / len(terms), i))
    if scored:
        scored.sort(key=lambda pair: (-pair[0], items[pair[1]]["syntax"].casefold()))
        return [i for _score, i in scored[:30]]
    close = get_close_matches(str(query).strip().lower(), [item["name"].lower() for item in items],
                              n=8, cutoff=0.42)
    result = []
    for name in close:
        for i in _candidates(name):
            if i not in result:
                result.append(i)
    return result[:20]


# ------------------------------------------------------------------ context
def _kind_of(message):
    for kind, attrs in (("photo", ("photo",)), ("gif", ("animation",)), ("video", ("video", "video_note")),
                        ("audio", ("audio",)), ("voice", ("voice",)), ("sticker", ("sticker",)),
                        ("file", ("document",)), ("user", ("contact",))):
        if any(getattr(message, attr, None) for attr in attrs):
            return kind
    text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    if re.search(r"https?://|t\.me/", text):
        return "link"
    if re.fullmatch(r"@\w{4,}", text.strip()):
        return "user"
    return "text" if text else "none"


def _context(event):
    message = getattr(event, "reply_message", None)
    ctx = {"chat": _int(getattr(event, "chat_id", 0)), "user": 0, "kind": "none",
           "username": "", "link": "", "text": ""}
    if not message:
        return ctx
    ctx["kind"] = _kind_of(message)
    sender = getattr(message, "sender_id", None) or getattr(getattr(message, "from_user", None), "id", 0)
    ctx["user"] = _int(sender)
    from_user = getattr(message, "from_user", None)
    ctx["username"] = str(getattr(from_user, "username", None) or "")
    text = getattr(message, "text", None) or getattr(message, "caption", None) or ""
    link = re.search(r"https?://\S+|t\.me/\S+", text)
    if link:
        ctx["link"] = link.group(0)[:120]
    ctx["text"] = text[:80]
    return ctx


def _remember_ctx(owner, ctx):
    _CTX[owner] = ctx
    _CTX.move_to_end(owner)
    while len(_CTX) > 500:
        _CTX.popitem(last=False)


def _ctx_line(ctx):
    if not ctx:
        return "none"
    parts = []
    if ctx.get("kind") and ctx["kind"] != "none":
        parts.append(f"a {ctx['kind']} Message")
    if ctx.get("username"):
        parts.append(f"@{ctx['username']}")
    elif ctx.get("user"):
        parts.append(f"User `{ctx['user']}`")
    if ctx.get("link"):
        parts.append("A Link")
    if ctx.get("chat"):
        parts.append(f"Chat `{ctx['chat']}`")
    return ", ".join(parts) or "none"


# ------------------------------------------------------------------ composer
def _suggestions(token, ctx):
    inner = token[1:-1] if token[:1] in "<[" and token[-1:] in ">]" else token
    low = token.lower()
    opts = []

    def add(value):
        value = str(value or "").strip()
        if value and value not in opts:
            opts.append(value)

    if "|" in inner:
        for part in inner.split("|"):
            add(part.strip())
    if "on-off" in inner.lower() or "on/off" in inner.lower():
        add("on")
        add("off")
    if "chat" in low and ctx.get("chat"):
        add(str(ctx["chat"]))
    if "username" in low and ctx.get("username"):
        add("@" + str(ctx["username"]))
    elif "user" in low and ctx.get("user"):
        add(str(ctx["user"]))
    if ("link" in low or "url" in low) and ctx.get("link"):
        add(ctx["link"])
    if not opts:
        if ctx.get("chat"):
            add(str(ctx["chat"]))
        if ctx.get("user"):
            add(str(ctx["user"]))
        if ctx.get("username"):
            add("@" + str(ctx["username"]))
        if ctx.get("link"):
            add(ctx["link"])
    return opts


def _initial_values(tokens, ctx):
    values = {}
    for token in tokens:
        low = token.lower()
        if "chat" in low and ctx.get("chat"):
            values[token] = str(ctx["chat"])
        elif ("link" in low or "url" in low) and ctx.get("link"):
            values[token] = ctx["link"]
        elif "username" in low and ctx.get("username"):
            values[token] = "@" + str(ctx["username"])
        elif "user" in low and ctx.get("user"):
            values[token] = str(ctx["user"])
    return values


def _next_value(token, current, ctx):
    cycle = [""] + _suggestions(token, ctx)
    if current and current not in cycle:
        cycle.append(current)
    try:
        position = cycle.index(current)
    except ValueError:
        position = -1
    return cycle[(position + 1) % len(cycle)]


def _compose(item, values):
    text = item["syntax"].replace("{CMD}", client.CMD)
    missing = []
    for token in item["tokens"]:
        value = values.get(token)
        if value:
            text = text.replace(token, str(value))
        elif token.startswith("<"):
            missing.append(token)
    return text, missing


def _new_draft(item_index, ctx, values=None):
    item = _index()[item_index]
    token = secrets.token_hex(3)
    _DRAFTS[token] = {
        "item": item_index,
        "values": dict(values) if values is not None else _initial_values(item["tokens"], ctx or {}),
        "ctx": dict(ctx or {}),
    }
    _DRAFTS.move_to_end(token)
    while len(_DRAFTS) > 300:
        _DRAFTS.popitem(last=False)
    return token


def _warn(item):
    text = " ".join([item["name"], item["syntax"], item["help"]]).lower()
    words = ("delete", "clean", "clear", "block", "ban", "kick", "mute", "leave", "remove",
             "reset", "logout", "purge", "wipe", "drop")
    hit = next((word for word in words if re.search(r"\b" + word, text)), "")
    return f"⚠️ This Command Can Change Or Remove Data ({hit}). Read The Effect Before Sending." if hit else ""


# ------------------------------------------------------------------ storage
def _recent(app):
    value = app.DB.get_key(RECENT)
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _recent_add(app, item):
    recent = _recent(app)
    syntax = item["syntax"]
    if syntax in recent:
        recent.remove(syntax)
    recent.insert(0, syntax)
    app.DB.set_key(RECENT, recent[:12])


def _progress(app):
    value = app.DB.get_key(PROGRESS)
    return value if isinstance(value, dict) else {}


def _done(app, pb_id):
    value = _progress(app).get(pb_id)
    return [str(slug) for slug in value if isinstance(slug, str)] if isinstance(value, list) else []


def _set_done(app, pb_id, slugs):
    progress = dict(_progress(app))
    progress[pb_id] = list(dict.fromkeys(slugs))
    app.DB.set_key(PROGRESS, progress)


def _remember_query(title, ids):
    token = secrets.token_hex(3)
    _QUERIES[token] = (title, list(ids))
    _QUERIES.move_to_end(token)
    while len(_QUERIES) > 200:
        _QUERIES.popitem(last=False)
    return token


def _resolved_steps(pb_id):
    playbook = PLAYBOOKS.get(pb_id)
    if not playbook:
        return []
    items = _index()
    steps = []
    for slug, cmd_name, title, instruction, example in playbook["steps"]:
        index = _resolve(cmd_name)
        if index is None:
            continue
        steps.append({
            "slug": slug, "cmd": cmd_name, "title": title, "instruction": instruction,
            "example": example.replace("{CMD}", client.CMD), "index": index, "item": items[index],
        })
    return steps


def _playbook_known(app, pb_id):
    steps = _resolved_steps(pb_id)
    valid = {step["slug"] for step in steps}
    return steps, [slug for slug in _done(app, pb_id) if slug in valid]


# ------------------------------------------------------------------ views
def _btn(o, label, action, *args, style="primary"):
    data = f"TP:{o}:H3:{action}"
    for arg in args:
        data += f":{arg}"
    return Button.inline(label[:60], data=data, style=style)


def _grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def _foot(o, *middle):
    rows = list(middle)
    rows.append([_btn(o, "⌂ Home", "home"), _btn(o, "✕ Close", "close", style="danger")])
    return rows


def _bar(done, total, length=10):
    filled = max(0, min(length, round(done / total * length))) if total else 0
    return "▰" * filled + "▱" * (length - filled)


def view_home(app, o):
    items = _index()
    plugins = {item["plugin"] for item in items}
    ctx = _CTX.get(o, {})
    progress = _progress(app)
    total_steps = done_steps = 0
    for pb_id in PLAYBOOKS:
        steps, done = _playbook_known(app, pb_id)
        total_steps += len(steps)
        done_steps += len(done)
    touched = sum(1 for pb_id in PLAYBOOKS if _done(app, pb_id))
    percent = round(done_steps / total_steps * 100) if total_steps else 0
    lines = [
        "**HELP 3 · WORKBENCH**",
        "From Reading Docs To Sending The Right Command.",
        "",
        f"Commands: **{len(items)}** · Plugins: **{len(plugins)}**",
        f"Context: {_ctx_line(ctx)}",
        f"Playbooks: **{touched}/{len(PLAYBOOKS)}** Started · **{done_steps}/{total_steps}** Steps",
        f"{_bar(done_steps, total_steps)}  {percent}%",
    ]
    if ctx.get("kind") not in (None, "", "none"):
        lines.append(f"Reply Context Captured; Open A Command And Tap Compose To Pre-fill It.")
    lines += ["", f"Build By Hand: `{client.CMD}Help3 Make <command> <values>`"]
    rows = [
        [_btn(o, f"🎬 Playbooks ({len(PLAYBOOKS)})", "pbs", style="success"),
         _btn(o, "🧭 Progress", "prg")],
    ]
    recent = []
    for syntax in _recent(app):
        index = next((i for i, item in enumerate(items) if item["syntax"] == syntax), None)
        if index is not None:
            recent.append(index)
        if len(recent) >= 3:
            break
    if recent:
        lines += ["", "**Recent Commands**"]
        for index in recent:
            lines.append(f"• `{items[index]['syntax'].replace('{CMD}', client.CMD)}`")
        rows += _grid([_btn(o, f"↺ {items[i]['name']}", "cmd", i) for i in recent])
    rows.append([Button.switch_inline("🔎 Find A Command", query="H3F ", same_peer=True)])
    rows.append([_btn(o, "⟳ Refresh", "home"), _btn(o, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_list(app, o, token, page=0):
    if token not in _QUERIES:
        return None
    title, ids = _QUERIES[token]
    items = _index()
    ids = [i for i in ids if 0 <= i < len(items)]
    pages = max(1, (len(ids) + PAGE - 1) // PAGE)
    page = max(0, min(_int(page), pages - 1))
    chunk = ids[page * PAGE:(page + 1) * PAGE]
    lines = [f"**{title}**", f"Page {page + 1}/{pages} · {len(ids)} Command(s)", ""]
    buttons = []
    for number, index in enumerate(chunk, page * PAGE + 1):
        item = items[index]
        syntax = item["syntax"].replace("{CMD}", client.CMD)
        lines.append(f"**{number}.** `{syntax}`")
        if item["help"]:
            lines.append(item["help"][:130])
        lines.append("")
        buttons.append(_btn(o, f"{number}. {item['name']}", "cmd", index))
    if not chunk:
        lines.append("Nothing Matched. Try Other Words Or Ask `.Help2`.")
    rows = _grid(buttons)
    nav = []
    if page > 0:
        nav.append(_btn(o, "‹ Prev", "lst", token, page - 1))
    nav.append(_btn(o, f"{page + 1}/{pages}", "lst", token, page))
    if page < pages - 1:
        nav.append(_btn(o, "Next ›", "lst", token, page + 1))
    rows.append(nav)
    return "\n".join(lines)[:3900], _foot(o, *rows)


def _cmd_text(index):
    items = _index()
    if not 0 <= index < len(items):
        raise IndexError(index)
    item = items[index]
    details = item["details"]
    syntax = item["syntax"].replace("{CMD}", client.CMD)
    lines = [
        f"**{client.CMD}{item['name']}**",
        item["help"],
        f"Plugin: **{item['plugin']}**",
        "",
        "**Syntax** (Tap To Copy)",
        f"`{syntax}`",
    ]
    if item["tokens"]:
        lines.append("")
        lines.append("**Placeholders**")
        for token in item["tokens"]:
            meaning = _meaning(item, token)
            required = "required" if token.startswith("<") else "optional"
            lines.append(f"• `{token}` ({required})" + (f" — {meaning}" if meaning else ""))
    needs = details.get("Reply")
    if needs:
        lines += ["", "↩️ **Reply To:** " + " or ".join(map(str, needs))]
    if details.get("Getid"):
        lines.append("👤 Can Target A User By Reply, ID Or Username.")
    if details.get("Note"):
        lines.append(f"📌 {details['Note']}")
    if details.get("Vars"):
        vars_ = " ".join(map(str, list(details["Vars"])[:20]))
        lines.append(f"**֍ Variables:** {vars_}")
    warning = _warn(item)
    if warning:
        lines += ["", warning]
    siblings = [other["name"] for other in items
                if other["plugin"] == item["plugin"] and other["syntax"] != item["syntax"]]
    siblings = list(dict.fromkeys(siblings))[:6]
    if siblings:
        lines += ["", "**֍ Goes With:** " + ", ".join(f"`{name}`" for name in siblings)]
    return "\n".join(lines)[:3900]


def view_cmd(app, o, index):
    items = _index()
    if not 0 <= index < len(items):
        raise IndexError(index)
    item = items[index]
    _recent_add(app, item)
    rows = []
    if item["tokens"]:
        rows.append([_btn(o, "🎛 Compose With Context", "cmp", index, style="success")])
    rows.append([_btn(o, "🎬 Playbooks", "pbs"), _btn(o, "⌂ Home", "home")])
    rows.append([_btn(o, "✕ Close", "close", style="danger")])
    return _cmd_text(index), rows


def view_composer(app, o, token):
    draft = _DRAFTS.get(token)
    if not draft:
        raise ValueError("draft")
    index = draft["item"]
    items = _index()
    if not 0 <= index < len(items):
        raise IndexError(index)
    item = items[index]
    values = draft["values"]
    ctx = draft.get("ctx") or _CTX.get(o, {})
    composed, missing = _compose(item, values)
    lines = [
        f"**COMPOSER · `{client.CMD}{item['name']}`**",
        item["help"][:160],
        "",
        "**Command** (Tap To Copy)",
        f"`{composed}`",
        "",
    ]
    if missing:
        lines.append("**֍ Still Needed:** " + ", ".join(f"`{token}`" for token in missing))
    else:
        lines.append("✅ Complete. Tap The Command Above To Copy It, Then Send It.")
    lines.append(f"Context: {_ctx_line(ctx)}")
    if item["tokens"]:
        lines += ["", "**Fill Values** — Tap A Placeholder To Cycle The Available Values."]
        for tok in item["tokens"]:
            current = values.get(tok)
            meaning = _meaning(item, tok)
            shown = f"**{current}**" if current else "not set"
            lines.append(f"• `{tok}` = {shown}" + (f" — {meaning}" if meaning else ""))
    warning = _warn(item)
    if warning:
        lines += ["", warning]
    rows = []
    for i, tok in enumerate(item["tokens"][:8]):
        current = values.get(tok) or "not set"
        label = f"↻ {tok[:18]} = {str(current)[:24]}"
        rows.append([_btn(o, label, "fil", token, i)])
    if item["tokens"]:
        rows.append([_btn(o, "⟳ Reset From Context", "crs", token),
                     _btn(o, "↩ Command Card", "cmd", index)])
    else:
        rows.append([_btn(o, "↩ Command Card", "cmd", index)])
    rows.append([_btn(o, "🎬 Playbooks", "pbs"), _btn(o, "⌂ Home", "home")])
    rows.append([_btn(o, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_playbooks(app, o):
    lines = ["**PLAYBOOKS**", "Guided Multi-step Tasks Built From The Commands Installed Right Now.", ""]
    buttons = []
    for pb_id, playbook in PLAYBOOKS.items():
        steps, done = _playbook_known(app, pb_id)
        if not steps:
            continue
        lines.append(f"**{playbook['title']}** · {len(done)}/{len(steps)}")
        lines.append(playbook["summary"])
        lines.append("")
        buttons.append(_btn(o, f"{playbook['title']} · {len(done)}/{len(steps)}", "pbd", pb_id,
                             style="success" if done else "primary"))
    rows = _grid(buttons, 2)
    rows.append([_btn(o, "🧭 Progress", "prg"), _btn(o, "⌂ Home", "home")])
    rows.append([_btn(o, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_playbook(app, o, pb_id):
    if pb_id not in PLAYBOOKS:
        raise KeyError(pb_id)
    playbook = PLAYBOOKS[pb_id]
    steps, done = _playbook_known(app, pb_id)
    done_set = set(done)
    next_step = next((step for step in steps if step["slug"] not in done_set), None)
    lines = [
        f"**{playbook['title']}**",
        playbook["summary"],
        "",
        f"{_bar(len(done_set), len(steps))}  {len(done_set)}/{len(steps)} Steps Done",
        "",
    ]
    if next_step:
        lines.append(f"**֍ Next:** {next_step['title']}")
    else:
        lines.append("**֍ All Steps Are Complete.**")
    lines.append("")
    for number, step in enumerate(steps, 1):
        mark = "✅" if step["slug"] in done_set else "⬜"
        lines.append(f"{mark} **{number}. {step['title']}**")
        lines.append(f"   {step['instruction']}")
        lines.append(f"   `{step['example']}`")
        lines.append("")
    lines.append("Tap A Command In Step Details To Open It And Compose The Arguments.")
    rows = []
    if next_step:
        slug = next_step["slug"]
        number = next((i for i, step in enumerate(steps, 1) if step["slug"] == slug), 1)
        rows.append([
            _btn(o, f"▶ Open Step {number}", "cmd", next_step["index"], style="success"),
            _btn(o, f"✓ Step {number} Done", "pbt", pb_id, slug, style="success"),
        ])
    else:
        rows.append([_btn(o, "↺ Restart Playbook", "pbr", pb_id)])
    if done:
        rows.append([_btn(o, "↩ Undo Last Done", "pbu", pb_id),
                     _btn(o, "↺ Restart All", "pbr", pb_id, style="danger")])
    rows.append([_btn(o, "‹ Playbooks", "pbs"), _btn(o, "🧭 Progress", "prg")])
    rows.append([_btn(o, "⌂ Home", "home"), _btn(o, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


def view_progress(app, o):
    lines = ["**PROGRESS**", "Where You Are In Every Playbook.", ""]
    buttons = []
    for pb_id, playbook in PLAYBOOKS.items():
        steps, done = _playbook_known(app, pb_id)
        if not steps:
            continue
        done_set = set(done)
        next_step = next((step for step in steps if step["slug"] not in done_set), None)
        lines.append(f"**{playbook['title']}**")
        lines.append(f"{_bar(len(done_set), len(steps))}  {len(done_set)}/{len(steps)}")
        lines.append("Next: " + (next_step["title"] if next_step else "completed"))
        lines.append("")
        buttons.append(_btn(o, f"{playbook['title']} · {len(done_set)}/{len(steps)}", "pbd", pb_id))
    rows = _grid(buttons, 2)
    rows.append([_btn(o, "🎬 Playbooks", "pbs"), _btn(o, "⌂ Home", "home")])
    rows.append([_btn(o, "✕ Close", "close", style="danger")])
    return "\n".join(lines)[:3900], rows


# ------------------------------------------------------------------ routing
def _route(app, owner, action, args):
    items = _index()
    if action == "home":
        return (*view_home(app, owner), "")
    if action == "pbs":
        return (*view_playbooks(app, owner), "")
    if action == "pbd":
        return (*view_playbook(app, owner, args[0]), "")
    if action == "pbt":
        pb_id, slug = args[0], args[1]
        steps, done = _playbook_known(app, pb_id)
        if slug not in {step["slug"] for step in steps}:
            raise ValueError("step")
        if slug in done:
            done.remove(slug)
        else:
            done.append(slug)
        _set_done(app, pb_id, done)
        return (*view_playbook(app, owner, pb_id), "Progress Saved")
    if action == "pbu":
        pb_id = args[0]
        steps, done = _playbook_known(app, pb_id)
        if not done:
            raise ValueError("done")
        done.pop()
        _set_done(app, pb_id, done)
        return (*view_playbook(app, owner, pb_id), "Last Step Undone")
    if action == "pbr":
        pb_id = args[0]
        if pb_id not in PLAYBOOKS:
            raise KeyError(pb_id)
        _set_done(app, pb_id, [])
        return (*view_playbook(app, owner, pb_id), "Playbook Restarted")
    if action == "prg":
        return (*view_progress(app, owner), "")
    if action == "cmd":
        index = _int(args[0], -1)
        return (*view_cmd(app, owner, index), "")
    if action == "cmp":
        index = _int(args[0], -1)
        if not 0 <= index < len(items):
            raise IndexError(index)
        ctx = _CTX.get(owner, {})
        token = _new_draft(index, ctx)
        _recent_add(app, items[index])
        return (*view_composer(app, owner, token), "")
    if action == "fil":
        draft_token, number = args[0], _int(args[1])
        draft = _DRAFTS.get(draft_token)
        if not draft:
            raise ValueError("draft")
        item = items[draft["item"]]
        token = item["tokens"][number]
        current = draft["values"].get(token, "")
        ctx = draft.get("ctx") or _CTX.get(owner, {})
        value = _next_value(token, current, ctx)
        if value:
            draft["values"][token] = value
        else:
            draft["values"].pop(token, None)
        return (*view_composer(app, owner, draft_token), f"{token} = {value or 'Not Set'}")
    if action == "crs":
        draft_token = args[0]
        draft = _DRAFTS.get(draft_token)
        if not draft:
            raise ValueError("draft")
        item = items[draft["item"]]
        ctx = draft.get("ctx") or _CTX.get(owner, {})
        draft["values"] = _initial_values(item["tokens"], ctx)
        return (*view_composer(app, owner, draft_token), "Reset From Context")
    if action == "lst":
        token = args[0]
        if token not in _QUERIES:
            raise ValueError("list")
        result = view_list(app, owner, token, _int(args[1]) if len(args) > 1 else 0)
        if not result:
            raise ValueError("list")
        return (*result, "")
    return (*view_home(app, owner), "")


@client.Callback(data=r"^TP:(\d+):H3:([a-z]+)((?::[A-Za-z0-9_-]+)*)$")
async def help3_callback(event):
    owner = int(event.data_match.group(1))
    action = str(event.data_match.group(2))
    args = [part for part in str(event.data_match.group(3)).split(":") if part]
    if action == "close":
        return await event.edit(f"**֍ Workbench Closed. Send {client.CMD}Help3 To Reopen It.**")
    try:
        text, rows, toast = _route(event.user, owner, action, args)
    except (IndexError, ValueError, KeyError, TypeError):
        return await event.answer("This Button Is Out Of Date. Open Help3 Again.", alert=True)
    if toast:
        await event.answer(toast)
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^H3(?::([a-z]+))?(?::([A-Za-z0-9_-]+))?$")
async def help3_inline(event):
    kind = event.pattern_match.group(1) or "home"
    arg = event.pattern_match.group(2) or ""
    app, owner = event.user, event.sender_id
    try:
        if kind == "list" and arg in _QUERIES:
            result = view_list(app, owner, arg, 0) or view_home(app, owner)
            text, rows = result
        elif kind == "playbooks":
            text, rows = view_playbooks(app, owner)
        elif kind == "playbook" and arg in PLAYBOOKS:
            text, rows = view_playbook(app, owner, arg)
        elif kind == "progress":
            text, rows = view_progress(app, owner)
        elif kind == "cmd":
            text, rows = view_cmd(app, owner, _int(arg, -1))
        else:
            text, rows = view_home(app, owner)
    except (IndexError, KeyError, ValueError):
        text, rows = view_home(app, owner)
    await event.answer([event.builder.article("Help 3 Workbench", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern=r"^H3F(?:\s+(.*))?$")
async def help3_search_inline(event):
    query = (event.pattern_match.group(1) or "").strip()
    app, owner = event.user, event.sender_id
    items = _index()
    indices = _search(query) if query else []
    results = []
    for index in indices[:20]:
        item = items[index]
        syntax = item["syntax"].replace("{CMD}", client.CMD)
        buttons = []
        if item["tokens"]:
            buttons.append([_btn(owner, "🎛 Compose With Context", "cmp", index)])
        buttons.append([_btn(owner, "🎬 Playbooks", "pbs"), _btn(owner, "⌂ Home", "home")])
        results.append(event.builder.article(
            syntax, text=_cmd_text(index), buttons=buttons, description=item["help"][:90]))
    if not results:
        text, rows = view_home(app, owner) if not query else (
            f"**No Command Matches**\n\n`{query[:120]}`\n\nTry Fewer Words, Or Ask `{client.CMD}Help2` In A Sentence.",
            _foot(owner, [_btn(owner, "🎬 Playbooks", "pbs")]),
        )
        results.append(event.builder.article("Help 3", text=text, buttons=rows))
    await event.answer(results, cache_time=0)


# ------------------------------------------------------------------ command
def _make_reply(app, rest, ctx):
    parts = _split_args(rest)
    if not parts:
        return f"Use: `{client.CMD}Help3 Make <command> <values>`"
    name = parts[0].lstrip(client.CMD)
    values_list = parts[1:]
    index = _resolve_make(name, values_list)
    if index is None:
        matches = _search(name)
        if matches:
            items = _index()
            suggestions = ", ".join(f"`{items[i]['name']}`" for i in matches[:6])
            return f"No Command Named `{name}`. Did You Mean: {suggestions}?"
        return f"No Command Named `{name}`."
    items = _index()
    item = items[index]
    values = {}
    for token, value in zip(item["tokens"], values_list):
        values[token] = value
    for token in item["tokens"]:
        if token not in values:
            auto = _initial_values([token], ctx).get(token)
            if auto:
                values[token] = auto
    composed, missing = _compose(item, values)
    _recent_add(app, item)
    lines = [
        f"**{client.CMD}{item['name']}**",
        item["help"],
        "",
        "**Ready Command** (Tap To Copy)",
        f"`{composed}`",
    ]
    if missing:
        lines += ["", "**֍ Still Needed:** " + ", ".join(f"`{token}`" for token in missing)]
        lines.append(f"Add Them In Order: `{client.CMD}Help3 Make {item['name']} <values>`")
    else:
        lines += ["", "Everything Is Filled. Send It When Ready."]
    if item["tokens"]:
        meanings = [f"`{token}`" + (f" — {_meaning(item, token)}" if _meaning(item, token) else "")
                    for token in item["tokens"]]
        lines += ["", "Placeholders: " + " · ".join(meanings)]
    warning = _warn(item)
    if warning:
        lines += ["", warning]
    return "\n".join(lines)[:3900]


def _match_playbook(text):
    wanted = _norm(text)
    if not wanted:
        return None
    for pb_id, playbook in PLAYBOOKS.items():
        if _norm(pb_id) == wanted or wanted in _norm(playbook["title"]):
            return pb_id
    return None


async def _open_inline(app, event, query):
    await event.edit(client.STRINGS["wait"])
    try:
        result = await app.inline_query(client.bot.me.username, query)
        if not result:
            return await event.edit("**֍ The Helper Bot Returned No Result.**")
        if event.is_reply:
            await result[0].click(event.chat_id, reply_to=event.reply_message.id)
        else:
            await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        fallback = f"**֍ Could Not Open The Workbench:** {str(exc)[:140]}\nOpen It With `{client.CMD}Help3`."
        await event.edit(fallback)


@client.Command(command=r"Help3(?:\s+([\s\S]+))?")
async def help3(event):
    query = (event.pattern_match.group(1) or "").strip()
    app, owner = event.client, event.sender_id
    ctx = _context(event)
    _remember_ctx(owner, ctx)
    if query:
        word, _, rest = query.partition(" ")
        word, rest = word.lower(), rest.strip()
        if word == "make" and rest:
            return await event.edit(themed(_make_reply(app, rest, ctx)))
        if word == "play" and rest:
            pb_id = _match_playbook(rest)
            if not pb_id:
                listing = ", ".join(f"`{pb}`" for pb in PLAYBOOKS)
                return await event.edit(f"**֍ Unknown Playbook. Try One Of: {listing}**")
            playbook = PLAYBOOKS[pb_id]
            return await _open_inline(app, event, f"H3:playbook:{pb_id}")
        if word in ("playbooks", "tours"):
            return await _open_inline(app, event, "H3:playbooks")
        if word in ("progress", "status"):
            return await _open_inline(app, event, "H3:progress")
        matches = _search(query)
        if not matches:
            return await event.edit(
                f"**֍ Nothing Matches `{query[:100]}`.**\nTry `{client.CMD}Help3` To Browse Playbooks "
                f"Or `{client.CMD}Help2 {query[:80]}` To Ask In A Sentence.")
        token = _remember_query(f"Matches For: {query[:60]}", matches)
        return await _open_inline(app, event, f"H3:list:{token}")
    return await _open_inline(app, event, "H3:home")
