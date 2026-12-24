"""Keep the private messages that the other side deletes, and copy them to the realm chat."""
import asyncio
import os
import time
from collections import OrderedDict
from datetime import datetime
from zoneinfo import ZoneInfo

from pyrogram import enums
from pyrogram.handlers import DeletedMessagesHandler

from TNTSelf import client
from TNTSelf.functions import realm
from TNTSelf.theme import untouched

__NAME__ = "Anti Delete"
__INFO__ = {
    "Help": "To Setting Anti Delete For Private Chats!",
    "Commands": {
        "{CMD}AntiDelete <On-Off>": {"Help": "To Turn On-Off Anti Delete", "Note": "Only Messages That Arrive While It Is On Can Be Recovered"},
        "{CMD}AntiDeleteMedia <On-Off>": {"Help": "To Turn On-Off Save Deleted Medias"},
        "{CMD}AntiDeleteSize <Size>": {"Help": "To Set Anti Delete File Size Limit", "Input": {"<Size>": "Max File Size ( 1-200 )MB"}},
        "{CMD}AntiDeleteIgnore": {"Help": "To Add Or Delete This Private Chat On Ignore List"},
        "{CMD}AntiDeleteLog": {"Help": "To Getting Deleted Messages List"},
        "{CMD}AntiDeleteClear": {"Help": "To Clean Deleted Messages List"},
        "{CMD}AntiDeleteStatus": {"Help": "To Getting Anti Delete Settings"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Anti Delete Has Been {}!**",
    "media": "**{STR} The Anti Delete Media Has Been {}!**",
    "size": "**{STR} The Anti Delete File Size Limit Was Set To** ( `{} MB` )",
    "ignore": "**{STR} This Chat Is Added To Anti Delete Ignore List!**",
    "unignore": "**{STR} This Chat Is Deleted From Anti Delete Ignore List!**",
    "empty": "**{STR} The Deleted Messages List Is Empty!**",
    "list": "{STR} The Deleted Messages List:",
    "clean": "**{STR} The Deleted Messages List Is Cleaned!**",
    "status": "**{STR} The Anti Delete Settings:**\n\n**{STR} Mode:** ( `{}` )\n**{STR} Media:** ( `{}` )\n**{STR} File Limit:** ( `{} MB` )\n**{STR} Kept Messages:** ( `{}` )\n**{STR} Ignored Chats:** ( `{}` )",
    "deleted": "{STR} The Anti Delete Saved A Deleted Message!\n\n{STR} From: {} ( {} )\n{STR} Time: {}",
    "count": "{STR} The Anti Delete Saved {} Deleted Messages!",
}

KEY, LOG_KEY = "ANTIDELETE", "ANTIDELETE_LOG"
ZONE = ZoneInfo("Asia/Tehran")
DEFAULTS = {"on": False, "media": True, "size": 20, "ignored": []}
MAX_KEPT, MAX_DISK, LOG_SIZE, MAX_SINGLE = 3000, 1024 ** 3, 20, 10
CACHE = {}  # account -> OrderedDict(message id -> record)


def load(app):
    return {**DEFAULTS, **(app.DB.get_key(KEY) or {})}


def put(app, key, value):
    app.DB.set_key(KEY, {**load(app), key: value})


def drop_file(record):
    if record.get("file"):
        try:
            os.remove(record["file"])
        except OSError:
            pass


def trim(kept):
    """Forget the oldest records when there are too many or their files take too much disk."""
    used = sum(record.get("bytes", 0) for record in kept.values())
    while kept and (len(kept) > MAX_KEPT or used > MAX_DISK):
        _, record = kept.popitem(last=False)
        used -= record.get("bytes", 0)
        drop_file(record)


@client.Command(onlysudo=False)
async def antidelete_keep(event):
    app, user = event.client, event.from_user
    if event.out or event.service or not event.is_private or not user or user.is_bot or user.is_self:
        return
    settings = load(app)
    if not settings["on"] or event.chat_id in settings["ignored"]:
        return
    kept = CACHE.setdefault(app.me.id, OrderedDict())
    text = str(event.text or event.caption or "")
    record = kept.get(event.id)
    if record:  # edited: remember the first version too
        if text != record["text"]:
            record.setdefault("original", record["text"])
            record["text"] = text
        return
    record = kept[event.id] = {"chat": event.chat_id, "name": user.first_name or str(user.id), "text": text,
                               "time": time.time(), "media": None, "file": None, "bytes": 0}
    if event.media and not event.web_page:
        record["media"] = event.media.value
        media = getattr(event, event.media.value, None)
        size = getattr(media, "file_size", 0) or 0
        if settings["media"] and getattr(media, "file_id", None) and size <= settings["size"] * 1024 ** 2:
            folder = os.path.join(app.PATH, "antidelete", "")
            os.makedirs(folder, exist_ok=True)
            try:
                record["file"] = await app.download_media(media.file_id, file_name=folder + f"{event.id}_"
                                                          + (getattr(media, "file_name", None) or
                                                             f"{record['media']}{EXTENSIONS.get(record['media'], '')}"))
                record["bytes"] = size
            except Exception as exc:
                client.LOGS.debug("Anti delete download failed: %s", exc)
    trim(kept)


EXTENSIONS = {"photo": ".jpg", "video": ".mp4", "voice": ".ogg", "audio": ".mp3", "video_note": ".mp4",
              "animation": ".mp4", "sticker": ".webp"}


def header(record):
    when = datetime.fromtimestamp(record["time"], ZONE).strftime("%Y/%m/%d %H:%M")
    text = client.getstrings(STRINGS)["deleted"].format(record["name"], record["chat"], when)
    if record.get("media"):
        text += f"\n{client.STR} Media: {record['media'].replace('_', ' ').title()}"
    if record.get("original") is not None:
        text += f"\n{client.STR} Before Edit: {record['original']}"
    if record["text"]:
        text += f"\n\n{record['text']}"
    return text


async def report(app, records):
    with untouched():
        if len(records) > MAX_SINGLE:  # a cleared history: one file instead of a flood
            folder = os.path.join(app.PATH, "antidelete", "")
            os.makedirs(folder, exist_ok=True)
            path = folder + f"deleted_{int(time.time())}.txt"
            with open(path, "w", encoding="utf-8") as file:
                file.write("\n\n----------\n\n".join(header(record) for record in records))
            await realm.send(app, "antidelete", "send_document", path, caption=client.getstrings(STRINGS)["count"].format(len(records)))
            os.remove(path)
            return
        for record in records:
            text = header(record)
            if record.get("file") and os.path.exists(record["file"]):
                await realm.send(app, "antidelete", "send_document", record["file"], caption=text[:1024],
                                        parse_mode=enums.ParseMode.DISABLED)
            else:
                await realm.send(app, "antidelete", "send_message", text[:4096], parse_mode=enums.ParseMode.DISABLED)
            await asyncio.sleep(1)


async def antidelete_deleted(app, messages):
    try:
        kept = CACHE.get(app.me.id)
        if not kept or not load(app)["on"]:
            return
        found = []
        for message in messages:
            # Private chats report only ids; channel and supergroup ids are separate numbering.
            if message.chat and message.chat.id < 0:
                continue
            record = kept.pop(message.id, None)
            if record:
                found.append(record)
        if not found:
            return
        log = app.DB.get_key(LOG_KEY) or []
        log += [[int(time.time()), r["name"], (r["text"] or r["media"] or "")[:150]] for r in found]
        app.DB.set_key(LOG_KEY, log[-LOG_SIZE:])
        try:
            await report(app, sorted(found, key=lambda r: r["time"]))
        finally:
            for record in found:
                drop_file(record)
    except Exception:
        client.LOGS.exception("Anti delete failed")


client.add_user_handler(DeletedMessagesHandler(antidelete_deleted))


@client.Command(command=r"AntiDelete(Media)?\s+(On|Off)")
async def antidelete_power(event):
    field = "media" if event.pattern_match.group(1) else "on"
    value = event.pattern_match.group(2).lower() == "on"
    put(event.client, field, value)
    showchange = client.STRINGS["On"] if value else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["media" if field == "media" else "change"].format(showchange))


@client.Command(command=r"AntiDeleteSize\s+(\d+)")
async def antidelete_size(event):
    value = max(1, min(int(event.pattern_match.group(1)), 200))
    put(event.client, "size", value)
    await event.edit(client.getstrings(STRINGS)["size"].format(value))


@client.Command(command="AntiDeleteIgnore")
async def antidelete_ignore(event):
    ignored = load(event.client)["ignored"]
    added = event.chat_id not in ignored
    ignored = ignored + [event.chat_id] if added else [c for c in ignored if c != event.chat_id]
    put(event.client, "ignored", ignored)
    await event.edit(client.getstrings(STRINGS)["ignore" if added else "unignore"])


@client.Command(command="AntiDeleteLog")
async def antidelete_log(event):
    rows = event.client.DB.get_key(LOG_KEY) or []
    if not rows:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    lines = [client.getstrings(STRINGS)["list"], ""]
    lines += [f"{datetime.fromtimestamp(when, ZONE):%m/%d %H:%M} - {name}: {text}" for when, name, text in reversed(rows)]
    with untouched():
        await event.edit("\n".join(lines)[:4000], parse_mode=enums.ParseMode.DISABLED)


@client.Command(command="AntiDeleteClear")
async def antidelete_clear(event):
    for record in CACHE.pop(event.client.me.id, {}).values():
        drop_file(record)
    event.client.DB.del_key(LOG_KEY)
    await event.edit(client.getstrings(STRINGS)["clean"])


@client.Command(command="AntiDeleteStatus")
async def antidelete_status(event):
    data = load(event.client)
    await event.edit(client.getstrings(STRINGS)["status"].format(
        client.STRINGS["On"] if data["on"] else client.STRINGS["Off"], client.STRINGS["On"] if data["media"] else client.STRINGS["Off"],
        data["size"], len(CACHE.get(event.client.me.id, {})), len(data["ignored"])))
