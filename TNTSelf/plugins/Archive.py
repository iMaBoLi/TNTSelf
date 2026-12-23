"""Archive: build and extract ZIP files (replaces the old Unzip plugin)."""
import asyncio
import os
import secrets
import shutil

import pyzipper

from TNTSelf import client

__NAME__ = "Archive"
__INFO__ = {
    "Help": "To Zip And Unzip Your Files, With Password Support!",
    "Commands": {
        "{CMD}Zip <Name>": {"Help": "Reply To A File Or Album To Zip It, Or Without Reply To Zip The Queue"},
        "{CMD}ZipPass <Password> <Name>": {"Help": "Same As Zip With AES Password",
                                           "Note": "AES Zips Need 7-Zip, WinRAR Or ZArchiver To Open."},
        "{CMD}ZipAdd": {"Help": "To Add A File Or Album To The Zip Queue", "Reply": ["Media"]},
        "{CMD}ZipLast <Count> <Name>": {"Help": "To Zip The Last Files Of This Chat"},
        "{CMD}ZipQueue": {"Help": "To See The Zip Queue"},
        "{CMD}ZipClean": {"Help": "To Clean The Zip Queue"},
        "{CMD}Unzip": {"Help": "To Unzip Your Zip", "Reply": ["Zip File"]},
        "{CMD}UnzipPass <Password>": {"Help": "To Unzip A Password Protected Zip", "Reply": ["Zip File"]},
        "{CMD}UnzipList": {"Help": "To See What Is Inside A Zip Without Extracting", "Reply": ["Zip File"]},
        "{CMD}UnzipGet <Numbers>": {"Help": "To Extract Only Some Files, Numbers From UnzipList ( 1,3,5-8 )",
                                    "Reply": ["Zip File"]},
        "{CMD}UnzipMedia": {"Help": "To Unzip And Send Photos And Videos As Media", "Reply": ["Zip File"]},
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "unziping": "**{STR} Unziping Your Zip File ...**",
    "zipping": "**{STR} Creating Your Zip File ...**",
    "sending": "**{STR} Sending Your Extracted Zip Files ...**\n**{STR} Count:** ( `{}` )",
    "caption": "**{STR} File Location:** ( `{}` )",
    "zipcaption": "**{STR} Zip Is Ready!**\n**{STR} Files:** ( `{}` )\n**{STR} Size:** ( `{}` => `{}` )\n**{STR} Password:** ( `{}` )",
    "badzip": "**{STR} This Is Not A Valid Zip File!**",
    "password": "**{STR} The Zip Is Encrypted! Use** `.UnzipPass <Password>`",
    "badpass": "**{STR} The Password Is Wrong!**",
    "toobig": "**{STR} The Files Are Too Large** ( `{}` )**!**",
    "toomany": "**{STR} Too Many Files** ( `{}` )**! Limit Is** `{}`**.**",
    "empty": "**{STR} There Is No File To Work On!**",
    "nomedia": "**{STR} Reply To A Message With A File!**",
    "added": "**{STR} Added To The Zip Queue. Files In Queue:** ( `{}` )",
    "queue": "**{STR} Zip Queue** ( `{}` Files )**:**\n\n{}",
    "clean": "**{STR} The Zip Queue Is Cleaned!**",
    "list": "**{STR} Zip Content** ( `{}` Files, `{}` )**:**\n\n{}",
    "done": "**{STR} Sent** ( `{}` ) **Files! Skipped:** ( `{}` )",
}

MAX_FILES = 100
QUEUE_KEY = "ZIP_QUEUE"
MEDIA_EXT = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mkv", ".mov", ".gif"}


def text(key):
    return client.getstrings(STRINGS)[key]


def has_file(message):
    return bool(message and message.media and message.file)


async def album_of(app, message):
    if getattr(message, "media_group_id", None):
        return list(await app.get_media_group(message.chat.id, message.id))
    return [message]


def safe_name(name, fallback):
    name = "".join(c for c in (name or "") if c.isalnum() or c in " ._-").strip(" .")
    name = name[:60] or fallback
    return name if name.lower().endswith(".zip") else name + ".zip"


# ------------------------------------------------------------------ zip
def build_zip(target, files, password):
    """Blocking. Writes ``files`` into ``target`` with unique member names."""
    options = {"compression": pyzipper.ZIP_DEFLATED}
    if password:
        options["encryption"] = pyzipper.WZ_AES
    used = set()
    with pyzipper.AESZipFile(target, "w", **options) as zipobj:
        if password:
            zipobj.setpassword(password.encode())
        for path in files:
            name, number = os.path.basename(path), 1
            stem, ext = os.path.splitext(name)
            while name in used:
                number += 1
                name = f"{stem}-{number}{ext}"
            used.add(name)
            zipobj.write(path, name)


async def make_zip(event, messages, name, password=""):
    messages = [m for m in messages if has_file(m)]
    if not messages:
        await event.edit(text("empty"))
        return False
    if len(messages) > MAX_FILES:
        await event.edit(text("toomany").format(len(messages), MAX_FILES))
        return False
    total = sum(m.file.size or 0 for m in messages)
    if total > client.MAX_SIZE:
        await event.edit(text("toobig").format(client.functions.convert_bytes(total)))
        return False
    folder = event.client.PATH + f"zip-{secrets.token_hex(4)}/"
    os.makedirs(folder, exist_ok=True)
    try:
        files = []
        for index, message in enumerate(messages):
            # One folder per message keeps equal file names apart.
            path = await message.download_media(f"{folder}{index}/", progress_callback=event.progress(download=True))
            if path:
                files.append(str(path))
        await event.edit(text("zipping"))
        target = folder + safe_name(name, f"Archive-{secrets.token_hex(3)}")
        await asyncio.to_thread(build_zip, target, files, password)
        size = os.path.getsize(target)
        if size > client.MAX_SIZE:
            await event.edit(text("toobig").format(client.functions.convert_bytes(size)))
            return False
        caption = text("zipcaption").format(len(files), client.functions.convert_bytes(total),
                                            client.functions.convert_bytes(size), "Yes" if password else "No")
        await event.client.send_file(event.chat_id, target, caption=caption, force_document=True,
                                     progress_callback=event.progress(upload=True))
        await event.delete()
        return True
    finally:
        await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)


