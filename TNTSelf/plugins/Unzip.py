from TNTSelf import client
from zipfile import ZipFile, BadZipFile
import asyncio
import os
import secrets
import shutil

__NAME__ = "Unzip"
__INFO__ = {
    "Help": "To Unzip Your Zip Files And Send Files!",
    "Commands": {
        "{CMD}Unzip": {
            "Help": "To Unzip Your Zip",
            "Reply": ["Zip File"]
        },
        "{CMD}UnzipPass <Password>": {
            "Help": "To Unzip A Password Protected Zip",
            "Input": {"<Password>": "Zip Password"},
            "Reply": ["Zip File"]
        },
        "{CMD}UnzipList": {
            "Help": "To See What Is Inside A Zip Without Extracting",
            "Reply": ["Zip File"]
        },
        "{CMD}UnzipMedia": {
            "Help": "To Unzip And Send Photos And Videos As Media",
            "Reply": ["Zip File"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "unziping": "**{STR} Unziping Your Zip File ...**",
    "sending": "**{STR} Sending Your Extracted Zip Files ...**\n**{STR} Count:** ( `{}` )",
    "caption": "**{STR} File Location:** ( `{}` )",
    "badzip": "**{STR} This Is Not A Valid Zip File!**",
    "password": "**{STR} The Zip Is Encrypted! Use** `.UnzipPass <Password>`",
    "badpass": "**{STR} The Password Is Wrong!**",
    "toobig": "**{STR} The Zip Is Too Large When Extracted** ( `{}` )**!**",
    "toomany": "**{STR} The Zip Has Too Many Files** ( `{}` )**! Limit Is** `{}`**.**",
    "empty": "**{STR} The Zip Is Empty!**",
    "list": "**{STR} Zip Content** ( `{}` Files, `{}` )**:**\n\n{}",
    "done": "**{STR} Sent** ( `{}` ) **Files! Skipped:** ( `{}` )",
}

MAX_FILES = 100
MEDIA_EXT = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mkv", ".mov", ".gif"}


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


def extract(zfile, zippath, password):
    """Blocking extraction. Returns (status, detail)."""
    pwd = password.encode() if password else None
    with ZipFile(zfile) as zipobj:
        safe, unsafe = safe_members(zipobj, zippath)
        if not safe:
            return "empty", ""
        if len(safe) > MAX_FILES:
            return "toomany", len(safe)
        total = sum(info.file_size for info in safe)
        if total > client.MAX_SIZE * 2:
            return "toobig", client.functions.convert_bytes(total)
        encrypted = any(info.flag_bits & 0x1 for info in safe)
        if encrypted and not pwd:
            return "password", ""
        try:
            for info in safe:
                zipobj.extract(info, zippath, pwd=pwd)
        except RuntimeError:
            return "badpass", ""
    return "ok", len(unsafe)


async def common(event):
    if reply := event.checkReply(["ZIP File"]):
        await event.edit(reply)
        return False
    if event.reply_message.file.size > client.MAX_SIZE:
        await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        return False
    return True


@client.Command(command="Unzip")
async def unzip(event):
    await event.edit(client.STRINGS["wait"])
    if not await common(event):
        return
    asyncio.create_task(unzipfile(event))


@client.Command(command="UnzipPass (.+)")
async def unzippass(event):
    await event.edit(client.STRINGS["wait"])
    if not await common(event):
        return
    asyncio.create_task(unzipfile(event, event.pattern_match.group(1).strip()))


@client.Command(command="UnzipMedia")
async def unzipmedia(event):
    await event.edit(client.STRINGS["wait"])
    if not await common(event):
        return
    asyncio.create_task(unzipfile(event, "", media=True))


@client.Command(command="UnzipList")
async def unziplist(event):
    await event.edit(client.STRINGS["wait"])
    if not await common(event):
        return
    zfile = await event.reply_message.download_media(event.client.PATH, progress_callback=event.progress(download=True))
    try:
        with ZipFile(zfile) as zipobj:
            infos = [info for info in zipobj.infolist() if not info.is_dir()]
        total = client.functions.convert_bytes(sum(info.file_size for info in infos))
        rows = "\n".join(f"`{info.filename}` — {client.functions.convert_bytes(info.file_size)}" for info in infos[:60])
        if len(infos) > 60:
            rows += f"\n... +{len(infos) - 60}"
        await event.edit(client.getstrings(STRINGS)["list"].format(len(infos), total, rows or "-"))
    except BadZipFile:
        await event.edit(client.getstrings(STRINGS)["badzip"])
    finally:
        if os.path.exists(zfile):
            os.remove(zfile)


async def unzipfile(event, password="", media=False):
    zfile = await event.reply_message.download_media(event.client.PATH, progress_callback=event.progress(download=True))
    zippath = event.client.PATH + secrets.token_hex(nbytes=3) + "/"
    os.makedirs(zippath, exist_ok=True)
    try:
        await event.edit(client.getstrings(STRINGS)["unziping"])
        try:
            status, detail = await asyncio.to_thread(extract, zfile, zippath, password)
        except BadZipFile:
            return await event.edit(client.getstrings(STRINGS)["badzip"])
        if status == "toomany":
            return await event.edit(client.getstrings(STRINGS)["toomany"].format(detail, MAX_FILES))
        if status != "ok":
            return await event.edit(client.getstrings(STRINGS)[status].format(detail))
        files = sorted(os.path.join(d, f) for d, _, names in os.walk(zippath) for f in names)
        await event.edit(client.getstrings(STRINGS)["sending"].format(len(files)))
        sent = skipped = 0
        for file in files:
            if os.path.getsize(file) > client.MAX_SIZE:
                skipped += 1
                continue
            nfile = file.replace(zippath, "")
            caption = client.getstrings(STRINGS)["caption"].format(nfile)
            as_media = media and os.path.splitext(file)[1].lower() in MEDIA_EXT
            upfile = await event.client.upload_file(file, progress_callback=event.progress(upload=True))
            await event.client.send_file(event.chat_id, upfile, caption=caption, force_document=not as_media)
            sent += 1
            await asyncio.sleep(0.5)
        if skipped:
            await event.client.send_message(event.chat_id, client.getstrings(STRINGS)["done"].format(sent, skipped))
        await event.delete()
    finally:
        if os.path.exists(zfile):
            os.remove(zfile)
        await asyncio.to_thread(shutil.rmtree, zippath, ignore_errors=True)
