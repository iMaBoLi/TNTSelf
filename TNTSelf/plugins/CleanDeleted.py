"""Remove the deleted accounts from a group."""
import asyncio

from pyrogram import enums
from pyrogram.errors import FloodWait

from TNTSelf import client

__NAME__ = "Clean Deleted"
__INFO__ = {
    "Help": "To Clean Deleted Accounts From Groups!",
    "Commands": {
        "{CMD}CleanDeleted": {"Help": "To Clean Deleted Accounts", "Note": "You Must Be Admin With Ban Users Access."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notacs": "**{STR} You Do Not Have Access To Kick Users!**",
    "empty": "**{STR} No Deleted Accounts Found In This Chat!**",
    "cleaning": "**{STR} Cleaning** ( `{}` ) **Deleted Accounts ...**",
    "cleaned": "**{STR} Cleaned** ( `{}` ) **Deleted Accounts Of** ( `{}` )",
}


async def remove(app, chat, user_id):
    await app.ban_chat_member(chat.id, user_id)
    if chat.type != enums.ChatType.GROUP:  # basic groups have no ban list
        await app.unban_chat_member(chat.id, user_id)


@client.Command(command="CleanDeleted", allowedits=False)
async def clean_deleted(event):
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    if not await event.checkAdmin(ban_users=True):
        return await event.edit(client.getstrings(STRINGS)["notacs"])
    app = event.client
    users = [member.user.id async for member in app.get_chat_members(event.chat_id)
             if member.user and member.user.is_deleted]
    if not users:
        return await event.edit(client.getstrings(STRINGS)["empty"])
    await event.edit(client.getstrings(STRINGS)["cleaning"].format(len(users)))
    cleaned = 0
    for user_id in users:
        try:
            try:
                await remove(app, event.chat, user_id)
            except FloodWait as wait:
                await asyncio.sleep(wait.value + 1)
                await remove(app, event.chat, user_id)
            cleaned += 1
        except Exception as error:
            client.LOGS.warning("Could not remove deleted account %s: %s", user_id, error)
        await asyncio.sleep(1)
    await event.edit(client.getstrings(STRINGS)["cleaned"].format(cleaned, len(users)))
