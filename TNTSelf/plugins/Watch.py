"""Alerts with a link whenever a watched word shows up in any group, channel or private chat."""
import html
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from pyrogram import enums
from pyrogram.types import LinkPreviewOptions

from TNTSelf import client
from TNTSelf.functions import realm
from TNTSelf.theme import untouched

__NAME__ = "Watch"
client.HELP.update({__NAME__: {
    "Help": "Get The Message Link Whenever A Word Appears In Your Chats.",
    "Commands": {
        "{CMD}Watch <Word>": {
            "Help": "To Watch A Word (Separate Several With | ).",
            "Note": "Use re:<Pattern> For A Regular Expression."},
        "{CMD}UnWatch <Number/Word/All>": {"Help": "To Stop Watching."},
        "{CMD}Watches": {"Help": "To See The Words And Settings."},
        "{CMD}WatchOn / {CMD}WatchOff": {"Help": "To Turn The Alerts On Or Off."},
        "{CMD}WatchExclude <Word/Clear>": {"Help": "Skip Messages Containing This Word (Send Again To Remove)."},
        "{CMD}WatchIgnore": {"Help": "To Ignore This Chat (Send Again To Remove)."},
        "{CMD}WatchScope <All/Groups/Channels/Private>": {"Help": "To Choose Where To Watch."},
        "{CMD}WatchDest <Bot/Realm/Here>": {"Help": "To Choose Where The Alerts Are Sent."},
        "{CMD}WatchWhole <On/Off>": {"Help": "To Match Whole Words Only."},
        "{CMD}WatchQuiet <00-08/Off>": {"Help": "No Alerts In These Hours (Tehran Time)."},
        "{CMD}WatchCooldown <Seconds>": {"Help": "Time Between Two Alerts Of One Word In One Chat."},
        "{CMD}WatchLog": {"Help": "The Last Alerts, Including The Quiet Hours."},
        "{CMD}WatchFind <Word>": {"Help": "To Search The Past Messages Of All Your Chats."},
    },
}})

KEY = "WATCH"
ZONE = ZoneInfo("Asia/Tehran")
MAX_WORDS, LOG_SIZE, EXCERPT = 50, 20, 500
LAST = {}  # (account, chat, word) -> time of the last alert
ARABIC = str.maketrans("يكة", "یکه")
DEFAULTS = {"on": True, "words": [], "exclude": [], "ignored": [], "scope": "All", "dest": "Bot",
            "whole": False, "quiet": None, "cooldown": 30, "log": []}


def load(app):
    return {**DEFAULTS, **(app.DB.get_key(KEY) or {})}


def save(app, data):
    app.DB.set_key(KEY, data)


def normal(text):
    return str(text or "").translate(ARABIC).lower()


def matches(word, text, whole):
    if word.startswith("re:"):
        try:
            return bool(re.search(word[3:], text, re.IGNORECASE))
        except re.error:
            return False
    word = normal(word)
    if whole:
        return bool(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", normal(text)))
    return word in normal(text)


def in_scope(scope, message):
    kind = message.chat.type
    if scope == "Groups":
        return kind in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP)
    if scope == "Channels":
        return kind == enums.ChatType.CHANNEL
    if scope == "Private":
        return kind == enums.ChatType.PRIVATE
    return True


def link_of(message):
    if message.chat.type == enums.ChatType.PRIVATE:
        return f"tg://openmessage?user_id={message.chat.id}&message_id={message.id}"
    if message.chat.type == enums.ChatType.GROUP:
        return None
    return message.link


def chat_name(message):
    return message.chat.title or message.chat.first_name or str(message.chat.id)


def is_quiet(quiet):
    if not quiet:
        return False
    start, end = quiet
    hour = datetime.now(ZONE).hour
    return start <= hour < end if start < end else hour >= start or hour < end


def card(word, message, text):
    sender = message.from_user or message.sender_chat
    name = (getattr(sender, "first_name", None) or getattr(sender, "title", None) or "Unknown") if sender else "Unknown"
    link = link_of(message)
    lines = ["<b>֍ Word Found!</b>", "",
             f"<b>֍ Word:</b> <code>{html.escape(word)}</code>",
             f"<b>֍ Chat:</b> {html.escape(chat_name(message))}",
             f"<b>֍ From:</b> {html.escape(name)}", "",
             f"<blockquote>{html.escape(text[:EXCERPT])}</blockquote>"]
    if link:
        lines.append(f'<a href="{link}"><b>֍ Open The Message</b></a>')
    return "\n".join(lines)


