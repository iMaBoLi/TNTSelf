import asyncio
import time
from traceback import format_exc

from pyrogram import enums, errors, filters
from pyrogram.handlers import MessageHandler

from TNTSelf.guard import guarded
from TNTSelf import client, conversation
from TNTSelf.config import CHANNELS

_SUBSCRIPTION_CACHE = {}
_SUBSCRIPTION_CACHE_TTL = 60


async def checksub(event):
    """True when the sender joined every required channel (CHANNELS is edited live by admins)."""
    from TNTSelf.compat import Button, markup

    user_id = int(event.sender_id or 0)
    if not CHANNELS:
        return True
    now = time.monotonic()
    cached = _SUBSCRIPTION_CACHE.get(user_id)
    if cached and cached[0] > now:
        return True

    async def is_member(channel):
        try:
            member = await client.bot.get_chat_member(channel, user_id)
            return member.status not in (enums.ChatMemberStatus.LEFT, enums.ChatMemberStatus.BANNED)
        except Exception:
            return False

    results = await asyncio.gather(*(is_member(channel) for channel in CHANNELS))
    notsubs = [channel for channel, member in zip(CHANNELS, results) if not member]
    if not notsubs:
        _SUBSCRIPTION_CACHE[user_id] = (now + _SUBSCRIPTION_CACHE_TTL, True)
        return True

    _SUBSCRIPTION_CACHE.pop(user_id, None)
    buttons = [[Button.url("@" + channel, f"https://t.me/{channel}")] for channel in notsubs]
    channel_list = "".join(f"**• @{channel}**\n" for channel in notsubs).rstrip()
    await client.bot.send_message(
        user_id, client.STRINGS["subscribe"].format(channel_list), reply_markup=markup(buttons)
    )
    return False


def BotCommand(pattern=None, onlyadmins=False, onlysubs=False, **kwargs):
    """Register a private-chat command on the manager bot."""
    if pattern:
        pattern = f"(?i)^{pattern}$"

    def decorator(func):
        async def wrapper(app, event):
            try:
                # Replies to a pending prompt (contacts, login codes, admin input)
                # belong to their flow; the collector already stops propagation,
                # this is a second safety net.
                if conversation.waiting(event.chat_id, event.sender_id):
                    return
                if not event.is_private or event.out:
                    return

                raw_command = (event.text or "").strip().split(maxsplit=1)
                is_start = bool(raw_command) and raw_command[0].split("@", 1)[0].lower() == "/start"

                from TNTSelf.bot.common import access_block_reason
                blocked = access_block_reason(event.sender_id)
                if blocked:
                    await event.reply(blocked)
                    return

                info = client.DB.get_key(event.sender_id)
                if not isinstance(info, dict):
                    info = {"Expires": 0, "Runned": False, "Phone": "", "PhoneVerified": False,
                            "PhoneVerifiedAt": 0, "ExTime": time.time()}
                    client.DB.set_key(event.sender_id, info)

                # /start is the only entry point before contact verification.
                if not is_start and not (info.get("PhoneVerified") and info.get("Phone")):
                    await event.reply(
                        "🔐 **Access is locked.**\n\nSend /start and share your phone number with Telegram's contact button to unlock the bot."
                    )
                    return

                if onlysubs and event.sender_id not in client.clients:
                    return
                if onlyadmins and event.sender_id not in client.ADMINS:
                    return
                if not is_start and not await checksub(event):
                    return
                event.pattern_match = event.matches[0] if getattr(event, "matches", None) else None
                await guarded(func(event))
            except asyncio.TimeoutError:
                await event.reply("**❌ Your Last Request Has Been Canceled, Try Again!**")
            except conversation.AlreadyWaiting:
                return
            except Exception:
                error = str(format_exc())
                client.LOGS.error(error)
                try:
                    await client.bot.send_message(
                        client.REALM,
                        f"**• Error In Bot Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{error[-3500:]}`",
                    )
                except Exception:
                    client.LOGS.exception("Could not forward bot command error")

        flt = filters.private & filters.incoming
        if pattern:
            flt = flt & filters.regex(pattern)
        client.add_bot_handler(MessageHandler(wrapper, flt))
        return wrapper
    return decorator