async def queued_messages(app):
    messages = []
    for chat_id, message_id in app.DB.get_key(QUEUE_KEY) or []:
        try:
            messages.append(await app.get_messages(chat_id, ids=message_id))
        except Exception:
            client.LOGS.debug("Queued message is gone", exc_info=True)
    return messages


async def zip_command(event, name, password=""):
    await event.edit(client.STRINGS["wait"])
    if event.is_reply:
        return await make_zip(event, await album_of(event.client, event.reply_message), name, password)
    if await make_zip(event, await queued_messages(event.client), name, password):
        event.client.DB.del_key(QUEUE_KEY)


@client.Command(command=r"Zip(?:\s+(.+))?")
async def zipfiles(event):
    await zip_command(event, event.pattern_match.group(1))


@client.Command(command=r"ZipPass\s+(\S+)(?:\s+(.+))?")
async def zippass(event):
    await zip_command(event, event.pattern_match.group(2), event.pattern_match.group(1))


@client.Command(command=r"ZipLast\s+(\d+)(?:\s+(.+))?")
async def ziplast(event):
    await event.edit(client.STRINGS["wait"])
    count = max(1, min(int(event.pattern_match.group(1)), MAX_FILES))
    found = []
    async for message in event.client.get_chat_history(event.chat_id, limit=1000):
        if message.id != event.id and has_file(message) and not getattr(message, "sticker", None):
            found.append(message)
            if len(found) >= count:
                break
    await make_zip(event, found[::-1], event.pattern_match.group(2))


