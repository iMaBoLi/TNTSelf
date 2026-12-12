import asyncio
import re
import tempfile
import time
from pathlib import Path
from traceback import format_exc

from telethon import Button, TelegramClient
from telethon.errors import (
    PhoneCodeEmptyError, PhoneCodeExpiredError, PhoneCodeInvalidError,
    PhoneNumberBannedError, PhoneNumberFloodError, PhoneNumberInvalidError,
    SessionPasswordNeededError, PasswordHashInvalidError, FloodWaitError,
)
from telethon.sessions import StringSession

from TNTSelf import client, config
from .Menus import main_menu
from .common import save_sessions, user_data


STRINGS = {
    "choose": "📦 **Install Self**\n\nChoose how you want to connect your Telegram account.",
    "by_phone": "📱 Login with phone number",
    "by_session": "🔐 Import an existing StringSession",
    "session_prompt": "📎 Send your existing StringSession as a text file or paste it here.\n\nThe session must belong to the verified phone number on this account. Send /cancel to stop.",
    "session_invalid": "❌ The session is invalid, unauthorized, or does not match your verified phone number.",
    "session_type": "❌ Send a text session file or paste a valid StringSession.",
    "code": "🔐 **A Telegram login code has been sent.**\n\nSend the code with or without spaces. Send /cancel to stop.",
    "password": "🔒 **Two-step verification is enabled.**\nSend your 2FA password. Send /cancel to stop.",
    "cancel": "Installation cancelled.",
    "expired": "The request timed out. Please start the installation again.",
    "already": "This account is already active on the server.",
    "no_expire": "You need an active subscription before installing Self.",
    "need_phone": "First send /start and verify your phone number using Telegram's contact button.",
    "success": "✅ **Self has been installed successfully.**\n\nYour account is now ready to use.",
    "failed": "❌ **Installation failed.**\n\n{reason}",
    "wait": "⏳ Processing your request. Please wait...",
    "session_sent": "🔐 Your StringSession is attached as a private file. Keep it secret; anyone with it can access your Telegram account.",
}


def _text(key, **values):
    from TNTSelf.functions.i18n import localize_bot_text
    return localize_bot_text(STRINGS[key]).format(**values)


def _eligible(user_id):
    data = user_data(user_id)
    return int(data.get("Expires", 0)) > 0 or int(user_id) in client.ADMINS


def _phone_digits(value):
    return re.sub(r"\\D", "", str(value or ""))


async def _send_session_file(user_id, session_string):
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write(session_string)
            path = Path(stream.name)
        await client.bot.send_file(user_id, str(path), caption=_text("session_sent"), force_document=True)
    except Exception:
        client.LOGS.exception("Could not deliver the session file to user %s", user_id)
    finally:
        if path:
            path.unlink(missing_ok=True)


async def _activate_session(user_id, session_string, verified_phone):
    """Validate ownership, persist the session and start its Self runtime."""
    if not _eligible(user_id):
        raise PermissionError("An active subscription is required to install Self.")
    temp = TelegramClient(StringSession(session_string), config.APIID, config.APIHASH, loop=client.LOOP)
    try:
        await temp.connect()
        if not await temp.is_user_authorized():
            raise ValueError("Session is not authorized.")
        me = await temp.get_me()
        actual_phone = _phone_digits(getattr(me, "phone", ""))
        expected_phone = _phone_digits(verified_phone)
        if not actual_phone or not expected_phone or actual_phone != expected_phone:
            raise ValueError("Session phone does not match the verified phone.")
        canonical_session = temp.session.save()
    finally:
        await temp.disconnect()

    sessions = client.DB.get_key("SESSIONS")
    if not isinstance(sessions, dict):
        sessions = dict(config.SESSIONS)
    sessions[f"User-{user_id}"] = canonical_session
    save_sessions(sessions)

    telegram_client = await client.create_client(f"User-{user_id}", canonical_session)
    if telegram_client is None:
        sessions.pop(f"User-{user_id}", None)
        save_sessions(sessions)
        raise RuntimeError("The session was valid, but the Self runtime could not start.")

    data = user_data(user_id)
    data["Runned"] = True
    data["ExTime"] = time.time()
    client.DB.set_key(user_id, data)
    return canonical_session


async def _check_request(event):
    user_id = int(event.sender_id or 0)
    if not event.is_private:
        await event.answer("Self installation is available only in a private chat with the bot.", alert=True)
        return None
    if not _eligible(user_id):
        await event.answer(_text("no_expire"), alert=True)
        return None
    if user_id in client.clients and client.clients[user_id].is_connected():
        await event.answer(_text("already"), alert=True)
        return None
    data = user_data(user_id)
    phone = str(data.get("Phone") or "").strip()
    if not data.get("PhoneVerified") or not phone:
        await event.answer(_text("need_phone"), alert=True)
        return None
    return user_id, data, phone


@client.Callback(data="InstallSelf", onlysubs=False)
async def installself(event):
    checked = await _check_request(event)
    if not checked:
        return
    await event.edit(
        _text("choose"),
        buttons=[
            [Button.inline(_text("by_phone"), data="InstallByPhone")],
            [Button.inline(_text("by_session"), data="InstallBySession")],
            [Button.inline("Back", data="BackBotMenu")],
        ],
    )


