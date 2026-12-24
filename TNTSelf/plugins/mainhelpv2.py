"""Help 2: a command finder that starts from your situation.

Help 1 is a catalogue: categories, then plugins, then command lists.
Help 2 has no categories and no plugin pages. It answers "what can I do now?":

* reply to a message and it shows only the commands that work on that content;
* ask in plain English or Persian and it ranks matching commands;
* every command has its own card with a copy-ready example;
* it tracks what you have explored and suggests things you have never tried.
"""
from __future__ import annotations

import random
import re
import secrets
from collections import OrderedDict
from difflib import SequenceMatcher

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Help2"
__INFO__ = {
    "Help": "Find Commands By Situation Or By Asking A Question.",
    "Commands": {
        "{CMD}Help2": {"Help": "Reply To A Message To See What You Can Do With It, Or Open The Finder."},
        "{CMD}Help2 <question>": {"Help": "Ask In Your Own Words (English Or Persian).",
                                  "Input": {"<question>": "For Example: Download A Song"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

SEEN = "HELP2_SEEN"
PAGE = 6

# content kind -> (label, words that show a command works on it)
KINDS = OrderedDict(
    photo=("🖼 A Photo", ("photo", "image", "picture")),
    video=("🎬 A Video", ("video",)),
    audio=("🎵 Music Or Audio", ("music", "audio", "song")),
    voice=("🎙 A Voice Message", ("voice",)),
    gif=("🎞 A GIF", ("gif",)),
    sticker=("🧩 A Sticker", ("sticker",)),
    file=("📄 A File", ("file", "document", "pdf", "zip")),
    text=("📝 Some Text", ("text", "word", "message")),
    link=("🔗 A Link", ("link", "url")),
    user=("👤 A Person", ("user", "contact", "profile")),
    chat=("👥 A Group Or Channel", ("chat", "group", "channel", "member")),
    none=("✨ Nothing, Just Me", ()),
)

# goal -> (label, words in command name / help text)
GOALS = OrderedDict(
    get=("⬇️ Download", ("down", "download", "get", "save")),
    make=("🛠 Edit Or Convert", ("convert", "edit", "trim", "cut", "crop", "rotate", "flip", "resize", "filter", "add", "make", "create", "to")),
    find=("🔎 Search", ("search", "find", "look")),
    know=("ℹ️ Get Information", ("info", "show", "list", "status", "check", "id", "count", "price")),
    guard=("🛡 Protect", ("block", "ban", "mute", "lock", "anti", "spam", "privacy", "delete", "clean", "kick")),
    auto=("🤖 Automate", ("auto", "on-off", "mode", "schedule", "every", "timer", "set", "reply")),
    play=("🎲 Have Fun", ("game", "play", "random", "fun", "poem", "love", "duel")),
)

# Persian and everyday words -> words used in the command help
SYNONYMS = {
    "دانلود": "download", "بگیر": "download get", "آهنگ": "music song audio", "اهنگ": "music song audio",
    "موزیک": "music song audio", "خواننده": "artist singer music", "متن": "text lyrics", "عکس": "photo image",
    "تصویر": "photo image", "والپیپر": "wallpaper photo", "فیلم": "video movie", "ویدیو": "video", "ویدئو": "video",
    "صدا": "voice audio", "ویس": "voice", "استیکر": "sticker", "گیف": "gif", "فایل": "file document",
    "لینک": "link url", "ترجمه": "translate", "ساعت": "time clock", "زمان": "time timer", "تاریخ": "date",
    "اسم": "name", "نام": "name", "بیو": "bio", "پروفایل": "profile", "کاربر": "user", "گروه": "group chat",
    "کانال": "channel", "حذف": "delete clean remove", "پاک": "delete clean", "مسدود": "block ban",
    "بن": "ban", "سکوت": "mute", "قفل": "lock", "اسپم": "spam", "بازی": "game", "قیمت": "price",
    "ارز": "currency price", "طلا": "gold price", "دلار": "currency price", "هوا": "weather",
    "جستجو": "search", "سرچ": "search", "پیدا": "search find", "ساخت": "create make", "تبدیل": "convert",
    "برش": "trim cut", "خودکار": "auto automatic", "پاسخ": "reply answer", "منشی": "offline reply monshi",
    "پیام": "message", "ذخیره": "save", "فوروارد": "forward", "یادآوری": "remind", "یادداشت": "note",
    "رمز": "password", "آیدی": "id", "ایدی": "id", "فونت": "font style", "لوگو": "logo", "کیفیت": "quality",
    "song": "music audio", "picture": "photo image", "remove": "delete clean", "singer": "artist music",
}
STOP = {"a", "an", "the", "to", "of", "my", "i", "how", "do", "can", "want", "and", "or", "in", "on", "is",
        "me", "it", "this", "that", "for", "from", "with", "کنم", "کن", "میخوام", "میخام", "چطور", "چطوری",
        "یک", "یه", "را", "رو", "از", "به", "با", "در", "و"}

_QUERIES = OrderedDict()   # token -> (title, command ids)
_INDEX = {"size": None, "items": []}


# ------------------------------------------------------------------ command index
def _name(syntax):
    head = syntax.replace("{CMD}", "").strip()
    return re.split(r"[\s<\[(]", head, 1)[0]


def _index():
    size = sum(len(i.get("Commands") or {}) for i in client.HELP.values() if isinstance(i, dict))
    if _INDEX["size"] == size:
        return _INDEX["items"]
    items = []
    for plugin in sorted(client.HELP, key=str.casefold):
        info = client.HELP[plugin]
        if not isinstance(info, dict):
            continue
        for syntax, details in (info.get("Commands") or {}).items():
            details = details if isinstance(details, dict) else {"Help": str(details or "")}
            items.append({
                "plugin": plugin, "syntax": syntax, "name": _name(syntax), "details": details,
                "help": str(details.get("Help") or info.get("Help") or ""),
                "about": str(info.get("Help") or ""),
            })
    for item in items:
        item["kinds"] = _kinds_of(item)
    _INDEX.update(size=size, items=items)
    return items


def _words(text):
    """Split free text and CamelCase command names into lowercase words."""
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(text))
    return set(re.findall(r"[a-z0-9]+|[\u0600-\u06ff]+", text.lower()))


def _kinds_of(item):
    details, syntax = item["details"], item["syntax"].lower()
    found = set()
    reply = [str(r).lower() for r in (details.get("Reply") or [])]
    aliases = {"music": "audio", "media": ("photo", "video", "audio", "file"), "message": "text"}
    for value in reply:
        mapped = aliases.get(value, value)
        found.update([mapped] if isinstance(mapped, str) else mapped)
    text = item["help"].lower()
    if "repl" in text:
        for kind, (_label, words) in KINDS.items():
            if any(w in text for w in words):
                found.add(kind)
    if re.search(r"<[^>]*(link|url)[^>]*>", syntax):
        found.add("link")
    if details.get("Getid") or re.search(r"<[^>]*(user|userid)[^>]*>", syntax):
        found.add("user")
    if re.search(r"\b(this chat|group|channel|members?)\b", text):
        found.add("chat")
    if not found and "<" not in syntax and not reply:
        found.add("none")
    return found


def _score(item, terms):
    name, help_, about = _words(item["name"] + " " + item["plugin"]), _words(item["help"]), _words(item["about"])
    flat = (item["name"] + item["plugin"]).lower().replace(" ", "")
    total, matched = 0.0, 0
    for group in terms:                       # one group per user word, with its synonyms
        best = 0.0
        for word in group:
            if word == item["name"].lower():
                best = max(best, 12)
            elif word in name:
                best = max(best, 6)
            elif len(word) > 2 and word in flat:
                best = max(best, 4)
            elif word in help_:
                best = max(best, 3)
            elif word in about:
                best = max(best, 1)
            elif len(word) > 4 and any(SequenceMatcher(None, word, other).ratio() > 0.8 for other in name | help_):
                best = max(best, 1.5)
        total += best
        matched += bool(best)
    return total * (matched / len(terms)) if terms else 0


def _ask(question):
    terms = []
    for word in re.findall(r"[A-Za-z0-9]+|[\u0600-\u06ff\u200c]+", question.lower()):
        word = word.replace("\u200c", "")
        if word in STOP:
            continue
        terms.append({word, *SYNONYMS.get(word, "").split()})
    items = _index()
    scored = sorted(((_score(item, terms), i) for i, item in enumerate(items)), key=lambda s: (-s[0], s[1]))
    best = scored[0][0] if scored else 0
    return [i for score, i in scored if score > 0 and score >= best * 0.35][:36]


def _for(kind, goal=None):
    result = []
    for i, item in enumerate(_index()):
        if kind not in item["kinds"]:
            continue
        if goal:
            words = _words(item["name"] + " " + item["help"])
            if not words & set(GOALS[goal][1]):
                continue
        result.append(i)
    return result


# ------------------------------------------------------------------ usage
def _runs(name):
    wanted, total = name.casefold(), 0
    for entry in client.COMMANDS.values():
        head = re.match(r"[A-Za-z0-9]+", str(entry.get("command") or ""))
        if head and head.group(0).casefold() == wanted:
            total += entry.get("count", 0)
    return total


def _seen(app):
    value = app.DB.get_key(SEEN)
    return value if isinstance(value, list) else []


def _mark(app, item):
    seen = _seen(app)
    if item["syntax"] not in seen:
        app.DB.set_key(SEEN, (seen + [item["syntax"]])[-600:])


def _remember(title, ids):
    token = secrets.token_hex(3)
    _QUERIES[token] = (title, ids)
    while len(_QUERIES) > 200:
        _QUERIES.popitem(last=False)
    return token


# ------------------------------------------------------------------ views
def _btn(o, label, *parts, style="primary"):
    return Button.inline(label, data=":".join(["TP", str(o), "H2", *map(str, parts)]), style=style)


def _grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def _foot(o):
    return [_btn(o, "✨ Start Over", "home", style="success"), _btn(o, "Close", "close", style="danger")]


def view_home(app, o):
    items, seen = _index(), _seen(app)
    done = sum(1 for item in items if item["syntax"] in seen)
    filled = round(done / len(items) * 10) if items else 0
    text = "\n".join([
        "**WHAT DO YOU HAVE IN YOUR HANDS?**", "",
        "Pick It Below And I Will Show Only What Works On It.",
        f"Or Reply To Any Message With `{client.CMD}Help2`.",
        f"Or Just Ask: `{client.CMD}Help2 Download Music`", "",
        f"Explored: {'▰' * filled}{'▱' * (10 - filled)}  {done}/{len(items)} Commands",
    ])
    rows = _grid([_btn(o, label, "kind", key) for key, (label, _w) in KINDS.items() if _for(key)])
    rows.append([_btn(o, "🎲 Surprise Me", "new", style="success"), _btn(o, "🔥 My Favourites", "top")])
    rows.append([Button.switch_inline("💬 Ask A Question", query="H2A ", same_peer=True)])
    rows.append([_btn(o, "Close", "close", style="danger")])
    return text, rows


def view_kind(app, o, kind):
    label = KINDS[kind][0]
    total = len(_for(kind))
    text = f"**{label.upper()}**\n\n{total} Commands Fit. What Do You Want To Do With It?"
    buttons = []
    for goal, (title, _w) in GOALS.items():
        count = len(_for(kind, goal))
        if count:
            buttons.append(_btn(o, f"{title} · {count}", "goal", kind, goal))
    rows = _grid(buttons)
    rows.append([_btn(o, f"Show All {total}", "all", kind)])
    rows.append(_foot(o))
    return text, rows


def view_list(app, o, token, page=0):
    if token not in _QUERIES:
        return view_home(app, o)
    title, ids = _QUERIES[token]
    items = _index()
    pages = max(1, (len(ids) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))
    chunk = ids[page * PAGE:(page + 1) * PAGE]
    lines = [f"**{title}**", ""]
    buttons = []
    for n, i in enumerate(chunk, page * PAGE + 1):
        item = items[i]
        syntax = item["syntax"].replace("{CMD}", client.CMD)
        lines.append(f"**{n}.** `{syntax}`\n{item['help'][:110]}\n")
        buttons.append(_btn(o, f"{n}. {item['name'][:22]}", "cmd", i, token, page))
    if not chunk:
        lines.append("Nothing Matches. Try Other Words.")
    rows = _grid(buttons)
    nav = []
    if page > 0:
        nav.append(_btn(o, "‹ Back", "list", token, page - 1))
    if page < pages - 1:
        nav.append(_btn(o, f"More ({page + 2}/{pages}) ›", "list", token, page + 1))
    if nav:
        rows.append(nav)
    rows.append(_foot(o))
    return "\n".join(lines)[:3900], rows


def view_cmd(app, o, index, token="0", page=0):
    items = _index()
    item = items[index]
    details = item["details"]
    syntax = item["syntax"].replace("{CMD}", client.CMD)
    _mark(app, item)
    lines = [f"**{client.CMD}{item['name']}**", item["help"], "", "**Type This** (Tap To Copy)", f"`{syntax}`"]
    for placeholder, meaning in (details.get("Input") or {}).items():
        lines.append(f"• `{placeholder}` : {meaning}")
    needs = details.get("Reply")
    if needs:
        lines += ["", "↩️ **Reply To:** " + " or ".join(map(str, needs))]
    if details.get("Getid"):
        lines += ["", "👤 Reply To A Person, Or Add Their ID Or Username."]
    if details.get("Note"):
        lines += ["", f"📌 {details['Note']}"]
    if details.get("Vars"):
        lines += ["", "**֍ Variables:** " + " ".join(map(str, list(details["Vars"])[:25]))]
    runs = _runs(item["name"])
    lines += ["", f"Used {runs} Time(s) Since Restart" if runs else "You Have Not Used This Since The Last Restart."]
    rows = []
    siblings = [i for i, other in enumerate(items) if other["plugin"] == item["plugin"] and i != index]
    if siblings:
        rows.append([_btn(o, f"🔗 Goes With It ({len(siblings)})", "sib", index)])
    if token in _QUERIES:
        rows.append([_btn(o, "‹ Results", "list", token, page)])
    rows.append(_foot(o))
    return "\n".join(lines)[:3900], rows


# ------------------------------------------------------------------ handlers
def _route(app, o, action, args):
    if action == "kind" and args[0] in KINDS:
        return view_kind(app, o, args[0])
    if action == "goal" and args[0] in KINDS and args[1] in GOALS:
        title = f"{KINDS[args[0]][0]} → {GOALS[args[1]][0]}"
        return view_list(app, o, _remember(title, _for(args[0], args[1])))
    if action == "all" and args[0] in KINDS:
        return view_list(app, o, _remember(KINDS[args[0]][0], _for(args[0])))
    if action == "list":
        return view_list(app, o, args[0], int(args[1]))
    if action == "cmd":
        return view_cmd(app, o, int(args[0]), args[1], int(args[2]))
    if action == "sib":
        item = _index()[int(args[0])]
        ids = [i for i, other in enumerate(_index()) if other["plugin"] == item["plugin"]]
        return view_list(app, o, _remember(f"Goes With {client.CMD}{item['name']}", ids))
    if action == "new":
        seen = set(_seen(app))
        fresh = [i for i, item in enumerate(_index()) if item["syntax"] not in seen]
        ids = random.sample(fresh, min(PAGE, len(fresh)))
        return view_list(app, o, _remember("🎲 Things You Have Not Explored", ids))
    if action == "top":
        ranked = sorted(((_runs(item["name"]), i) for i, item in enumerate(_index())), reverse=True)
        ids = [i for runs, i in ranked if runs][:18]
        return view_list(app, o, _remember("🔥 Your Most Used Commands", ids))
    return view_home(app, o)


@client.Callback(data=r"^TP:(\d+):H2:([a-z]+)((?::[A-Za-z0-9]+)*)$")
async def help2_callback(event):
    owner, action = int(event.data_match.group(1)), str(event.data_match.group(2))
    args = [a for a in str(event.data_match.group(3)).split(":") if a]
    if action == "close":
        return await event.edit(f"**֍ Closed. Send {client.CMD}Help2 Any Time.**")
    try:
        text, rows = _route(event.user, owner, action, args)
    except (IndexError, ValueError):
        return await event.answer("This Button Is Out Of Date. Open Help2 Again.", alert=True)
    await event.edit(text, buttons=rows)


@client.Inline(pattern=r"^H2:(home|kind|list)(?::([A-Za-z0-9]+))?$")
async def help2_inline(event):
    action, arg = event.pattern_match.group(1), event.pattern_match.group(2)
    app, owner = event.user, event.sender_id
    if action == "kind" and arg in KINDS:
        text, rows = view_kind(app, owner, arg)
    elif action == "list" and arg:
        text, rows = view_list(app, owner, arg)
    else:
        text, rows = view_home(app, owner)
    await event.answer([event.builder.article("Command Finder", text=text, buttons=rows)], cache_time=0)


@client.Inline(pattern=r"^H2A(?:\s+(.*))?$")
async def help2_ask_inline(event):
    question = (event.pattern_match.group(1) or "").strip()
    app, owner = event.user, event.sender_id
    results = []
    for i in (_ask(question) if question else [])[:20]:
        item = _index()[i]
        text, rows = view_cmd(app, owner, i)
        results.append(event.builder.article(item["syntax"].replace("{CMD}", client.CMD), text=text,
                                             buttons=rows, description=item["help"][:90]))
    if not results:
        text, rows = view_home(app, owner)
        results.append(event.builder.article("Type What You Want To Do", text=text, buttons=rows))
    await event.answer(results, cache_time=0)


def _kind_of(message):
    for kind, attrs in (("photo", ("photo",)), ("gif", ("animation",)), ("video", ("video", "video_note")),
                        ("audio", ("audio",)), ("voice", ("voice",)), ("sticker", ("sticker",)),
                        ("file", ("document",)), ("user", ("contact",))):
        if any(getattr(message, attr, None) for attr in attrs):
            return kind
    text = message.text or message.caption or ""
    if re.search(r"https?://|t\.me/", text):
        return "link"
    if re.fullmatch(r"@\w{4,}", text.strip()):
        return "user"
    return "text" if text else "none"


@client.Command(command=r"Help2(?:\s+([\s\S]+))?")
async def help2(event):
    question = (event.pattern_match.group(1) or "").strip()
    app = event.client
    if question:
        ids = _ask(question)
        if not ids:
            return await event.edit(f"**֍ Nothing Matches `{question[:100]}`. Try Other Words.**")
        token = _remember(f"Answers For: {question[:60]}", ids)
        query = f"H2:list:{token}"
    elif event.reply_message:
        kind = _kind_of(event.reply_message)
        query = f"H2:kind:{kind}"
    else:
        query = "H2:home"
    try:
        result = await app.inline_query(client.bot.me.username, query)
        await result[0].click(event.chat_id, reply_to=event.reply_to_message_id)
        await event.delete()
    except Exception as exc:
        if question:
            lines = [f"`{_index()[i]['syntax'].replace('{CMD}', client.CMD)}`" for i in ids[:10]]
            return await event.edit("\n".join(lines))
        await event.edit(f"**֍ Buttons Unavailable: {str(exc)[:120]}**\nAsk Directly: `{client.CMD}Help2 <question>`")
