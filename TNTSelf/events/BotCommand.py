from TNTSelf import client
from TNTSelf.config import CHANNELS
from telethon import events, Button, errors
from traceback import format_exc
from TNTSelf.functions.i18n import set_current_bot_user, reset_current_bot_user, localize_bot_text, localize_event
import asyncio
import time

_SUBSCRIPTION_CACHE = {}
_SUBSCRIPTION_CACHE_TTL = 60


async def checksub(event):
    user_id = int(event.sender_id or 0)
    if not CHANNELS:
        return True

    now = time.monotonic()
    cached = _SUBSCRIPTION_CACHE.get(user_id)
    if cached and cached[0] > now:
        return True

    async def is_member(channel):
        try:
            await client.bot.get_permissions(channel, user_id)
            return True
        except Exception:
            return False

    # Check channels concurrently instead of waiting for each Telegram request in turn.
    results = await asyncio.gather(*(is_member(channel) for channel in CHANNELS))
    notsubs = [channel for channel, member in zip(CHANNELS, results) if not member]
    if not notsubs:
        _SUBSCRIPTION_CACHE[user_id] = (now + _SUBSCRIPTION_CACHE_TTL, True)
        return True

    _SUBSCRIPTION_CACHE.pop(user_id, None)
    buttons = [
        [Button.url("@" + channel, f"https://t.me/{channel}")]
        for channel in notsubs
    ]
    channel_list = "".join(f"**• @{channel}**\n" for channel in notsubs).rstrip()
    message = localize_bot_text(client.STRINGS["subscribe"]).format(channel_list)
    await client.bot.send_message(user_id, message, buttons=buttons)
    return False

def BotCommand(
    pattern=None,
    onlyadmins=False,
    onlysubs=False,
    **kwargs,
):
    if pattern:
        pattern = f"(?i)^{pattern}$"
    def decorator(func):
        async def wrapper(event):
            token = set_current_bot_user(event.sender_id)
            localize_event(event, event.sender_id)
            try:
                # Conversation replies (phone contacts, login codes, 2FA passwords,
                # and admin prompts) belong exclusively to their active flow.
                # Do not let generic command handlers consume them.
                active_conversations = getattr(client.bot, "_conversations", {})
                if event.chat_id in active_conversations and active_conversations[event.chat_id]:
                    return
                if not event.is_private or event.out:
                    return

                raw_command = (event.raw_text or "").strip().split(maxsplit=1)
                is_start = bool(raw_command) and raw_command[0].split("@", 1)[0].lower() == "/start"

                SELFINFO = client.DB.get_key(event.sender_id)
                if not isinstance(SELFINFO, dict):
                    SELFINFO = {
                        "Expires": 0,
                        "Runned": False,
                        "Phone": "",
                        "PhoneVerified": False,
                        "PhoneVerifiedAt": 0,
                        "ExTime": time.time(),
                    }
                    client.DB.set_key(event.sender_id, SELFINFO)

                # The start command is the only entry point before contact verification.
                if not is_start and not (
                    SELFINFO.get("PhoneVerified") and SELFINFO.get("Phone")
                ):
                    await event.reply(
                        localize_bot_text("🔐 **Access is locked.**\n\nSend /start and share your phone number with Telegram's contact button to unlock the bot.")
                    )
                    return

                if onlysubs and event.sender_id not in client.clients: return
                if onlyadmins and event.sender_id not in client.ADMINS: return
                if not is_start and not await checksub(event):
                    return
                event.reply_message = await event.get_reply_message()
                await func(event)
            except asyncio.exceptions.TimeoutError:
                await event.reply("**❌ Your Last Request Has Been Canceled, Try Again!**")
            except errors.AlreadyInConversationError:
                return
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Bot Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
            finally:
                reset_current_bot_user(token)
        client.bot.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
        return wrapper
    return decorator