import asyncio
import re
import tempfile
import time
from pathlib import Path
from traceback import format_exc

from pyrogram import Client, enums
from pyrogram.errors import (
    FloodWait, PasswordHashInvalid, PhoneCodeEmpty, PhoneCodeExpired, PhoneCodeInvalid,
    PhoneNumberBanned, PhoneNumberFlood, PhoneNumberInvalid, SessionPasswordNeeded,
)

from TNTSelf import client, config, conversation
from TNTSelf.compat import Button, markup, send_file
from TNTSelf.sessions import is_valid, to_pyrogram
from .Menus import main_menu
from .common import save_sessions, user_data
from TNTSelf.functions.strings import themed
from TNTSelf.functions.strings import hbold


STRINGS = {
    "choose": "📦 **Install Self**\n\nChoose How You Want To Connect Your Telegram Account.",
    "by_phone": "📱 Login With Phone Number",
    "by_session": "🔐 Import An Existing StringSession",
    "session_prompt": "**֍ 📎 Send Your Existing StringSession As A Text File Or Paste It Here.**\n\nThe Session Must Belong To The Verified Phone Number On This Account. Send /cancel To Stop.",
    "session_invalid": "❌ The Session Is Invalid, Unauthorized, Or Does Not Match Your Verified Phone Number.",
    "session_type": "**֍ ❌ Send A Text Session File Or Paste A Valid StringSession.**",
    "code": "🔐 **A Telegram Login Code Has Been Sent.**\n\nSend The Code With Or Without Spaces. Send /cancel To Stop.",
    "password": "🔒 **Two-step Verification Is Enabled.**\nSend Your 2FA Password. Send /cancel To Stop.",
    "cancel": "Installation Cancelled.",
    "expired": "The Request Timed Out. Please Start The Installation Again.",
    "already": "This Account Is Already Active On The Server.",
    "no_expire": "You Need An Active Subscription Before Installing Self.",
    "need_phone": "First Send /start And Verify Your Phone Number Using Telegram's Contact Button.",
    "success": "✅ **Self Has Been Installed Successfully.**\n\nYour Account Is Now Ready To Use.",
    "failed": "❌ **Installation Failed.**\n\n{reason}",
    "wait": "**֍ ⏳ Processing Your Request. Please Wait...**",
    "session_sent": "**֍ 🔐 Your StringSession Is Attached As A Private File. Keep It Secret; Anyone With It Can Access Your Telegram Account.**",
}


def _text(key, **values):
    return STRINGS[key].format(**values)


def _eligible(user_id):
    data = user_data(user_id)
    return int(data.get("Expires", 0)) > 0 or int(user_id) in client.ADMINS


def _phone_digits(value):
    return re.sub(r"\D", "", str(value or ""))


async def _send_session_file(user_id, session_string):
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write(session_string)
            path = Path(stream.name)
        await send_file(client.bot, user_id, str(path), caption=_text("session_sent"), force_document=True)
    except Exception:
        client.LOGS.exception("Could not deliver the session file to user %s", user_id)
    finally:
        if path:
            path.unlink(missing_ok=True)


def _temp_client(session_string=None):
    return Client(
        "tntinstall", api_id=config.APIID, api_hash=config.APIHASH, in_memory=True,
        session_string=session_string, parse_mode=enums.ParseMode.MARKDOWN, no_updates=True,
    )


async def _export(temp, user_id):
    """Pyrogram string with the real user id (converted Telethon strings carry 0)."""
    await temp.storage.user_id(user_id)
    return await temp.export_session_string()


async def _close(temp):
    try:
        await temp.disconnect()
    except Exception:
        pass


async def _activate_session(user_id, session_string, verified_phone):
    """Validate ownership, persist the session and start its Self runtime."""
    if not _eligible(user_id):
        raise PermissionError("An Active Subscription Is Required To Install Self.")
    if not is_valid(session_string):
        raise ValueError("Unsupported Session Format.")
    temp = _temp_client(session_string=to_pyrogram(session_string, config.APIID, is_bot=False))
    try:
        await temp.connect()
        me = await temp.get_me()
        actual_phone = _phone_digits(getattr(me, "phone_number", ""))
        expected_phone = _phone_digits(verified_phone)
        if not actual_phone or not expected_phone or actual_phone != expected_phone:
            raise ValueError("Session Phone Does Not Match The Verified Phone.")
        canonical_session = await _export(temp, me.id)
    finally:
        await _close(temp)

    sessions = client.DB.get_key("SESSIONS")
    if not isinstance(sessions, dict):
        sessions = dict(config.SESSIONS)
    sessions[f"User-{user_id}"] = canonical_session
    save_sessions(sessions)

    telegram_client = await client.create_client(f"User-{user_id}", canonical_session)
    if telegram_client is None:
        sessions.pop(f"User-{user_id}", None)
        save_sessions(sessions)
        raise RuntimeError("The Session Was Valid, But The Self Runtime Could Not Start.")

    data = user_data(user_id)
    data["Runned"] = True
    data["ExTime"] = time.time()
    client.DB.set_key(user_id, data)
    return canonical_session


async def _quiet_delete(message):
    try:
        await message.delete()
    except Exception:
        pass


