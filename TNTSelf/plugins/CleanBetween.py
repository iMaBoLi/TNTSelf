import asyncio

from pyrogram import enums

from TNTSelf import client
from TNTSelf.functions.links import parse_message_link

__NAME__ = "Clean Between"
__INFO__ = {
    "Help": "To Clean Messages On Between Messages!",
    "Commands": {
        "{CMD}CleanB <Msg-Link-1> <Msg-Link-2>": {
            "Help": "To Clean Every Message From The First To The Second ( Both Included )",
            "Input": {"<Msg-Link-1>": "Message Link 1", "<Msg-Link-2>": "Message Link 2"},
            "Note": "Put A Space Between The Links. With One Link, Reply To The Other Message.",
        },
        "{CMD}CleanB <Link1> <Link2> me": {"Help": "To Clean Only Your Messages"},
        "{CMD}CleanB <Link1> <Link2> <Type>": {
            "Help": "To Clean One Kind Of Message",
            "Input": {"<Type>": "text - media - photo - video - gif - sticker - voice - videonote - music - file - link - forward - bot - service - poll"},
            "Note": "Several Types Can Be Written Together.",
        },
        "{CMD}CleanB <Link1> <Link2> user <ID-UserName>": {"Help": "To Clean Messages Of One User"},
        "{CMD}CleanB <Link1> <Link2> word <Text>": {"Help": "To Clean Messages Containing A Text"},
        "{CMD}CleanB <Link1> <Link2> keeppin": {"Help": "To Keep Pinned Messages"},
        "{CMD}CleanB <Link1> <Link2> count": {"Help": "To Only Count, Without Deleting"},
        "{CMD}StopCleanB": {"Help": "To Stop The Running Cleaning"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "delbetween": "**{STR} The** ( `{}` ) **Message Between** ( `{}` - `{}` ) **In This Chat Was Deleted!**",
    "counted": "**{STR}** ( `{}` ) **Messages Between** ( `{}` - `{}` ) **Match!**",
    "working": "**{STR} Cleaning** ( `{}` / `{}` ) **...** ( `{}` Deleted )\n**{STR} To Stop:** `.StopCleanB`",
    "usage": "**{STR} Please Enter Two Message Links With A Space Between Them!**",
    "chats": "**{STR} The Two Links Must Be From The Same Chat!**",
    "option": "**{STR} The Option** ( `{}` ) **Is Not Available!**",
    "large": "**{STR} The Range Is Too Large! The Limit Is** ( `{}` ) **Messages.**",
    "error": "**{STR} The Messages Are Not Cleaned!**\n**{STR} Error:** ( `{}` )",
    "busy": "**{STR} A Cleaning Is Already Running!**",
    "stop": "**{STR} The Cleaning Will Stop!**",
    "nostop": "**{STR} No Cleaning Is Running!**",
}

MAX_RANGE = 100000
RUNNING = {}
MEDIA = enums.MessageMediaType
TYPES = {
    "text": lambda m: bool(m.text),
    "media": lambda m: bool(m.media) and m.media != MEDIA.WEB_PAGE,
    "photo": lambda m: m.media == MEDIA.PHOTO,
    "video": lambda m: m.media == MEDIA.VIDEO,
    "gif": lambda m: m.media == MEDIA.ANIMATION,
    "sticker": lambda m: m.media == MEDIA.STICKER,
    "voice": lambda m: m.media == MEDIA.VOICE,
    "videonote": lambda m: m.media == MEDIA.VIDEO_NOTE,
    "music": lambda m: m.media == MEDIA.AUDIO,
    "file": lambda m: m.media == MEDIA.DOCUMENT,
    "poll": lambda m: m.media == MEDIA.POLL,
    "link": lambda m: any(e.type in (enums.MessageEntityType.URL, enums.MessageEntityType.TEXT_LINK)
                          for e in (m.entities or m.caption_entities or [])),
    "forward": lambda m: bool(m.forward_origin),
    "bot": lambda m: bool((m.from_user and m.from_user.is_bot) or m.via_bot),
    "service": lambda m: bool(m.service),
}


def text(name):
    return client.getstrings(STRINGS)[name]


async def parse_options(event, words):
    """Turn the words after the links into filters."""
    opts = {"types": [], "user": None, "word": None, "keeppin": False, "count": False}
    while words:
        word = words.pop(0).lower()
        if word == "me":
            opts["user"] = event.client.me.id
        elif word == "user" and words:
            value = words.pop(0)
            ident = int(value) if value.lstrip("-").isdigit() else value
            opts["user"] = (await event.client.get_entity(ident)).id
        elif word == "word" and words:
            opts["word"] = " ".join(words).casefold()
            words.clear()
        elif word in ("keeppin", "count"):
            opts[word] = True
        elif word in TYPES:
            opts["types"].append(word)
        else:
            raise ValueError(word)
    return opts


def matches(message, opts):
    if getattr(message, "empty", False):
        return False
    if opts["user"] and message.sender_id != opts["user"]:
        return False
    if opts["keeppin"] and getattr(message, "pinned", False):
        return False
    if opts["word"] and opts["word"] not in str(message.text or message.caption or "").casefold():
        return False
    return not opts["types"] or any(TYPES[name](message) for name in opts["types"])


async def delete(app, chat_id, ids):
    """Delete a chunk; without the delete right only the own messages are removed."""
    if not ids:
        return 0
    try:
        return int(await app.delete_messages(chat_id, ids) or 0)
    except Exception as exc:
        client.LOGS.debug("Bulk delete failed: %s", exc)
    messages = await app.get_messages(chat_id, ids)
    own = [m.id for m in messages if not m.empty and m.outgoing]
    return int(await app.delete_messages(chat_id, own) or 0) if own else 0


@client.Command(command=r"CleanB(?:\s+([\s\S]+))?")
async def cleanbetween(event):
    words = (event.pattern_match.group(1) or "").split()
    links = []
    while words and len(links) < 2 and parse_message_link(words[0]):
        links.append(parse_message_link(words.pop(0)))
    if len(links) == 1 and event.reply_message:
        links.append((links[0][0], event.reply_to_message_id))
        replied = True
    else:
        replied = False
    if len(links) != 2:
        return await event.edit(text("usage"))
    app = event.client
    uid = app.me.id
    if RUNNING.get(uid):
        return await event.edit(text("busy"))
    try:
        chat_id = (await app.get_chat(links[0][0])).id
        other = chat_id if replied else (await app.get_chat(links[1][0])).id
        if chat_id != other or (replied and chat_id != event.chat_id):
            return await event.edit(text("chats"))
        opts = await parse_options(event, words)
    except ValueError as exc:
        return await event.edit(text("option").format(str(exc)[:50]))
    except Exception as exc:
        return await event.edit(text("error").format(str(exc)[:200]))
    first, last = sorted((links[0][1], links[1][1]))
    ids = [i for i in range(first, last + 1) if not (chat_id == event.chat_id and i == event.id)]
    if len(ids) > MAX_RANGE:
        return await event.edit(text("large").format(MAX_RANGE))

    # A plain cleaning deletes ids directly; filters need the messages to be read first.
    plain = not (opts["types"] or opts["user"] or opts["word"] or opts["keeppin"] or opts["count"])
    step = 100 if plain else 200
    total = 0
    RUNNING[uid] = True
    try:
        for start in range(0, len(ids), step):
            if not RUNNING[uid]:
                break
            chunk = ids[start:start + step]
            if plain:
                total += await delete(app, chat_id, chunk)
            else:
                messages = await app.get_messages(chat_id, chunk)
                found = [m.id for m in messages if matches(m, opts)]
                if opts["count"]:
                    total += len(found)
                else:
                    for part in range(0, len(found), 100):
                        total += await delete(app, chat_id, found[part:part + 100])
            if start and start % (step * 10) == 0:
                await event.edit(text("working").format(start, len(ids), total))
            await asyncio.sleep(0.3)
    except Exception as exc:
        return await event.edit(text("error").format(str(exc)[:200]))
    finally:
        RUNNING.pop(uid, None)
    await event.edit(text("counted" if opts["count"] else "delbetween").format(total, first, last))


@client.Command(command="StopCleanB")
async def stopcleanb(event):
    if not RUNNING.get(event.client.me.id):
        return await event.edit(text("nostop"))
    RUNNING[event.client.me.id] = False
    await event.edit(text("stop"))
