import asyncio
import time
from traceback import format_exc

from telethon import Button, TelegramClient, types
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
    "phone": "📱 **Connect your Telegram account**\n\nShare your own number with the button below, or type it manually in international format (example: +989121234567).\n\n🔒 Your number is used only to request a Telegram login code.",
    "contact": "❌ Please share your own phone number using Telegram’s contact button.",
    "code": "🔐 **A Telegram login code has been sent.**\n\nSend the code with or without spaces. Send /cancel to stop.",
    "password": "🔒 **Two-step verification is enabled.**\nSend your 2FA password. Send /cancel to stop.",
    "cancel": "Installation cancelled.",
    "expired": "The request timed out. Please start the installation again.",
    "already": "This account is already active on the server.",
    "no_expire": "You need an active subscription before installing Self.",
    "success": "✅ **Self has been installed successfully.**\n\nYour account is now ready to use.",
    "failed": "❌ **Installation failed.**\n\n{reason}",
    "wait": "⏳ Processing your request. Please wait...",
}


def _text(key, **values):
    from TNTSelf.functions.i18n import localize_bot_text
    return localize_bot_text(STRINGS[key]).format(**values)


@client.Callback(data="InstallSelf", onlysubs=False)
async def installself(event):
    user_id = int(event.sender_id)
    if not event.is_private:
        return await event.answer("Self installation is available only in a private chat with the bot.", alert=True)
    data = user_data(user_id)
    if user_id in client.clients and client.clients[user_id].is_connected():
        return await event.answer(_text("already"), alert=True)
    if int(data.get("Expires", 0)) <= 0 and user_id not in client.ADMINS:
        return await event.answer(_text("no_expire"), alert=True)

    status = None
    temp = None
    try:
        async with client.bot.conversation(event.chat_id, timeout=240, exclusive=True) as conv:
            # Conversation must send each prompt itself so get_response() can track it.
            status = await conv.send_message(_text("phone"), buttons=[
                [Button.request_phone("Share Phone Number", resize=True, single_use=True)],
            ])
            contact_msg = await conv.get_response()
            if (contact_msg.raw_text or "").strip().lower() == "/cancel":
                return await status.edit(_text("cancel"), buttons=None)
            media = getattr(contact_msg, "media", None)
            if isinstance(media, types.MessageMediaContact):
                contact = media
                if contact.user_id != user_id or contact_msg.sender_id != user_id:
                    return await status.edit(_text("contact"), buttons=None)
                phone = str(contact.phone_number or "").strip()
            else:
                phone = (contact_msg.raw_text or "").strip()
                phone = phone.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
                phone = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
            if phone and not phone.startswith("+"):
                phone = "+" + phone
            digits = phone[1:] if phone.startswith("+") else ""
            if not digits.isdecimal() or not 7 <= len(digits) <= 15:
                return await status.edit(_text("contact"), buttons=None)
            try:
                await contact_msg.delete()
            except Exception:
                pass

            await status.edit(_text("wait"), buttons=None)
            temp = TelegramClient(StringSession(), config.APIID, config.APIHASH, loop=client.LOOP)
            await temp.connect()
            sent_code = await temp.send_code_request(phone)

            code_prompt = await conv.send_message(_text("code"))
            code_msg = await conv.get_response()
            code = (code_msg.raw_text or "").replace(" ", "").strip()
            if code.lower() == "/cancel":
                await code_prompt.delete()
                return await status.edit(_text("cancel"))
            await code_msg.delete()
            await code_prompt.delete()
            try:
                await temp.sign_in(phone=phone, code=code, phone_code_hash=sent_code.phone_code_hash)
            except SessionPasswordNeededError:
                password_prompt = await conv.send_message(_text("password"))
                password_msg = await conv.get_response()
                password = (password_msg.raw_text or "").strip()
                if password.lower() == "/cancel":
                    await password_prompt.delete()
                    return await status.edit(_text("cancel"))
                await password_msg.delete()
                await password_prompt.delete()
                await temp.sign_in(password=password)

            if not await temp.is_user_authorized():
                raise RuntimeError("Telegram did not authorize this session.")
            data["Phone"] = phone
            client.DB.set_key(user_id, data)
            session_string = temp.session.save()
            sessions = client.DB.get_key("SESSIONS") or dict(config.SESSIONS)
            sessions[f"User-{user_id}"] = session_string
            save_sessions(sessions)

        # The temporary login client is no longer needed; the saved StringSession is used below.
        await temp.disconnect()
        temp = None
        new_client = await client.create_client(f"User-{user_id}", session_string)
        if new_client is None:
            raise RuntimeError("Session saved, but the account could not be initialized. Retry after checking server logs.")

        from .Reload import reload_plugins
        await reload_plugins()
        data = user_data(user_id)
        data["Phone"] = phone
        data["Runned"] = True
        data["ExTime"] = time.time()
        client.DB.set_key(user_id, data)
        await status.edit(_text("success"), buttons=main_menu(user_id))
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
        client.LOGS.error("Self installation failed for %s:\n%s", user_id, format_exc())
        try:
            await client.bot.send_message(
                config.LOG_GROUP_ID or config.REALM,
                f"Self installation failed | user={user_id}\n{format_exc()[-3000:]}",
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
