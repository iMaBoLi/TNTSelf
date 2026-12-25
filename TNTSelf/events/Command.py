import re
import time
from collections import OrderedDict
from traceback import format_exc

from pyrogram import enums, filters
from pyrogram.handlers import EditedMessageHandler, MessageHandler

from TNTSelf.guard import guarded
from TNTSelf import client
from TNTSelf.functions.registry import REGISTRY

MCIDS = OrderedDict()
# (compiled pattern, handler) of every command, so .Do can run one on request.
HANDLERS = []

# Plugins whose commands show the "Please Wait" message before they start working.
WAIT_FIRST = set("""
AiHub Cloudflare CloudflareImage Cohere Dream Gemini Groq GroqSpeech Horde HordeImage Kilo
Mistral Mlvoca Nvidia OVH OVHImage OVHSpeech OVHVision OpenRouter Pollinations PollinationsImage
SambaNova ZAI
Battleship Blackjack BombPass DiceDuel DotsBoxes EsmFamil Hangman HigherOrLower Hokm Mafia
MathRace Memory Mines Nim Pig RPS Reaction Trivia TugWar WordGuess
Archive Birthdays CarPrice Collage CommonChats Define DoAssistant DotPhoto Dub Encode FakeData
FakeLocation GifText Guard Ledger MarketPrices Mobile Music NetTools Notes Ocr PcBuilder PhotoLab
PrayerTimes QuoteSticker RandomProfile Remind Speech Subtitle Summary TikTok Title ToText Todo
TranslateVoice Unit UnixTime UrlTools UserMsgs UserStatus VoiceChat WalletCheck Wallpaper WebShot
XPost Coins Wrapped Watch Suggest Capsule Secretary AntiDelete AutoVoice Mirror PriceAlert
TagAll CleanDeleted Feed Poll LoginAlert PostQueue ExportChat
AiSkills Claude DeepSeek GeminiPro Gpt Grok Perplexity TNTTv
""".split())


def Command(
    command=None,
    custom=False,
    onlysudo=True,
    onlyadmins=False,
    allowedits=True,
    active=True,
    userid=False,
    chatid=False,
    checkCmd=False,
    limitCmd=0,
    **kwargs,
):
    """Register a userbot command on every running self (Kurigram handlers)."""
    pattern = None
    if command:
        if not custom:
            CMD = client.CMD
            # Commands taking a user/chat may have arguments, but the name must end there
            # (otherwise .Mute also fires on .MutePv and .Spector on .SpectorList).
            end = r"(?=\s|$)" if (userid or chatid) else "$"
            pattern = f"(?i)^\\{CMD}{command}{end}"
        else:
            pattern = command
    if pattern and pattern not in client.COMMANDS:
        client.COMMANDS.update({pattern: {"command": command, "count": 0, "last": 0}})

    def decorator(func):
        plugin_name = func.__module__.rsplit(".", 1)[-1]
        REGISTRY.register_command(plugin_name, pattern)

        async def wrapper(app, event):
            try:
                sender_id = event.sender_id
                if onlyadmins and sender_id not in client.ADMINS:
                    return
                if active:
                    selfall = app.DB.get_key("SELFALL") or "ON"
                    selfchats = app.DB.get_key("SELFCHATS") or []
                    if selfall == "OFF" or event.chat_id in selfchats:
                        return
                event.user = app
                event.is_sudo = sender_id == app.me.id
                event.is_ch = event.is_channel
                if onlysudo and not (event.is_sudo or event.out):
                    return
                event.pattern_match = event.matches[0] if getattr(event, "matches", None) else None
                if event.via_bot:
                    return
                event.is_bot = bool(event.from_user and event.from_user.is_bot)
                event.userid = await client.functions.getuserid(event) if userid else 0
                event.chatid = await client.functions.getchatid(event) if chatid else 0
                text = event.text or event.caption or ""
                getCmd = client.functions.checkCmd(text)
                if getCmd:
                    mcid = f"{event.chat_id}|{event.id}{getCmd}"
                    if mcid not in MCIDS:
                        client.COMMANDS[getCmd]["count"] += 1
                        MCIDS[mcid] = None
                        if len(MCIDS) > 10000:
                            MCIDS.popitem(last=False)
                if getCmd and limitCmd and sender_id not in client.ADMINS:
                    last = client.COMMANDS[getCmd]["last"]
                    now = time.time()
                    if last and last + limitCmd >= now:
                        return await event.edit(client.STRINGS["limitcommand"].format(round(last + limitCmd - now)))
                    client.COMMANDS[getCmd]["last"] = now
                if checkCmd and text and getCmd:
                    return
                event.is_black = sender_id in (app.DB.get_key("BLACK_LIST") or [])
                event.is_white = sender_id in (app.DB.get_key("WHITE_LIST") or [])
                if not event.is_sudo and event.is_black:
                    return
                # Only the owner's own message can be edited, members get a reply.
                if command and not custom and plugin_name in WAIT_FIRST and (event.is_sudo or event.out):
                    try:
                        await event.edit(client.STRINGS["wait"])
                    except Exception as exc:
                        client.LOGS.debug("Could not show the wait message: %s", exc)
                await guarded(func(event))
            except Exception:
                error = str(format_exc())
                client.LOGS.error(error)
                REGISTRY.record_runtime_error(plugin_name, error)
                try:
                    await client.bot.send_message(
                        client.REALM,
                        f"**֍ Error In Commands!**\n\n**֍ UserID:** ( `{getattr(event, 'sender_id', '?')}` )\n\n`{error[-3500:]}`",
                    )
                except Exception:
                    client.LOGS.exception("Could not forward command error")

        flt = filters.regex(pattern) if pattern else filters.all
        if pattern:
            HANDLERS.append((re.compile(pattern), wrapper))
        client.add_user_handler(MessageHandler(wrapper, flt))
        if allowedits:
            client.add_user_handler(EditedMessageHandler(wrapper, flt))
        return wrapper
    return decorator
