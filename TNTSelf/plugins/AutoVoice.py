"""Turn incoming private voice and video messages into text without a command."""
import asyncio
import os
import secrets

from pyrogram import enums

from TNTSelf import client
from TNTSelf.functions import realm
from TNTSelf.functions import speechtools as st
from TNTSelf.theme import untouched

__NAME__ = "Auto Voice"
__INFO__ = {
    "Help": "To Setting Auto Voice And Video Message To Text For Private Chats!",
    "Commands": {
        "{CMD}AutoVoice <On-Off>": {"Help": "To Turn On-Off Auto Voice", "Note": "The Language Is The One Set With ToTextLang (Default: Fa)"},
        "{CMD}AutoVoiceReply <On-Off>": {"Help": "To Turn On-Off Reply Voice Text In The Chat (Off: Send To Realm Chat)"},
        "{CMD}AutoVoiceIgnore": {"Help": "To Add Or Delete This Private Chat On Ignore List"},
        "{CMD}AutoVoiceStatus": {"Help": "To Getting Auto Voice Settings"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Auto Voice Has Been {}!**",
    "reply": "**{STR} The Auto Voice Reply Has Been {}!**",
    "ignore": "**{STR} This Chat Is Added To Auto Voice Ignore List!**",
    "unignore": "**{STR} This Chat Is Deleted From Auto Voice Ignore List!**",
    "status": "**{STR} The Auto Voice Settings:**\n\n**{STR} Mode:** ( `{}` )\n**{STR} Reply:** ( `{}` )\n**{STR} Ignored Chats:** ( `{}` )",
    "text": "{STR} Voice Text:\n\n{}",
    "saved": "{STR} Voice From {} ( {} ):\n\n{}",
}

KEY = "AUTOVOICE"
DEFAULTS = {"on": False, "reply": False, "ignored": []}
LIMIT = asyncio.Semaphore(2)  # voices converted at the same time
TASKS = set()  # keeps the background tasks alive until they finish


def load(app):
    return {**DEFAULTS, **(app.DB.get_key(KEY) or {})}


def put(app, key, value):
    app.DB.set_key(KEY, {**load(app), key: value})


async def convert(app, event, reply):
    folder = os.path.join(app.PATH, "speech", "")
    os.makedirs(folder, exist_ok=True)
    token = secrets.token_hex(5)
    source = None
    try:
        async with LIMIT:
            media, ext = (event.voice, "ogg") if event.voice else (event.video_note, "mp4")
            source = await app.download_media(media.file_id, file_name=folder + f"AV-{token}.{ext}")
            lang = app.DB.get_key("STT_LANG") or "fa-IR"
            segments, _ = await st.transcribe(source, lang, folder, token)
        if not segments:
            return
        text = st.plain_text(segments)
        with untouched():
            if reply:
                await app.send_message(event.chat_id, client.getstrings(STRINGS)["text"].format(text)[:4096],
                                       reply_to_message_id=event.id, parse_mode=enums.ParseMode.DISABLED)
            else:
                name = event.from_user.first_name or str(event.from_user.id)
                await realm.send(app, "voice", "send_message", client.getstrings(STRINGS)["saved"].format(name, event.chat_id, text)[:4096],
                                       parse_mode=enums.ParseMode.DISABLED)
    except Exception as exc:
        client.LOGS.warning("Auto voice failed: %s", str(exc)[:500])
    finally:
        st.rm(source)


@client.Command(onlysudo=False, allowedits=False)
async def autovoice_watch(event):
    user = event.from_user
    media = event.voice or event.video_note
    if event.out or not media or not event.is_private or not user or user.is_bot or user.is_self:
        return
    settings = load(event.client)
    if not settings["on"] or event.chat_id in settings["ignored"]:
        return
    if (media.file_size or 0) > st.MAX_MEDIA_MB * 1024 * 1024:
        return
    task = asyncio.create_task(convert(event.client, event, settings["reply"]))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)


@client.Command(command=r"AutoVoice(Reply)?\s+(On|Off)")
async def autovoice_power(event):
    field = "reply" if event.pattern_match.group(1) else "on"
    value = event.pattern_match.group(2).lower() == "on"
    put(event.client, field, value)
    showchange = client.STRINGS["On"] if value else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["reply" if field == "reply" else "change"].format(showchange))


@client.Command(command="AutoVoiceIgnore")
async def autovoice_ignore(event):
    ignored = load(event.client)["ignored"]
    added = event.chat_id not in ignored
    ignored = ignored + [event.chat_id] if added else [c for c in ignored if c != event.chat_id]
    put(event.client, "ignored", ignored)
    await event.edit(client.getstrings(STRINGS)["ignore" if added else "unignore"])


@client.Command(command="AutoVoiceStatus")
async def autovoice_status(event):
    settings = load(event.client)
    await event.edit(client.getstrings(STRINGS)["status"].format(
        client.STRINGS["On"] if settings["on"] else client.STRINGS["Off"],
        "The Chat" if settings["reply"] else "Realm Chat", len(settings["ignored"])))
