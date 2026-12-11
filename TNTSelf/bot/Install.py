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
    "phone": "📱 **برای نصب سلف، شماره تلفن خود را با دکمهٔ زیر ارسال کنید.**\n\nشماره فقط برای ورود به تلگرام استفاده می‌شود.",
    "contact": "❌ لطفاً شمارهٔ خودتان را با دکمهٔ اشتراک‌گذاری مخاطب ارسال کنید.",
    "code": "🔐 **کد ورود تلگرام ارسال شد.**\n\nکد را با فاصله یا بدون فاصله بفرستید. برای لغو /cancel را ارسال کنید.",
    "password": "🔒 **تأیید دومرحله‌ای فعال است.**\nرمز عبور 2FA را ارسال کنید. برای لغو /cancel را بفرستید.",
    "cancel": "عملیات نصب لغو شد.",
    "expired": "زمان انتظار تمام شد؛ دوباره از منوی نصب تلاش کنید.",
    "already": "این حساب از قبل روی سرور فعال است.",
    "no_expire": "برای نصب سلف ابتدا باید اعتبار حساب تهیه شود.",
    "success": "✅ **نصب سلف با موفقیت انجام شد.**\n\nاکنون می‌توانید از حساب خود استفاده کنید.",
    "failed": "❌ **نصب انجام نشد.**\n\n{reason}",
    "wait": "⏳ در حال انجام عملیات؛ لطفاً کمی صبر کنید...",
}


def _text(key, **values):
    return STRINGS[key].format(**values)


@client.Callback(data="InstallSelf", onlysubs=False)
async def installself(event):
    user_id = int(event.sender_id)
    data = user_data(user_id)
    if user_id in client.clients and client.clients[user_id].is_connected():
        return await event.answer(_text("already"), alert=True)
    if int(data.get("Expires", 0)) <= 0:
        return await event.answer(_text("no_expire"), alert=True)

    status = await event.respond(_text("phone"), buttons=[
        [Button.request_phone("اشتراک‌گذاری شماره تلفن", resize=True, single_use=True)],
        [Button.inline("لغو", data="CancelInstall")],
    ])
    temp = None
    try:
        async with client.bot.conversation(event.chat_id, timeout=240, exclusive=True) as conv:
            contact_msg = await conv.get_response(status)
            if (contact_msg.raw_text or "").strip().lower() == "/cancel":
                return await status.edit(_text("cancel"), buttons=None)
            media = getattr(contact_msg, "media", None)
            if not isinstance(media, types.MessageMediaContact):
                return await status.edit(_text("contact"), buttons=None)
            contact = media
            if contact.user_id not in (None, 0, user_id):
                return await status.edit(_text("contact"), buttons=None)
            phone = str(contact.phone_number or "").strip()
            if not phone:
                return await status.edit(_text("contact"), buttons=None)
            if not phone.startswith("+"):
                phone = "+" + phone
            data["Phone"] = phone
            client.DB.set_key(user_id, data)
            await contact_msg.delete()

            await status.edit(_text("wait"), buttons=None)
            temp = TelegramClient(StringSession(), config.APIID, config.APIHASH, loop=client.LOOP)
            await temp.connect()
            sent_code = await temp.send_code_request(phone)

            await status.edit(_text("code"))
            code_msg = await conv.get_response(status)
            code = (code_msg.raw_text or "").replace(" ", "").strip()
            if code.lower() == "/cancel":
                return await status.edit(_text("cancel"))
            await code_msg.delete()
            try:
                await temp.sign_in(phone=phone, code=code, phone_code_hash=sent_code.phone_code_hash)
            except SessionPasswordNeededError:
                await status.edit(_text("password"))
                password_msg = await conv.get_response(status)
                password = (password_msg.raw_text or "").strip()
                if password.lower() == "/cancel":
                    return await status.edit(_text("cancel"))
                await password_msg.delete()
                await temp.sign_in(password=password)

            if not await temp.is_user_authorized():
                raise RuntimeError("Telegram did not authorize this session.")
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
        await status.edit(_text("expired"), buttons=main_menu(user_id))
    except (PhoneNumberInvalidError, PhoneNumberBannedError, PhoneCodeInvalidError,
            PhoneCodeEmptyError, PhoneCodeExpiredError, PasswordHashInvalidError) as exc:
        client.LOGS.warning("Telegram login rejected for %s: %s", user_id, type(exc).__name__)
        await status.edit(_text("failed", reason="شماره، کد یا رمز واردشده معتبر نیست."), buttons=main_menu(user_id))
    except (PhoneNumberFloodError, FloodWaitError) as exc:
        wait = getattr(exc, "seconds", 0)
        await status.edit(_text("failed", reason=f"تلگرام محدودیت موقت اعمال کرده است. {wait} ثانیه بعد دوباره تلاش کنید."), buttons=main_menu(user_id))
    except Exception as exc:
        client.LOGS.error("Self installation failed for %s:\n%s", user_id, format_exc())
        try:
            await client.bot.send_message(
                config.LOG_GROUP_ID or config.REALM,
                f"Self installation failed | user={user_id}\n{format_exc()[-3000:]}",
                parse_mode=None,
            )
        except Exception:
            client.LOGS.exception("Could not forward install error")
        await status.edit(_text("failed", reason="خطای داخلی رخ داد؛ گزارش خطا برای مدیر ثبت شد."), buttons=main_menu(user_id))
    finally:
        if temp is not None:
            await temp.disconnect()


@client.Callback(data="CancelInstall", onlysubs=False)
async def cancel_install(event):
    await event.answer("برای لغو، پیام /cancel را در گفت‌وگو ارسال کنید.", alert=True)
