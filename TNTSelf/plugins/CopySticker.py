from TNTSelf import client
from telethon import functions, types, errors
import asyncio
import re

__NAME__ = "Copy Sticker"
__INFO__ = {
    "Help": "To Copy Sticker Set To New Stickers!",
    "Commands": {
        "{CMD}CopySticker <Title>:<SName>": {
            "Help": "To Copy The Whole Sticker Set Of The Replied Sticker Into A New Set",
            "Input": {"<Title>": "Title For StickerSet (1-64 chars)", "<SName>": "Short Name For StickerSet (letters, digits, underscore)"},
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
    "info": "**{STR} Sticker Info**\n\n**Emoji:** {}\n**Set:** {}\n**Set Short Name:** `{}`\n**Stickers In Set:** `{}`\n**Type:** `{}`\n**Size:** `{}`",
    "error": "**{STR} Copy Failed:** `{}`",
}

SHORT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,62}[A-Za-z0-9]$")


def sticker_attr(document):
    for attribute in getattr(document, "attributes", []):
        if isinstance(attribute, types.DocumentAttributeSticker):
            return attribute
    return None


def item_for(document, alt=None):
    emoji = alt or (sticker_attr(document).alt if sticker_attr(document) else None) or "😀"
    return types.InputStickerSetItem(
        document=types.InputDocument(id=document.id, access_hash=document.access_hash, file_reference=document.file_reference),
        emoji=emoji)


async def replied_set(event):
    attribute = sticker_attr(event.reply_message.media.document)
    if not attribute or isinstance(attribute.stickerset, types.InputStickerSetEmpty):
        return None
    return await event.client(functions.messages.GetStickerSetRequest(
        stickerset=types.InputStickerSetID(id=attribute.stickerset.id, access_hash=attribute.stickerset.access_hash), hash=0))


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
        await event.client(functions.stickers.CheckShortNameRequest(short_name=sname))
    except errors.ShortNameInvalidError:
        return await event.edit(client.getstrings(STRINGS)["invshort"].format(sname))
    except errors.ShortNameOccupiedError:
        return await event.edit(client.getstrings(STRINGS)["ocshort"].format(sname))
    try:
        source = await replied_set(event)
        if not source or not source.documents:
            return await event.edit(client.getstrings(STRINGS)["nosets"])
        documents = source.documents
        first = documents[0]
        flags = {"masks": bool(getattr(source.set, "masks", False)), "emojis": bool(getattr(source.set, "emojis", False))}
        flags = {key: True for key, value in flags.items() if value}
        create = await event.client(functions.stickers.CreateStickerSetRequest(
            user_id=event.client.me.id, title=title, short_name=sname, stickers=[item_for(first)], **flags))
        setmen = f"[{create.set.title}](https://t.me/addstickers/{create.set.short_name})"
        await event.edit(client.getstrings(STRINGS)["creating"].format(setmen))
        target = types.InputStickerSetID(id=create.set.id, access_hash=create.set.access_hash)
        done = 1
        for index, sticker in enumerate(documents[1:], start=2):
            try:
                await event.client(functions.stickers.AddStickerToSetRequest(stickerset=target, sticker=item_for(sticker)))
                done += 1
            except errors.FloodWaitError as wait:
                await asyncio.sleep(min(wait.seconds, 60) + 1)
                try:
                    await event.client(functions.stickers.AddStickerToSetRequest(stickerset=target, sticker=item_for(sticker)))
                    done += 1
                except Exception:
                    continue
            except Exception:
                continue
            if index % 10 == 0:
                await event.edit(client.getstrings(STRINGS)["progress"].format(setmen, index, len(documents)))
        await event.edit(client.getstrings(STRINGS)["created"].format(setmen, sname, done, len(documents)))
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
        result = await event.client(functions.stickers.AddStickerToSetRequest(
            stickerset=types.InputStickerSetShortName(short_name=sname), sticker=item_for(event.reply_message.media.document)))
        setmen = f"[{result.set.title}](https://t.me/addstickers/{result.set.short_name})"
        await event.edit(client.getstrings(STRINGS)["added"].format(setmen))
    except errors.ShortNameInvalidError:
        await event.edit(client.getstrings(STRINGS)["invshort"].format(sname))
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["addfail"].format(type(exc).__name__))


@client.Command(command="StickerInfo")
async def stickerinfo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Sticker", "ASticker", "VSticker"]):
        return await event.edit(reply)
    document = event.reply_message.media.document
    attribute = sticker_attr(document)
    kind = {"image/webp": "Static", "application/x-tgsticker": "Animated", "video/webm": "Video"}.get(document.mime_type, document.mime_type)
    try:
        source = await replied_set(event)
    except Exception:
        source = None
    title = f"[{source.set.title}](https://t.me/addstickers/{source.set.short_name})" if source else "-"
    await event.edit(client.getstrings(STRINGS)["info"].format(
        attribute.alt if attribute else "-", title, source.set.short_name if source else "-",
        source.set.count if source else "-", kind, client.functions.convert_bytes(document.size)))
