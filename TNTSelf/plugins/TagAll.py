"""Mention the members of a group in small batches, in the background."""
import asyncio
import html

from pyrogram import enums
from pyrogram.errors import FloodWait

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Tag All"
__INFO__ = {
    "Help": "To Tag The Members Of Groups!",
    "Commands": {
        "{CMD}TagAll <Text>": {"Help": "To Tag All Members", "Input": {"<Text>": "Text Above The Mentions ( Optional )"}, "Note": "Reply To A Message To Send The Tags As Reply To It. Using It Too Much Can Limit Your Account."},
        "{CMD}TagAdmins <Text>": {"Help": "To Tag Admins", "Input": {"<Text>": "Text Above The Mentions ( Optional )"}},
        "{CMD}TagStop": {"Help": "To Stop Tagging In This Chat"},
        "{CMD}SetTagCount <Count>": {"Help": "To Set Mentions Count Of Every Message", "Input": {"<Count>": "Mentions ( 1-10 )"}, "Note": "Telegram May Not Notify More Than 5 Mentions In One Message."},
        "{CMD}SetTagSleep <Time>": {"Help": "To Set Sleep Between Tag Messages", "Input": {"<Time>": "Sleep Time ( 1-60 )Seconds"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notuser": "**{STR} The Users To Tag In This Chat Is Not Found!**",
    "running": "**{STR} The Tag Is Alredy Running In This Chat!**",
    "tagging": "**{STR} Tagging** ( `{}` ) **Users ...**\n**{STR} To Stop:** `{}TagStop`",
    "tagged": "**{STR} Tagged** ( `{}` ) **Users Completed!**",
    "error": "**{STR} The Tag Is Stopped After** ( `{}` ) **Users!**\n**{STR} Error:** ( `{}` )",
    "stopped": "**{STR} The Tag Has Been Stopped!**",
    "notrun": "**{STR} No Tag Is Running In This Chat!**",
    "count": "**{STR} The Tag Count Was Set To** ( `{}` )",
    "sleep": "**{STR} The Tag Sleep Was Set To** ( `{}` )",
}

KEY = "TAGALL"
TASKS = {}  # (account, chat) -> running task


def load(app):
    return {"count": 5, "sleep": 3, **(app.DB.get_key(KEY) or {})}


async def send_tags(app, chat_id, text, reply_to):
    with untouched():
        await app.send_message(chat_id, text, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to)


async def tag(event, admins, text):
    app, chat_id = event.client, event.chat_id
    done = 0
    try:
        options = {"filter": enums.ChatMembersFilter.ADMINISTRATORS} if admins else {}
        staff = (enums.ChatMemberStatus.OWNER, enums.ChatMemberStatus.ADMINISTRATOR)
        users = [member.user async for member in app.get_chat_members(chat_id, **options)
                 if member.user and not (member.user.is_bot or member.user.is_self or member.user.is_deleted)
                 and (not admins or member.status in staff)]  # basic groups ignore the filter
        if not users:
            return await event.edit(client.getstrings(STRINGS)["notuser"])
        await event.edit(client.getstrings(STRINGS)["tagging"].format(len(users), client.CMD))
        settings = load(app)
        header = f"{html.escape(text)}\n\n" if text else ""
        for start in range(0, len(users), settings["count"]):
            batch = users[start:start + settings["count"]]
            mentions = " - ".join(
                f'<a href="tg://user?id={user.id}">{html.escape((user.first_name or str(user.id))[:20])}</a>'
                for user in batch)
            try:
                await send_tags(app, chat_id, header + mentions, event.reply_to_message_id)
            except FloodWait as wait:
                await asyncio.sleep(wait.value + 1)
                await send_tags(app, chat_id, header + mentions, event.reply_to_message_id)
            done += len(batch)
            await asyncio.sleep(settings["sleep"])
        await event.edit(client.getstrings(STRINGS)["tagged"].format(done))
    except asyncio.CancelledError:
        await event.edit(client.getstrings(STRINGS)["stopped"])
    except Exception as error:
        client.LOGS.warning("Tag in %s failed: %s", chat_id, error)
        await event.edit(client.getstrings(STRINGS)["error"].format(done, str(error)[:150]))


@client.Command(command=r"Tag(All|Admins)(?:\s+([\s\S]+))?", allowedits=False)
async def tag_start(event):
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    key = (event.client.me.id, event.chat_id)
    if key in TASKS:
        return await event.edit(client.getstrings(STRINGS)["running"])
    admins = event.pattern_match.group(1).lower() == "admins"
    text = (event.pattern_match.group(2) or "").strip()[:2000]
    # Runs in the background: big groups take longer than a command may.
    task = asyncio.create_task(tag(event, admins, text))
    TASKS[key] = task
    task.add_done_callback(lambda _: TASKS.pop(key, None))


@client.Command(command="TagStop")
async def tag_stop(event):
    task = TASKS.get((event.client.me.id, event.chat_id))
    if not task:
        return await event.edit(client.getstrings(STRINGS)["notrun"])
    task.cancel()
    await event.edit(client.getstrings(STRINGS)["stopped"])


@client.Command(command=r"SetTag(Count|Sleep)\s+(\d+)")
async def tag_setting(event):
    field, value = event.pattern_match.group(1).lower(), int(event.pattern_match.group(2))
    value = max(1, min(value, 10 if field == "count" else 60))
    event.client.DB.set_key(KEY, {**load(event.client), field: value})
    await event.edit(client.getstrings(STRINGS)[field].format(value))