@client.Callback(data="InstallByPhone", onlysubs=False)
async def install_by_phone(event):
    checked = await _check_request(event)
    if not checked:
        return
    user_id, data, phone = checked
    status = None
    temp = None
    try:
        async with client.bot.conversation(event.chat_id, timeout=240, exclusive=True) as conv:
            status = await conv.send_message(_text("wait"), buttons=None)
            temp = TelegramClient(StringSession(), config.APIID, config.APIHASH, loop=client.LOOP)
            await temp.connect()
            sent_code = await temp.send_code_request(phone)

            code_prompt = await conv.send_message(_text("code"))
            code_msg = await conv.get_response()
            code = (code_msg.raw_text or "").replace(" ", "").strip()
            if code.lower() == "/cancel":
                await code_msg.delete()
                await code_prompt.delete()
                return await status.edit(_text("cancel"), buttons=main_menu(user_id))
            await code_msg.delete()
            await code_prompt.delete()
            try:
                await temp.sign_in(phone=phone, code=code, phone_code_hash=sent_code.phone_code_hash)
            except SessionPasswordNeededError:
                password_prompt = await conv.send_message(_text("password"))
                password_msg = await conv.get_response()
                password = (password_msg.raw_text or "").strip()
                if password.lower() == "/cancel":
                    await password_msg.delete()
                    await password_prompt.delete()
                    return await status.edit(_text("cancel"), buttons=main_menu(user_id))
                await password_msg.delete()
                await password_prompt.delete()
                await temp.sign_in(password=password)

            if not await temp.is_user_authorized():
                raise RuntimeError("Telegram did not authorize this session.")
            me = await temp.get_me()
            if _phone_digits(getattr(me, "phone", "")) != _phone_digits(phone):
                raise ValueError("The authorized account does not match the verified phone.")
            session_string = temp.session.save()
            await temp.disconnect()
            temp = None
            await _activate_session(user_id, session_string, phone)

        await status.edit(_text("success"), buttons=main_menu(user_id))
        await _send_session_file(user_id, session_string)
    except asyncio.TimeoutError:
        if status:
            await status.edit(_text("expired"), buttons=main_menu(user_id))
        else:
            await event.answer(_text("expired"), alert=True)
    except (PhoneNumberInvalidError, PhoneNumberBannedError, PhoneCodeInvalidError,
            PhoneCodeEmptyError, PhoneCodeExpiredError, PasswordHashInvalidError) as exc:
        client.LOGS.warning("Telegram login rejected for %s: %s", user_id, type(exc).__name__)
        message = _text("failed", reason="The phone number, login code, or password is invalid.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, alert=True)
    except (PhoneNumberFloodError, FloodWaitError) as exc:
        wait = getattr(exc, "seconds", 0)
        message = _text("failed", reason=f"Telegram has temporarily limited login attempts. {wait} seconds before trying again.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, alert=True)
    except Exception:
        client.LOGS.error("Self installation failed for %s:\\n%s", user_id, format_exc())
        try:
            await client.bot.send_message(
                config.LOG_GROUP_ID or config.REALM,
                f"Self installation failed | user={user_id}\\n{format_exc()[-3000:]}",
                parse_mode=None,
            )
        except Exception:
            client.LOGS.exception("Could not forward install error")
        message = _text("failed", reason="An internal error occurred. The administrator has been notified.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, alert=True)
    finally:
        if temp is not None:
            await temp.disconnect()


@client.Callback(data="InstallBySession", onlysubs=False)
async def install_by_session(event):
    checked = await _check_request(event)
    if not checked:
        return
    user_id, data, phone = checked
    status = None
    session_path = None
    try:
        async with client.bot.conversation(event.chat_id, timeout=180, exclusive=True) as conv:
            status = await conv.send_message(_text("session_prompt"), buttons=None)
            incoming = await conv.get_response()
            raw = (incoming.raw_text or "").strip()
            if raw.lower() == "/cancel":
                await incoming.delete()
                return await status.edit(_text("cancel"), buttons=main_menu(user_id))

            if getattr(incoming, "file", None):
                size = int(getattr(incoming.file, "size", 0) or 0)
                if size > 16384:
                    await incoming.delete()
                    return await status.edit(_text("session_type"), buttons=main_menu(user_id))
                handle = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
                session_path = Path(handle.name)
                handle.close()
                await incoming.download_media(file=str(session_path))
                raw = session_path.read_text(encoding="utf-8").strip()
            await incoming.delete()

            if not raw or len(raw) > 8192 or "\\n" in raw or "\\r" in raw:
                return await status.edit(_text("session_type"), buttons=main_menu(user_id))
            try:
                StringSession(raw)
                await _activate_session(user_id, raw, phone)
            except Exception as exc:
                client.LOGS.warning("Existing session rejected for %s: %s", user_id, type(exc).__name__)
                return await status.edit(_text("session_invalid"), buttons=main_menu(user_id))

        await status.edit(_text("success"), buttons=main_menu(user_id))
    except asyncio.TimeoutError:
        if status:
            await status.edit(_text("expired"), buttons=main_menu(user_id))
        else:
            await event.answer(_text("expired"), alert=True)
    except Exception:
        client.LOGS.error("StringSession installation failed for %s:\\n%s", user_id, format_exc())
        if status:
            await status.edit(_text("failed", reason="Could not read or initialize this session."), buttons=main_menu(user_id))
        else:
            await event.answer(_text("session_invalid"), alert=True)
    finally:
        if session_path:
            session_path.unlink(missing_ok=True)