async def deliver(app, dest, text):
    options = {"parse_mode": enums.ParseMode.HTML, "link_preview_options": LinkPreviewOptions(is_disabled=True)}
    with untouched():
        if dest == "Bot":
            try:
                return await client.bot.send_message(app.me.id, text, **options)
            except Exception as exc:
                client.LOGS.warning("Watch alert through the bot failed: %s", exc)
        if dest in ("Bot", "Realm", "Saved"):
            return await realm.send(app, "alerts", "send_message", text, **options)
        await app.send_message(dest, text, **options)


@client.Command(onlysudo=False)
async def watch_messages(event):
    app = event.client
    data = load(app)
    if not data["on"] or not data["words"] or event.out or event.service:
        return
    if event.from_user and (event.from_user.is_bot or event.from_user.is_self):
        return
    if event.chat_id in data["ignored"] or event.chat_id == data["dest"] or not in_scope(data["scope"], event):
        return
    text = str(event.text or event.caption or "")
    if not text or any(normal(word) in normal(text) for word in data["exclude"]):
        return
    for item in data["words"]:
        word = item["word"]
        if not matches(word, text, data["whole"]):
            continue
        key = (app.me.id, event.chat_id, word)
        if time.time() - LAST.get(key, 0) < data["cooldown"]:
            return
        LAST[key] = time.time()
        item["hits"] += 1
        data["log"] = data["log"][-(LOG_SIZE - 1):] + [[int(time.time()), word, chat_name(event), link_of(event)]]
        save(app, data)
        if not is_quiet(data["quiet"]):
            await deliver(app, data["dest"], card(word, event, text))
        return


@client.Command(command=r"Watch\s+([\s\S]+)")
async def watch_add(event):
    data = load(event.client)
    raw = event.pattern_match.group(1).strip()
    words = [raw] if raw.startswith("re:") else [word.strip() for word in raw.split("|") if word.strip()]
    if raw.startswith("re:"):
        try:
            re.compile(raw[3:])
        except re.error:
            return await event.edit("**֍ The Regular Expression Is Not Valid.**")
    known = {item["word"] for item in data["words"]}
    new = [word for word in dict.fromkeys(words) if word not in known and len(word) >= 2]
    if not new:
        return await event.edit("**֍ Already Watched, Or Too Short.**")
    if len(known) + len(new) > MAX_WORDS:
        return await event.edit(f"**֍ You Can Watch Up To** `{MAX_WORDS}` **Words.**")
    data["words"] += [{"word": word, "hits": 0} for word in new]
    data["on"] = True
    save(event.client, data)
    await event.edit("**֍ Watching:** " + ", ".join(f"`{word}`" for word in new))


@client.Command(command=r"UnWatch\s+([\s\S]+)")
async def watch_remove(event):
    data = load(event.client)
    target = event.pattern_match.group(1).strip()
    words = data["words"]
    if target.lower() == "all":
        data["words"] = []
    elif target.isdigit() and 1 <= int(target) <= len(words):
        words.pop(int(target) - 1)
    elif any(item["word"] == target for item in words):
        data["words"] = [item for item in words if item["word"] != target]
    else:
        return await event.edit("**֍ This Word Is Not Watched.**")
    save(event.client, data)
    await event.edit(f"**֍ Done. Watched Words:** `{len(data['words'])}`")


@client.Command(command="Watches")
async def watch_list(event):
    data = load(event.client)
    lines = ["**֍ Word Watcher**", "",
             f"**֍ Status:** `{'On' if data['on'] else 'Off'}`",
             f"**֍ Scope:** `{data['scope']}`",
             f"**֍ Alerts To:** `{data['dest']}`",
             f"**֍ Whole Words:** `{'On' if data['whole'] else 'Off'}`",
             f"**֍ Quiet Hours:** `{'{:02}-{:02}'.format(*data['quiet']) if data['quiet'] else 'Off'}`",
             f"**֍ Cooldown:** `{data['cooldown']}s`",
             f"**֍ Excluded Words:** `{', '.join(data['exclude']) or 'None'}`",
             f"**֍ Ignored Chats:** `{len(data['ignored'])}`", "", "**֍ Words:**"]
    lines += [f"`{number}.` `{item['word']}` : `{item['hits']}` **Hits**"
              for number, item in enumerate(data["words"], 1)] or ["None"]
    await event.edit("\n".join(lines))


@client.Command(command=r"Watch(On|Off)")
async def watch_power(event):
    data = load(event.client)
    data["on"] = event.pattern_match.group(1).lower() == "on"
    save(event.client, data)
    await event.edit(f"**֍ Word Watcher Is** `{'On' if data['on'] else 'Off'}`")