async def _check_request(event):
    user_id = int(event.sender_id or 0)
    if not event.is_private:
        await event.answer("Self Installation Is Available Only In A Private Chat With The Bot.", show_alert=True)
        return None
    if not _eligible(user_id):
        await event.answer(_text("no_expire"), show_alert=True)
        return None
    if user_id in client.clients and client.clients[user_id].is_connected:
        await event.answer(_text("already"), show_alert=True)
        return None
    data = user_data(user_id)
    phone = str(data.get("Phone") or "").strip()
    if not data.get("PhoneVerified") or not phone:
        await event.answer(_text("need_phone"), show_alert=True)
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
        status = await client.bot.send_message(event.chat_id, _text("wait"))
        temp = _temp_client()
        await temp.connect()
        sent_code = await temp.send_code(phone)

        code_msg = await conversation.ask(client.bot, event.chat_id, _text("code"), timeout=240)
        code = (code_msg.raw_text or "").replace(" ", "").strip()
        await _quiet_delete(code_msg)
        if code.lower() == "/cancel":
            return await status.edit(themed(_text("cancel")), buttons=main_menu(user_id))
        try:
            await temp.sign_in(phone, sent_code.phone_code_hash, code)
        except SessionPasswordNeeded:
            password_msg = await conversation.ask(client.bot, event.chat_id, _text("password"), timeout=240)
            password = (password_msg.raw_text or "").strip()
            await _quiet_delete(password_msg)
            if password.lower() == "/cancel":
                return await status.edit(themed(_text("cancel")), buttons=main_menu(user_id))
            await temp.check_password(password)

        me = await temp.get_me()
        if _phone_digits(getattr(me, "phone_number", "")) != _phone_digits(phone):
            raise ValueError("The Authorized Account Does Not Match The Verified Phone.")
        session_string = await _export(temp, me.id)
        await _close(temp)
        temp = None
        await _activate_session(user_id, session_string, phone)

        await status.edit(_text("success"), buttons=main_menu(user_id))
        await _send_session_file(user_id, session_string)
    except asyncio.TimeoutError:
        if status:
            await status.edit(themed(_text("expired")), buttons=main_menu(user_id))
        else:
            await event.answer(_text("expired"), show_alert=True)
    except conversation.AlreadyWaiting:
        await event.answer("Another Prompt Is Already Waiting For Your Answer. Send /cancel First.", show_alert=True)
    except (PhoneNumberInvalid, PhoneNumberBanned, PhoneCodeInvalid,
            PhoneCodeEmpty, PhoneCodeExpired, PasswordHashInvalid) as exc:
        client.LOGS.warning("Telegram login rejected for %s: %s", user_id, type(exc).__name__)
        message = _text("failed", reason="The Phone Number, Login Code, Or Password Is Invalid.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, show_alert=True)
    except (PhoneNumberFlood, FloodWait) as exc:
        wait = getattr(exc, "value", 0)
        message = _text("failed", reason=f"Telegram Has Temporarily Limited Login Attempts. {wait} Seconds Before Trying Again.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, show_alert=True)
    except Exception:
        client.LOGS.error("Self Installation Failed For %s:\n%s", user_id, format_exc())
        try:
            await client.bot.send_message(
                config.LOG_GROUP_ID or config.REALM,
                hbold(f"Self Installation Failed | User={user_id}\n{format_exc()[-3000:]}"),
                parse_mode="html",
            )
        except Exception:
            client.LOGS.exception("Could not forward install error")
        message = _text("failed", reason="An Internal Error Occurred. The Administrator Has Been Notified.")
        if status:
            await status.edit(message, buttons=main_menu(user_id))
        else:
            await event.answer(message, show_alert=True)
    finally:
        if temp is not None:
            await _close(temp)


@client.Callback(data="InstallBySession", onlysubs=False)
async def install_by_session(event):
    checked = await _check_request(event)
    if not checked:
        return
    user_id, data, phone = checked
    status = None
    session_path = None
    try:
        status = await client.bot.send_message(event.chat_id, _text("session_prompt"))
        incoming = await conversation.ask(client.bot, event.chat_id, timeout=180)
        raw = (incoming.raw_text or "").strip()
        if raw.lower() == "/cancel":
            await _quiet_delete(incoming)
            return await status.edit(themed(_text("cancel")), buttons=main_menu(user_id))

        if incoming.document:
            if int(incoming.document.file_size or 0) > 16384:
                await _quiet_delete(incoming)
                return await status.edit(_text("session_type"), buttons=main_menu(user_id))
            handle = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
            session_path = Path(handle.name)
            handle.close()
            await incoming.download(file_name=str(session_path))
            raw = session_path.read_text(encoding="utf-8").strip()
        await _quiet_delete(incoming)

        if not raw or len(raw) > 8192 or "\n" in raw or "\r" in raw:
            return await status.edit(_text("session_type"), buttons=main_menu(user_id))
        try:
            await _activate_session(user_id, raw, phone)
        except Exception as exc:
            client.LOGS.warning("Existing session rejected for %s: %s", user_id, type(exc).__name__)
            return await status.edit(themed(_text("session_invalid")), buttons=main_menu(user_id))

        await status.edit(_text("success"), buttons=main_menu(user_id))
    except asyncio.TimeoutError:
        if status:
            await status.edit(themed(_text("expired")), buttons=main_menu(user_id))
        else:
            await event.answer(_text("expired"), show_alert=True)
    except conversation.AlreadyWaiting:
        await event.answer("Another Prompt Is Already Waiting For Your Answer. Send /cancel First.", show_alert=True)
    except Exception:
        client.LOGS.error("StringSession Installation Failed For %s:\n%s", user_id, format_exc())
        if status:
            await status.edit(_text("failed", reason="Could Not Read Or Initialize This Session."), buttons=main_menu(user_id))
        else:
            await event.answer(_text("session_invalid"), show_alert=True)
    finally:
        if session_path:
            session_path.unlink(missing_ok=True)