@client.Command(command=r"ZipAdd")
async def zipadd(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_reply or not has_file(event.reply_message):
        return await event.edit(text("nomedia"))
    queue = event.client.DB.get_key(QUEUE_KEY) or []
    for message in await album_of(event.client, event.reply_message):
        item = [event.chat_id, message.id]
        if item not in queue and len(queue) < MAX_FILES:
            queue.append(item)
    event.client.DB.set_key(QUEUE_KEY, queue)
    await event.edit(text("added").format(len(queue)))


@client.Command(command=r"ZipQueue")
async def zipqueue(event):
    await event.edit(client.STRINGS["wait"])
    rows = []
    for number, message in enumerate(await queued_messages(event.client), 1):
        if has_file(message):
            name = getattr(message.file, "name", None) or message.media.value
            rows.append(f"**{number}.** `{name}` - {client.functions.convert_bytes(message.file.size or 0)}")
    if not rows:
        return await event.edit(text("empty"))
    await event.edit(text("queue").format(len(rows), "\n".join(rows[:50])))


@client.Command(command=r"ZipClean")
async def zipclean(event):
    event.client.DB.del_key(QUEUE_KEY)
    await event.edit(text("clean"))


# ------------------------------------------------------------------ unzip
def safe_members(zipobj, dest):
    """Names that stay inside dest (zip-slip protection); returns (safe, unsafe) lists of ZipInfo."""
    root = os.path.realpath(dest)
    safe, unsafe = [], []
    for info in zipobj.infolist():
        if info.is_dir():
            continue
        target = os.path.realpath(os.path.join(root, info.filename))
        (safe if target.startswith(root + os.sep) else unsafe).append(info)
    return safe, unsafe


def extract(zfile, zippath, password, numbers=None):
    """Blocking extraction of ZipCrypto and AES archives. Returns (status, detail)."""
    with pyzipper.AESZipFile(zfile) as zipobj:
        safe, unsafe = safe_members(zipobj, zippath)
        if numbers:
            safe = [info for number, info in enumerate(safe, 1) if number in numbers]
        if not safe:
            return "empty", ""
        if len(safe) > MAX_FILES:
            return "toomany", len(safe)
        total = sum(info.file_size for info in safe)
        if total > client.MAX_SIZE * 2:
            return "toobig", client.functions.convert_bytes(total)
        if any(info.flag_bits & 0x1 for info in safe):
            if not password:
                return "password", ""
            zipobj.setpassword(password.encode())
        try:
            for info in safe:
                zipobj.extract(info, zippath)
        except RuntimeError:
            return "badpass", ""
    return "ok", len(unsafe)


async def check_zip(event):
    if reply := event.checkReply(["ZIP File"]):
        await event.edit(reply)
        return False
    if event.reply_message.file.size > client.MAX_SIZE:
        await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        return False
    return True


async def download_zip(event):
    folder = event.client.PATH + f"unzip-{secrets.token_hex(4)}/"
    os.makedirs(folder, exist_ok=True)
    path = await event.reply_message.download_media(folder, progress_callback=event.progress(download=True))
    return folder, str(path)


async def unzip_file(event, password="", media=False, numbers=None):
    folder = None
    try:
        folder, zfile = await download_zip(event)
        zippath = folder + "files/"
        os.makedirs(zippath, exist_ok=True)
        await event.edit(text("unziping"))
        try:
            status, detail = await asyncio.to_thread(extract, zfile, zippath, password, numbers)
        except pyzipper.BadZipFile:
            return await event.edit(text("badzip"))
        if status == "toomany":
            return await event.edit(text("toomany").format(detail, MAX_FILES))
        if status != "ok":
            return await event.edit(text(status).format(detail))
        files = sorted(os.path.join(d, f) for d, _, names in os.walk(zippath) for f in names)
        await event.edit(text("sending").format(len(files)))
        sent = skipped = 0
        for file in files:
            if not 0 < os.path.getsize(file) <= client.MAX_SIZE:
                skipped += 1
                continue
            caption = text("caption").format(file.replace(zippath, ""))
            as_media = media and os.path.splitext(file)[1].lower() in MEDIA_EXT
            await event.client.send_file(event.chat_id, file, caption=caption, force_document=not as_media,
                                         progress_callback=event.progress(upload=True))
            sent += 1
            await asyncio.sleep(0.5)
        if skipped:
            await event.client.send_message(event.chat_id, text("done").format(sent, skipped))
        await event.delete()
    finally:
        if folder:
            await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)


@client.Command(command=r"Unzip(Media)?")
async def unzip(event):
    await event.edit(client.STRINGS["wait"])
    if await check_zip(event):
        await unzip_file(event, media=bool(event.pattern_match.group(1)))


@client.Command(command=r"UnzipPass\s+(.+)")
async def unzippass(event):
    await event.edit(client.STRINGS["wait"])
    if await check_zip(event):
        await unzip_file(event, event.pattern_match.group(1).strip())


def numbers_of(raw):
    numbers = set()
    for part in raw.replace("،", ",").replace(" ", ",").split(","):
        start, _, end = part.partition("-")
        if start.isdecimal():
            last = int(end) if end.isdecimal() else int(start)
            numbers.update(range(int(start), min(last, int(start) + MAX_FILES) + 1))
    return numbers


@client.Command(command=r"UnzipGet\s+(.+)")
async def unzipget(event):
    await event.edit(client.STRINGS["wait"])
    numbers = numbers_of(event.pattern_match.group(1))
    if not numbers:
        return await event.edit(text("empty"))
    if await check_zip(event):
        await unzip_file(event, numbers=numbers)


@client.Command(command=r"UnzipList")
async def unziplist(event):
    await event.edit(client.STRINGS["wait"])
    if not await check_zip(event):
        return
    folder = None
    try:
        folder, zfile = await download_zip(event)
        with pyzipper.AESZipFile(zfile) as zipobj:
            # Same filtering and order as extract(), so the numbers match UnzipGet.
            infos, _ = safe_members(zipobj, folder + "files/")
        total = client.functions.convert_bytes(sum(info.file_size for info in infos))
        rows = "\n".join(f"**{n}.** `{i.filename}` - {client.functions.convert_bytes(i.file_size)}"
                         for n, i in enumerate(infos[:60], 1))
        if len(infos) > 60:
            rows += f"\n... +{len(infos) - 60}"
        await event.edit(text("list").format(len(infos), total, rows or "-")[:4000])
    except pyzipper.BadZipFile:
        await event.edit(text("badzip"))
    finally:
        if folder:
            await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