@client.Command(command=r"WatchExclude\s+(.+)")
async def watch_exclude(event):
    data = load(event.client)
    word = event.pattern_match.group(1).strip()
    if word.lower() == "clear":
        data["exclude"], note = [], "**֍ The Excluded Words Are Cleared.**"
    elif word in data["exclude"]:
        data["exclude"].remove(word)
        note = f"**֍ Not Excluded Anymore:** `{word}`"
    else:
        data["exclude"].append(word)
        note = f"**֍ Excluded:** `{word}`"
    save(event.client, data)
    await event.edit(note)


@client.Command(command="WatchIgnore")
async def watch_ignore(event):
    data = load(event.client)
    ignored = event.chat_id not in data["ignored"]
    if ignored:
        data["ignored"].append(event.chat_id)
    else:
        data["ignored"].remove(event.chat_id)
    save(event.client, data)
    await event.edit(f"**֍ This Chat Is {'Ignored' if ignored else 'Watched'} Now.**")


@client.Command(command=r"WatchScope\s+(All|Groups|Channels|Private)")
async def watch_scope(event):
    data = load(event.client)
    data["scope"] = event.pattern_match.group(1).title()
    save(event.client, data)
    await event.edit(f"**֍ Watching In:** `{data['scope']}`")


@client.Command(command=r"WatchDest\s+(Bot|Realm|Saved|Here)")
async def watch_dest(event):
    data = load(event.client)
    dest = event.pattern_match.group(1).title().replace("Saved", "Realm")
    data["dest"] = event.chat_id if dest == "Here" else dest
    save(event.client, data)
    note = "\n**֍ Start The Manager Bot So It Can Message You.**" if dest == "Bot" else ""
    await event.edit(f"**֍ Alerts Will Be Sent To** `{dest}`{note}")


@client.Command(command=r"WatchWhole\s+(On|Off)")
async def watch_whole(event):
    data = load(event.client)
    data["whole"] = event.pattern_match.group(1).lower() == "on"
    save(event.client, data)
    await event.edit(f"**֍ Whole Word Matching Is** `{'On' if data['whole'] else 'Off'}`")


@client.Command(command=r"WatchQuiet\s+(?:(\d{1,2})-(\d{1,2})|Off)")
async def watch_quiet(event):
    data = load(event.client)
    start, end = event.pattern_match.group(1), event.pattern_match.group(2)
    data["quiet"] = [int(start) % 24, int(end) % 24] if start else None
    save(event.client, data)
    await event.edit("**֍ Quiet Hours:** `{}`".format("{:02}-{:02}".format(*data["quiet"]) if start else "Off"))


@client.Command(command=r"WatchCooldown\s+(\d+)")
async def watch_cooldown(event):
    data = load(event.client)
    data["cooldown"] = min(int(event.pattern_match.group(1)), 86400)
    save(event.client, data)
    await event.edit(f"**֍ Cooldown:** `{data['cooldown']}s`")


@client.Command(command="WatchLog")
async def watch_log(event):
    rows = load(event.client)["log"]
    if not rows:
        return await event.edit("**֍ No Alert Has Been Recorded Yet.**")
    lines = ["<b>֍ Last Alerts</b>", ""]
    for when, word, chat, link in reversed(rows):
        where = f'<a href="{link}">{html.escape(chat)}</a>' if link else html.escape(chat)
        lines.append(f"<code>{datetime.fromtimestamp(when, ZONE):%m/%d %H:%M}</code> "
                     f"<code>{html.escape(word)}</code> : {where}")
    await event.edit("\n".join(lines), parse_mode=enums.ParseMode.HTML, link_preview=False)


@client.Command(command=r"WatchFind\s+(.+)")
async def watch_find(event):
    word = event.pattern_match.group(1).strip()
    lines = [f"<b>֍ Past Messages With</b> <code>{html.escape(word)}</code>", ""]
    async for message in event.client.search_global(query=word, limit=40):
        if message.id == event.id and message.chat.id == event.chat_id:
            continue
        link = link_of(message)
        if not link:
            continue
        excerpt = " ".join(str(message.text or message.caption or "Media").split())[:60]
        lines.append(f'▪️ <a href="{link}">{html.escape(chat_name(message))}</a> : {html.escape(excerpt)}')
        if len(lines) >= 17:
            break
    if len(lines) == 2:
        return await event.edit("**֍ Nothing Was Found.**")
    await event.edit("\n".join(lines), parse_mode=enums.ParseMode.HTML, link_preview=False)
