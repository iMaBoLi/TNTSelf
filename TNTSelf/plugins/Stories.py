import asyncio
import os
import re
import secrets
import shutil

import pyzipper
from pyrogram import raw, utils
from pyrogram.types import InputMediaPhoto, InputMediaVideo

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Stories"
__INFO__ = {
    "Help": "To Download Stories Of Users, Channels And The Stories Bar!",
    "Commands": {
        "{CMD}AllStories": {"Help": "To Download Every Story On Your Stories Bar", "Note": "The Files Are Sent To Your Saved Messages."},
        "{CMD}HiddenStories": {"Help": "To Download Stories Of Your Hidden ( Archived ) Chats"},
        "{CMD}StoryList": {"Help": "To See Who Has Active Stories"},
        "{CMD}Stories <User-Chat>": {"Help": "To Download Active Stories", "Getid": "Reply, Enter ID/Username Or Send In The Chat", "Note": "Add A Number To Limit The Count, Like .Stories @user 5"},
        "{CMD}PinStories <User-Chat>": {"Help": "To Download Profile ( Pinned ) Stories"},
        "{CMD}ArchiveStories <Chat>": {"Help": "To Download The Story Archive Of You Or A Channel You Manage"},
        "{CMD}Story <Link>": {"Help": "To Download Stories By Link", "Input": {"<Link>": "One Or More Story Links"}},
        "{CMD}StoryType <All-Photo-Video>": {"Help": "To Choose Which Stories Are Downloaded"},
        "{CMD}StoryZip <On-Off>": {"Help": "To Get Stories As Zip Files"},
        "{CMD}StoryTo <Here-Saved>": {"Help": "To Choose Where Stories Of One User Are Sent"},
        "{CMD}StopStories": {"Help": "To Stop The Running Download"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "getting": "**{STR} Getting The Stories ...**",
    "sending": "**{STR} Downloading Stories** ( `{}` / `{}` ) **...**\n**{STR} To Stop:** `.StopStories`",
    "done": "**{STR}** ( `{}` ) **Stories Were Sent To {}!**{}",
    "failed": "\n**{STR} Failed:** ( `{}` )",
    "empty": "**{STR} There Is No Story!**",
    "badlink": "**{STR} Please Enter A Valid Story Link!**",
    "busy": "**{STR} A Story Download Is Already Running!**",
    "stop": "**{STR} The Story Download Will Stop!**",
    "nostop": "**{STR} No Story Download Is Running!**",
    "set": "**{STR} The Story {} Was Set To** ( `{}` )",
    "list": "**{STR} Active Stories:** ( `{}` ) **From** ( `{}` ) **Chats**\n\n{}",
    "error": "**{STR} The Stories Are Not Downloaded!**\n**{STR} Error:** ( `{}` )",
}

STORY_LINK = re.compile(r"(?:https?://)?(?:t|telegram)\.me/([A-Za-z]\w{3,31}|c/\d+)/s/(\d+)", re.I)
# account id -> True while a download should keep going
RUNNING = {}
ZIP_LIMIT = 1800 * 1024 * 1024


def text(name):
    return client.getstrings(STRINGS)[name]


def setting(db, key, default):
    return (db.get_key("STORY_CFG") or {}).get(key, default)


def set_setting(db, key, value):
    db.set_key("STORY_CFG", {**(db.get_key("STORY_CFG") or {}), key: value})


def name_of(story):
    chat = story.chat
    full = " ".join(part for part in (getattr(chat, "first_name", None), getattr(chat, "last_name", None)) if part)
    return (getattr(chat, "title", None) or full or str(getattr(chat, "id", ""))).replace("[", "").replace("]", "")


def caption_of(story):
    lines = [f"֍ Story Of: {name_of(story)}"]
    if story.date:
        lines.append(f"֍ Date: {story.date:%Y/%m/%d %H:%M}")
    if story.link:
        lines.append(f"֍ Link: {story.link}")
    if story.caption:
        lines.append(f"\n{story.caption}")
    return "\n".join(lines)[:1024]


async def bar_peers(app, hidden=False):
    """Every chat on the stories bar, following all pages."""
    peers, state, more = [], None, False
    while True:
        result = await app.invoke(raw.functions.stories.GetAllStories(next=more or None, hidden=hidden or None, state=state))
        for item in getattr(result, "peer_stories", []):
            peers.append(utils.get_peer_id(item.peer))
        more = getattr(result, "has_more", False)
        state = getattr(result, "state", None)
        if not more:
            return list(dict.fromkeys(peers))


async def bar_stories(app, hidden=False):
    stories = []
    for peer in await bar_peers(app, hidden):
        if not RUNNING.get(app.me.id, True):
            break
        try:
            stories += [story async for story in app.get_chat_stories(peer)]
        except Exception as exc:
            client.LOGS.debug("Stories of %s are not readable: %s", peer, exc)
    return stories


def usable(story, kind):
    if story.deleted or story.skipped or not (story.photo or story.video):
        return False
    return kind == "all" or bool(getattr(story, kind))


async def send_album(app, target, batch):
    with untouched():
        if len(batch) > 1:
            media = [(InputMediaVideo if story.video else InputMediaPhoto)(path, caption=caption_of(story))
                     for story, path in batch]
            return await app.send_media_group(target, media)
        story, path = batch[0]
        sender = app.send_video if story.video else app.send_photo
        await sender(target, path, caption=caption_of(story))


async def send_zip(app, target, folder, files, part):
    archive = os.path.join(folder, f"Stories-{part}.zip")

    def pack():
        with pyzipper.ZipFile(archive, "w") as bundle:
            for path in files:
                bundle.write(path, os.path.basename(path))
                os.remove(path)

    await asyncio.to_thread(pack)
    with untouched():
        await app.send_document(target, archive, caption=f"֍ Stories ( {len(files)} )")
    os.remove(archive)


async def deliver(event, stories, target):
    """Download stories and send them in albums of ten, or as zip files."""
    app = event.client
    kind = setting(app.DB, "type", "all")
    stories = [story for story in stories if usable(story, kind)]
    if not stories:
        return await event.edit(text("empty"))
    zipped = setting(app.DB, "zip", False)
    folder = os.path.join(app.PATH, f"stories-{secrets.token_hex(4)}")
    os.makedirs(folder, exist_ok=True)
    sent, failed, batch, files, size, part = 0, 0, [], [], 0, 1

    async def flush():
        nonlocal sent, failed, batch
        if not batch:
            return
        try:
            await send_album(app, target, batch)
            sent += len(batch)
        except Exception as exc:
            client.LOGS.warning("Could not send stories: %s", exc)
            failed += len(batch)
        for _, path in batch:
            if os.path.exists(path):
                os.remove(path)
        batch = []

    try:
        for index, story in enumerate(stories, 1):
            if not RUNNING.get(app.me.id, True):
                break
            if index % 5 == 1:
                await event.edit(text("sending").format(index, len(stories)))
            extension = "mp4" if story.video else "jpg"
            wanted = os.path.join(folder, f"{story.chat.id}_{story.id}.{extension}")
            try:
                path = await app.download_media(story, file_name=wanted)
            except Exception as exc:
                client.LOGS.debug("Could not download story: %s", exc)
                path = None
            if not path:
                failed += 1
                continue
            if zipped:
                length = os.path.getsize(path)
                if files and size + length > ZIP_LIMIT:
                    await send_zip(app, target, folder, files, part)
                    sent, files, size, part = sent + len(files), [], 0, part + 1
                files.append(path)
                size += length
            else:
                batch.append((story, path))
                if len(batch) == 10:
                    await flush()
        await flush()
        if files:
            await send_zip(app, target, folder, files, part)
            sent += len(files)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    where = "Saved Messages" if target == "me" else "This Chat"
    await event.edit(text("done").format(sent, where, text("failed").format(failed) if failed else ""))


async def run(event, collect, target):
    """Run one download at a time for each account."""
    uid = event.client.me.id
    if RUNNING.get(uid):
        return await event.edit(text("busy"))
    RUNNING[uid] = True
    try:
        await event.edit(text("getting"))
        await deliver(event, await collect(), target)
    except Exception as exc:
        await event.edit(text("error").format(str(exc)[:200]))
    finally:
        RUNNING.pop(uid, None)


async def resolve(event, args):
    """The chat whose stories are wanted: argument, replied user, or this chat."""
    if args:
        value = args[0].replace("https://t.me/", "").replace("t.me/", "").strip("/")
        ident = int(value) if value.lstrip("-").isdigit() else value
        return (await event.client.get_entity(ident)).id
    if event.reply_message:
        return event.reply_message.sender_id
    return event.chat_id


def own_target(event):
    return event.chat_id if setting(event.client.DB, "to", "here") == "here" else "me"


@client.Command(command=r"(All|Hidden)Stories")
async def allstories(event):
    hidden = event.pattern_match.group(1).lower() == "hidden"
    await run(event, lambda: bar_stories(event.client, hidden), "me")


@client.Command(command=r"(?:Get|Ch)?(Pin|Archive)?Stories(?:\s+(.+))?")
async def stories(event):
    mode = (event.pattern_match.group(1) or "").lower()
    args = (event.pattern_match.group(2) or "").split()
    limit = 0
    if args and args[-1].isdigit() and len(args[-1]) < 5:
        limit = int(args.pop())

    async def collect():
        chat_id = await resolve(event, args)
        if mode == "pin":
            source = event.client.get_pinned_stories(chat_id, limit=limit)
        elif mode == "archive":
            source = event.client.get_archived_stories(chat_id, limit=limit)
        else:
            source = event.client.get_chat_stories(chat_id)
        found = [story async for story in source]
        return found[:limit] if limit else found

    await run(event, collect, own_target(event))


@client.Command(command=r"Story\s+([\s\S]+)")
async def storylink(event):
    links = STORY_LINK.findall(event.pattern_match.group(1))
    if not links:
        return await event.edit(text("badlink"))

    async def collect():
        found = []
        for chat, story_id in links[:50]:
            peer = int("-100" + chat[2:]) if chat.lower().startswith("c/") else chat
            story = await event.client.get_stories(peer, int(story_id))
            if story:
                found.append(story)
        return found

    await run(event, collect, own_target(event))


@client.Command(command="StoryList")
async def storylist(event):
    await event.edit(text("getting"))
    total, rows = 0, []
    for peer in await bar_peers(event.client):
        try:
            found = [story async for story in event.client.get_chat_stories(peer)]
        except Exception:
            continue
        if not found:
            continue
        total += len(found)
        rows.append(f"**{len(rows) + 1} -** {name_of(found[0])} ( `{peer}` ) : ( `{len(found)}` )")
    if not rows:
        return await event.edit(text("empty"))
    await event.edit(text("list").format(total, len(rows), "\n".join(rows))[:4000])


@client.Command(command=r"StoryType (All|Photo|Video)")
async def storytype(event):
    value = event.pattern_match.group(1).lower()
    set_setting(event.client.DB, "type", value)
    await event.edit(text("set").format("Type", value.title()))


@client.Command(command=r"StoryZip (On|Off)")
async def storyzip(event):
    on = event.pattern_match.group(1).lower() == "on"
    set_setting(event.client.DB, "zip", on)
    await event.edit(text("set").format("Zip", "On" if on else "Off"))


@client.Command(command=r"StoryTo (Here|Saved)")
async def storyto(event):
    value = event.pattern_match.group(1).lower()
    set_setting(event.client.DB, "to", value)
    await event.edit(text("set").format("Destination", value.title()))


@client.Command(command="StopStories")
async def stopstories(event):
    if not RUNNING.get(event.client.me.id):
        return await event.edit(text("nostop"))
    RUNNING[event.client.me.id] = False
    await event.edit(text("stop"))
