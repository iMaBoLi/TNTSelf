"""Keep the private messages that the other side deletes, and copy them to Saved Messages."""
import asyncio
import os
import time
from collections import OrderedDict
from datetime import datetime
from zoneinfo import ZoneInfo

from pyrogram import enums
from pyrogram.handlers import DeletedMessagesHandler

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Anti Delete"
client.HELP.update({__NAME__: {
    "Help": "Deleted Private Messages Are Kept In Your Saved Messages.",
    "Commands": {
        "{CMD}AntiDelete <On/Off>": {
            "Help": "To Turn It On Or Off.",
            "Note": "Only Messages That Arrive While It Is On And The Bot Is Running Can Be Recovered."},
        "{CMD}AntiDeleteMedia <On/Off>": {"Help": "Also Keep Photos, Videos, Voices And Files."},
        "{CMD}AntiDeleteSize <1-200>": {"Help": "Largest File To Keep, In MB."},
        "{CMD}AntiDeleteIgnore": {"Help": "In A Private Chat: Do Not Watch It (Send Again To Undo)."},
        "{CMD}AntiDeleteLog": {"Help": "The Last Deleted Messages."},
        "{CMD}AntiDeleteClear": {"Help": "To Forget The Kept Messages And The Log."},
        "{CMD}AntiDeleteStatus": {"Help": "To See The Settings."},
    },
}})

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
    text = f"֍ Deleted Message\n\n֍ From: {record['name']} ({record['chat']})\n֍ Sent: {when}"
    if record.get("media"):
        text += f"\n֍ Media: {record['media'].replace('_', ' ').title()}"
    if record.get("original") is not None:
        text += f"\n֍ Before Edit: {record['original']}"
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
            await app.send_document("me", path, caption=f"֍ {len(records)} Deleted Messages")
            os.remove(path)
            return
        for record in records:
            text = header(record)
            if record.get("file") and os.path.exists(record["file"]):
                await app.send_document("me", record["file"], caption=text[:1024],
                                        parse_mode=enums.ParseMode.DISABLED)
            else:
                await app.send_message("me", text[:4096], parse_mode=enums.ParseMode.DISABLED)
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
    name = "Anti Delete Media" if field == "media" else "Anti Delete"
    await event.edit(f"**֍ {name} Is** `{'On' if value else 'Off'}`")


@client.Command(command=r"AntiDeleteSize\s+(\d+)")
async def antidelete_size(event):
    value = max(1, min(int(event.pattern_match.group(1)), 200))
    put(event.client, "size", value)
    await event.edit(f"**֍ Files Up To** `{value} MB` **Are Kept.**")


@client.Command(command="AntiDeleteIgnore")
async def antidelete_ignore(event):
    ignored = load(event.client)["ignored"]
    added = event.chat_id not in ignored
    ignored = ignored + [event.chat_id] if added else [c for c in ignored if c != event.chat_id]
    put(event.client, "ignored", ignored)
    await event.edit(f"**֍ This Chat Is {'Ignored' if added else 'Watched'} Now.**")


@client.Command(command="AntiDeleteLog")
async def antidelete_log(event):
    rows = event.client.DB.get_key(LOG_KEY) or []
    if not rows:
        return await event.edit("**֍ No Deleted Message Has Been Recorded Yet.**")
    lines = ["֍ Deleted Messages", ""]
    lines += [f"{datetime.fromtimestamp(when, ZONE):%m/%d %H:%M} - {name}: {text}" for when, name, text in reversed(rows)]
    with untouched():
        await event.edit("\n".join(lines)[:4000], parse_mode=enums.ParseMode.DISABLED)


@client.Command(command="AntiDeleteClear")
async def antidelete_clear(event):
    for record in CACHE.pop(event.client.me.id, {}).values():
        drop_file(record)
    event.client.DB.del_key(LOG_KEY)
    await event.edit("**֍ The Kept Messages And The Log Are Cleared.**")


@client.Command(command="AntiDeleteStatus")
async def antidelete_status(event):
    data = load(event.client)
    await event.edit(f"**֍ Anti Delete**\n\n**֍ Status:** `{'On' if data['on'] else 'Off'}`\n"
                     f"**֍ Media:** `{'On' if data['media'] else 'Off'}`\n**֍ File Limit:** `{data['size']} MB`\n"
                     f"**֍ Kept Now:** `{len(CACHE.get(event.client.me.id, {}))}`\n"
                     f"**֍ Ignored Chats:** `{len(data['ignored'])}`")
