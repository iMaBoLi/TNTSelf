import json
import tempfile
from pathlib import Path
from traceback import format_exc

from telethon import Button
from TNTSelf import client
from .Menus import user_menu, selfinfo_menu, convert_expire
from .common import is_admin, parse_positive_minutes, user_data, redact_sensitive

STRINGS = {
    "getid": "Send the user’s numeric Telegram ID:",
    "getadd": "➕ **Add subscription time**\n\nUser ID: `{user_id}`\n\nSend the number of minutes. Multiplication is supported, e.g. `1440*5` = 5 days.\n\nSend /cancel to cancel.",
    "getdel": "➖ **Reduce subscription time**\n\nUser ID: `{user_id}`\n\nSend the number of minutes. Multiplication is supported, e.g. `1440*5`.\n\nSend /cancel to cancel.",
    "user": "👤 **User Management**\nID: `{user_id}`",
    "selfinfo": "📊 **User Account Details**\nID: `{user_id}`",
    "badnumber": "⚠️ **Invalid time value**\n\nSend a positive number of minutes or a multiplication expression such as `1440*5`.\nExample: `60*24` = 1 day.",
    "cancel": "↩️ **Operation cancelled.**",
    "done": "✅ **Subscription updated successfully**\n\n━━━━━━━━━━━━━━━━\n👤 **User:** `{user_id}`\n🕒 **New remaining time:**\n`{expire}`\n━━━━━━━━━━━━━━━━", 
    "notify_add": "🎉 **Your subscription has been extended!**\n\n━━━━━━━━━━━━━━━━\n🕒 **Time remaining:**\n`{expire}`\n━━━━━━━━━━━━━━━━",
    "notify_del": "ℹ️ **Your subscription time has been adjusted.**\n\n━━━━━━━━━━━━━━━━\n🕒 **Time remaining:**\n`{expire}`\n━━━━━━━━━━━━━━━━",
    "session": "🔐 **User Session {user_id}:**\n\n`{session}`",
    "no_session": "No user session is stored for this account.",
    "bot_session": "🤖 **Custom Bot Session {user_id}:**\n\n`{session}`",
    "no_bot": "No custom bot session is stored for this account.",
}


async def _ask(event, prompt):
    """Ask the current user for one reply, tracked by Telethon's conversation."""
    async with client.bot.conversation(event.chat_id, timeout=120, exclusive=True) as conv:
        await conv.send_message(prompt)
        response = await conv.get_response()
        value = (response.raw_text or "").strip()
        try:
            await response.delete()
        except Exception:
            client.LOGS.debug("Could not delete a bot conversation reply", exc_info=True)
        return value


@client.BotCommand(pattern=r"/user", onlyadmins=True)
async def userpanel(event):
    value = await _ask(event, client.getstrings(STRINGS)["getid"])
    if value.lower() == "/cancel" or not value.isdecimal():
        return await event.reply(client.getstrings(STRINGS)["cancel"])
    user_id = int(value)
    try:
        user = await client.bot.get_entity(user_id)
        mention = client.functions.mention(user)
    except Exception:
        mention = str(user_id)
    user_data(user_id)
    await event.reply(
        client.getstrings(STRINGS)["user"].format(user_id=user_id) + f"\n{mention}",
        buttons=user_menu(user_id)
    )


async def _change_expiry(event, adding):
    if not is_admin(event.sender_id):
        return await event.answer("Administrator access is required.", alert=True)
    user_id = int(event.data_match.group(1).decode("utf-8"))
    prompt_key = "getadd" if adding else "getdel"
    value = await _ask(event, client.getstrings(STRINGS)[prompt_key].format(user_id=user_id))
    try:
        minutes = parse_positive_minutes(value)
    except ValueError:
        return await event.respond(client.getstrings(STRINGS)["badnumber"])
    data = user_data(user_id)
    current = max(0, int(data.get("Expires", 0)))
    data["Expires"] = current + minutes if adding else max(0, current - minutes)
    client.DB.set_key(user_id, data)
    await event.respond(client.getstrings(STRINGS)["done"].format(
        user_id=user_id, expire=convert_expire(data["Expires"])
    ))
    try:
        notice_key = "notify_add" if adding else "notify_del"
        await client.bot.send_message(
            user_id,
            client.getstrings(STRINGS)[notice_key].format(expire=convert_expire(data["Expires"]))
        )
    except Exception:
        pass
    await event.edit(buttons=user_menu(user_id))


@client.Callback(data=r"AddExpire:(\d+)", onlysubs=False, onlyadmins=True)
async def add_expire(event):
    await _change_expiry(event, True)


@client.Callback(data=r"DelExpire:(\d+)", onlysubs=False, onlyadmins=True)
async def delete_expire(event):
    await _change_expiry(event, False)


@client.Callback(data=r"SelfInfo:(\d+)", onlysubs=False, onlyadmins=True)
async def self_info(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    await event.edit(client.getstrings(STRINGS)["selfinfo"].format(user_id=user_id), buttons=selfinfo_menu(user_id))


@client.Callback(data=r"GetSessionString:(\d+)", onlysubs=False, onlyadmins=True)
async def get_session(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    sessions = client.DB.get_key("SESSIONS") or {}
    session = sessions.get(f"User-{user_id}")
    if not session:
        return await event.answer(client.getstrings(STRINGS)["no_session"], alert=True)
    # Send the credential only in a private admin chat; never expose it in a group.
    if not event.is_private:
        return await event.answer("For security, request this information in a private chat with the bot.", alert=True)
    await event.respond(client.getstrings(STRINGS)["session"].format(user_id=user_id, session=session))


@client.Callback(data=r"GetBotSessionString:(\d+)", onlysubs=False, onlyadmins=True)
async def get_bot_session(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    telegram_client = client.clients.get(user_id)
    session = telegram_client.DB.get_key("BOTSESSION") if telegram_client else None
    if not session:
        return await event.answer(client.getstrings(STRINGS)["no_bot"], alert=True)
    if not event.is_private:
        return await event.answer("For security, request this information in a private chat with the bot.", alert=True)
    await event.respond(client.getstrings(STRINGS)["bot_session"].format(user_id=user_id, session=session))


@client.Callback(data=r"GetFavCmds:(\d+)", onlysubs=False, onlyadmins=True)
async def get_favorites(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    telegram_client = client.clients.get(user_id)
    commands = getattr(telegram_client, "COMMANDS", client.COMMANDS) if telegram_client else client.COMMANDS
    top = sorted(commands.values(), key=lambda item: int(item.get("count", 0) or 0), reverse=True)[:10]
    result = "\n".join(item.get("command", "") for item in top if item.get("command")) or "No data available."
    await event.respond(f"⭐ Top Commands for User `{user_id}`\n\n{result}")


@client.Callback(data=r"GetSelfDB:(\d+)", onlysubs=False, onlyadmins=True)
async def get_self_db(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    telegram_client = client.clients.get(user_id)
    if not telegram_client:
        return await event.answer("This user’s Self session is not active.", alert=True)
    payload = json.dumps(redact_sensitive(telegram_client.DB.cache), ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False) as stream:
        stream.write(payload)
        path = stream.name
    try:
        await event.respond(f"🗂 Self Database `{user_id}`", file=path)
    finally:
        Path(path).unlink(missing_ok=True)
