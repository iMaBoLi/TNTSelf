"""Publish queued posts to a channel one by one, with a chosen time between them."""
import asyncio
import time

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Post Queue"
__INFO__ = {
    "Help": "To Publish Channel Posts From A Queue!",
    "Commands": {
        "{CMD}SetQueueChat <Target>": {"Help": "To Set Channel Of The Queue", "Input": {"<Target>": "Channel ID Or Username (Default: This Chat)"}},
        "{CMD}QueueAdd": {"Help": "To Add Post To The Queue", "Reply": ["Message"], "Note": "Do Not Delete The Original Message Before It Is Published."},
        "{CMD}QueueList": {"Help": "To Getting Queue List"},
        "{CMD}DelQueue <Number>": {"Help": "To Delete Post From The Queue"},
        "{CMD}CleanQueueList": {"Help": "To Clean Queue List"},
        "{CMD}QueueNow": {"Help": "To Publish The Next Post Now"},
        "{CMD}Queue <On-Off>": {"Help": "To Turn On-Off Post Queue"},
        "{CMD}SetQueueSleep <Time>": {"Help": "To Set Time Between Posts", "Input": {"<Time>": "Sleep Time ( 1-10080 )Minutes"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notchat": "**{STR} The Chat Was Not Found. Join It First!**",
    "setchat": "**{STR} The Queue Channel Was Set To** ( `{}` )",
    "nochat": "**{STR} First Set The Queue Channel With** `{}SetQueueChat`",
    "noreply": "**{STR} Please Reply To A Message!**",
    "limit": "**{STR} The Queue List Limit Is** ( `{}` )",
    "add": "**{STR} The Post Is Added To Queue List!**\n**{STR} Number:** ( `{}` )",
    "notin": "**{STR} The Post Not In Queue List!**",
    "del": "**{STR} The Post** ( `{}` ) **Is Deleted From Queue List!**",
    "empty": "**{STR} The Queue List Is Empty!**",
    "list": "**{STR} The Queue List:**",
    "clean": "**{STR} The Queue List Is Cleaned!**",
    "change": "**{STR} The Post Queue Has Been {}!**",
    "sleep": "**{STR} The Queue Sleep Was Set To** ( `{}` ) **Minutes!**",
    "sent": "**{STR} The Next Post Is Published!**",
    "error": "**{STR} The Post Is Not Published!**\n**{STR} Error:** ( `{}` )",
}

KEY = "POST_QUEUE"
MAX_POSTS = 100
LOCKS = {}  # account -> lock, so a post is never published twice


def load(app):
    return {"on": True, "sleep": 60, "last": 0, "chat": None, "title": None, "items": [],
            **(app.DB.get_key(KEY) or {})}


def save(app, data):
    app.DB.set_key(KEY, data)


def text_of(key):
    return client.getstrings(STRINGS)[key]


async def publish(app):
    """Publish the first post of the queue. A post that fails is removed and reported."""
    async with LOCKS.setdefault(app.me.id, asyncio.Lock()):
        data = load(app)
        if not data["items"] or not data["chat"]:
            return None
        post = data["items"][0]
        error = None
        try:
            source = await app.get_messages(post["chat"], post["message"])
            if source.empty:
                raise ValueError("The Original Message Is Deleted")
            with untouched():
                if source.media_group_id:
                    await app.copy_media_group(data["chat"], post["chat"], post["message"])
                else:
                    await source.copy(data["chat"])
        except Exception as exc:
            error = str(exc)[:150]
        # The list may have changed while sending: remove exactly this post.
        current = load(app)
        if post in current["items"]:
            current["items"].remove(post)
        current["last"] = time.time()
        save(app, current)
        return error or ""


async def run_queue(app):
    data = load(app)
    if not data["on"] or not data["items"] or time.time() - data["last"] < data["sleep"] * 60:
        return
    error = await publish(app)
    if error:
        await app.send_message(app.REALM, text_of("error").format(error))


async def run_queues():
    apps = list(client.clients.values())
    for app, result in zip(apps, await asyncio.gather(*(run_queue(app) for app in apps), return_exceptions=True)):
        if isinstance(result, BaseException):
            client.LOGS.warning("Post queue of %s failed: %s", app.me.id, result)


client.scheduler.add_job(run_queues, "interval", seconds=30, id="postqueue", replace_existing=True)


@client.Command(command=r"SetQueueChat(?:\s+(\S+))?")
async def queue_chat(event):
    value = event.pattern_match.group(1)
    try:
        target = event.chat_id
        if value:
            value = value.replace("https://", "").replace("t.me/", "@").rstrip("/")
            target = int(value) if value.lstrip("-").isdigit() else value
        chat = await event.client.get_chat(target)
    except Exception:
        return await event.edit(text_of("notchat"))
    title = chat.title or chat.first_name or "Saved Messages"
    save(event.client, {**load(event.client), "chat": chat.id, "title": title})
    await event.edit(text_of("setchat").format(title))


@client.Command(command="QueueAdd")
async def queue_add(event):
    data = load(event.client)
    if not data["chat"]:
        return await event.edit(text_of("nochat").format(client.CMD))
    if not event.reply_to_message_id:
        return await event.edit(text_of("noreply"))
    if len(data["items"]) >= MAX_POSTS:
        return await event.edit(text_of("limit").format(MAX_POSTS))
    reply = await event.client.get_messages(event.chat_id, event.reply_to_message_id)
    preview = " ".join((reply.text or reply.caption or "Media").split())[:40].replace("`", "'")
    data = load(event.client)
    # The first post of an empty queue waits one interval as well.
    if not data["items"]:
        data["last"] = time.time()
    data["items"].append({"chat": event.chat_id, "message": reply.id, "preview": preview})
    save(event.client, data)
    await event.edit(text_of("add").format(len(data["items"])))


@client.Command(command="QueueList")
async def queue_list(event):
    data = load(event.client)
    if not data["items"]:
        return await event.edit(text_of("empty"))
    lines = [text_of("list"), ""]
    lines += [f"`#{number}` `{post['preview']}`" for number, post in enumerate(data["items"][:30], 1)]
    state = client.STRINGS["On"] if data["on"] else client.STRINGS["Off"]
    lines += ["", f"**{client.STR} Channel:** ( `{data['title']}` )", f"**{client.STR} Posts:** ( `{len(data['items'])}` )",
              f"**{client.STR} Queue:** ( `{state}` )", f"**{client.STR} Every:** ( `{data['sleep']}m` )"]
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"DelQueue\s+(\d+)")
async def queue_del(event):
    data, number = load(event.client), int(event.pattern_match.group(1))
    if not 1 <= number <= len(data["items"]):
        return await event.edit(text_of("notin"))
    data["items"].pop(number - 1)
    save(event.client, data)
    await event.edit(text_of("del").format(number))


@client.Command(command="CleanQueueList")
async def queue_clean(event):
    save(event.client, {**load(event.client), "items": []})
    await event.edit(text_of("clean"))


@client.Command(command="QueueNow", allowedits=False)
async def queue_now(event):
    error = await publish(event.client)
    if error is None:
        return await event.edit(text_of("empty"))
    await event.edit(text_of("error").format(error) if error else text_of("sent"))


@client.Command(command=r"Queue\s+(On|Off)")
async def queue_power(event):
    value = event.pattern_match.group(1).lower() == "on"
    save(event.client, {**load(event.client), "on": value})
    await event.edit(text_of("change").format(client.STRINGS["On"] if value else client.STRINGS["Off"]))


@client.Command(command=r"SetQueueSleep\s+(\d+)")
async def queue_sleep(event):
    value = max(1, min(int(event.pattern_match.group(1)), 10080))
    save(event.client, {**load(event.client), "sleep": value})
    await event.edit(text_of("sleep").format(value))
