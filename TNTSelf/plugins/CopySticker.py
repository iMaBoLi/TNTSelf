from TNTSelf import client
from pyrogram import enums
from pyrogram.errors import FloodWait
from pyrogram.types import InputSticker
import os
import asyncio
import re

__NAME__ = "Copy Sticker"
__INFO__ = {
    "Help": "To Copy Sticker Set To New Stickers!",
    "Commands": {
        "{CMD}CopySticker <Title>:<SName>": {
            "Help": "To Copy The Whole Sticker Set Of The Replied Sticker Into A New Set",
            "Input": {"<Title>": "Title For StickerSet (1-64 Chars)", "<SName>": "Short Name For StickerSet (Letters, Digits, Underscore)"},
            "Reply": ["Sticker"]
        },
        "{CMD}AddSticker <SName>": {
            "Help": "To Add The Replied Sticker To One Of Your Own Sticker Sets",
            "Input": {"<SName>": "Short Name Of Your Set"},
            "Reply": ["Sticker"]
        },
        "{CMD}StickerInfo": {
            "Help": "To See Details Of The Replied Sticker And Its Set",
            "Reply": ["Sticker"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "invshort": "**{STR} The StickerSet Short Name** ( `{}` ) **Is Invalid!**",
    "ocshort": "**{STR} The StickerSet Short Name** ( `{}` ) **Is Occupied!**",
    "invtitle": "**{STR} The Title Must Be 1-64 Characters!**",
    "nosets": "**{STR} This Sticker Does Not Belong To A Sticker Set!**",
    "creating": "**{STR} The New StickerSet** ( {} ) **Was Created!**\n\n**{STR} Stickers Was Adding To New StickerSet ...**",
    "progress": "**{STR} Adding Stickers To** ( {} ) **...**\n**{STR} Done:** ( `{}` / `{}` )",
    "created": "**{STR} The New StickerSet Created And Stickers Is Added!**\n\n**{STR} Title:** ( {} )\n**{STR} Short Name:** ( `{}` )\n**{STR} Copied:** ( `{}` / `{}` )",
    "added": "**{STR} The Sticker Was Added To** ( {} )**!**",
    "addfail": "**{STR} Could Not Add The Sticker:** `{}`",
    "info": "**{STR} Sticker Info**\n\n**֍ Emoji:** {}\n**֍ Set:** {}\n**֍ Set Short Name:** `{}`\n**֍ Stickers In Set:** `{}`\n**֍ Type:** `{}`\n**֍ Size:** `{}`",
    "error": "**{STR} Copy Failed:** `{}`",
}

SHORT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,62}[A-Za-z0-9]$")


def sticker_format(sticker):
    if getattr(sticker, "is_video", False):
        return enums.StickerFormat.VIDEO
    if getattr(sticker, "is_animated", False):
        return enums.StickerFormat.ANIMATED
    return enums.StickerFormat.STATIC


async def item_for(app, sticker, alt=None):
    """Download ``sticker`` and wrap it into an InputSticker."""
    path = await app.download_media(sticker.file_id, app.PATH)
    return InputSticker(path, sticker_format(sticker), [alt or sticker.emoji or "😀"]), path


async def replied_set(event):
    sticker = event.reply_message.sticker
    if not sticker or not sticker.set_name:
        return None
    return await event.client.get_sticker_set(sticker.set_name)


async def add_one(app, name, sticker, alt=None):
    item, path = await item_for(app, sticker, alt)
    try:
        return await app.add_sticker_to_set(app.me.id, name, item)
    finally:
        if os.path.exists(path):
            os.remove(path)


@client.Command(command="CopySticker (.*)\\:(.*)")
async def copysticker(event):
    await event.edit(client.STRINGS["wait"])
    title = str(event.pattern_match.group(1)).strip()
    sname = str(event.pattern_match.group(2)).strip()
    if reply := event.checkReply(["Sticker", "ASticker", "VSticker"]):
        return await event.edit(reply)
    if not 1 <= len(title) <= 64:
        return await event.edit(client.getstrings(STRINGS)["invtitle"])
    if not SHORT_RE.match(sname) or "__" in sname:
        return await event.edit(client.getstrings(STRINGS)["invshort"].format(sname))
    try:
        await event.client.get_sticker_set(sname)
        return await event.edit(client.getstrings(STRINGS)["ocshort"].format(sname))
    except Exception:
        pass  # the name is free (or cannot be checked); creation reports real errors
    try:
        source = await replied_set(event)
        if not source or not source.stickers:
            return await event.edit(client.getstrings(STRINGS)["nosets"])
        documents = source.stickers
        first, path = await item_for(event.client, documents[0])
        try:
            create = await event.client.create_new_sticker_set(
                event.client.me.id, sname, title, [first], sticker_type=source.sticker_type)
        finally:
            if os.path.exists(path):
                os.remove(path)
        setmen = f"[{create.title}](https://t.me/addstickers/{create.name})"
        await event.edit(client.getstrings(STRINGS)["creating"].format(setmen))
        done = 1
        for index, sticker in enumerate(documents[1:], start=2):
            try:
                await add_one(event.client, create.name, sticker)
                done += 1
            except FloodWait as wait:
                await asyncio.sleep(min(wait.value, 60) + 1)
                try:
                    await add_one(event.client, create.name, sticker)
                    done += 1
                except Exception:
                    continue
            except Exception:
                continue
            if index % 10 == 0:
                await event.edit(client.getstrings(STRINGS)["progress"].format(setmen, index, len(documents)))
        await event.edit(client.getstrings(STRINGS)["created"].format(setmen, create.name, done, len(documents)))
    except Exception as exc:
        client.LOGS.exception("Copy sticker failed")
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[:80] or type(exc).__name__))


@client.Command(command="AddSticker (\\S+)")
async def addsticker(event):
    await event.edit(client.STRINGS["wait"])
    sname = event.pattern_match.group(1).strip()
    if reply := event.checkReply(["Sticker", "ASticker", "VSticker"]):
        return await event.edit(reply)
    try:
        result = await add_one(event.client, sname, event.reply_message.sticker)
        setmen = f"[{result.title}](https://t.me/addstickers/{result.name})"
        await event.edit(client.getstrings(STRINGS)["added"].format(setmen))
    except Exception as exc:
        if "SHORT_NAME_INVALID" in str(exc) or "STICKERSET_INVALID" in str(exc):
            await event.edit(client.getstrings(STRINGS)["invshort"].format(sname))
        else:
            await event.edit(client.getstrings(STRINGS)["addfail"].format(type(exc).__name__))


@client.Command(command="StickerInfo")
async def stickerinfo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Sticker", "ASticker", "VSticker"]):
        return await event.edit(reply)
    sticker = event.reply_message.sticker
    kind = "Video" if sticker.is_video else "Animated" if sticker.is_animated else "Static"
    try:
        source = await replied_set(event)
    except Exception:
        source = None
    title = f"[{source.title}](https://t.me/addstickers/{source.name})" if source else "-"
    await event.edit(client.getstrings(STRINGS)["info"].format(
        sticker.emoji or "-", title, source.name if source else "-",
        len(source.stickers or []) if source else "-", kind, client.functions.convert_bytes(sticker.file_size or 0)))
