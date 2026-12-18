import asyncio
import secrets

from TNTSelf import client
from TNTSelf.functions import speechtools as st

__NAME__ = "To Text"
__INFO__ = {
    "Help": "One command to extract the text of any video, music or voice message (free, no API key). Long media is split automatically.",
    "Commands": {
        "{CMD}ToText [Lang] [Options]": {
            "Help": "Convert the replied video / music / voice to text.",
            "Input": {
                "[Lang]": "Spoken language: fa en ar tr ru de fr es ... or a full code like en-GB (default: ToTextLang)",
                "[Options]": "time (timestamps)  file (send as .txt)  srt (also send a .srt subtitle file)",
            },
            "Reply": ["Music", "Voice", "Video"],
        },
        "{CMD}ToTextLang <Lang>": {"Help": "Set the default spoken language (default: fa)."},
        "{CMD}ToTextLangs": {"Help": "Show the supported language shortcuts."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "converting": "**{STR} Converting speech to text** ( `{}` ) **...** `{}/{}`",
    "done": "**{STR} Speech converted to text!**\n\n**{STR} Language:** ( `{}` )\n**{STR} Results:**\n\n{}",
    "none": "**{STR} No speech was recognized.** Try another language, e.g. `ToText en`.",
    "error": "**{STR} The convert is not completed:**\n\n`{}`",
    "toolarge": "**{STR} The file is too large (max {}MB).**",
    "lang": "**{STR} Spoken language:** ( `{}` )",
    "badlang": "**{STR} Invalid language code.** Send `ToTextLangs` to see the shortcuts.",
}
MAX_INLINE = 3300


def folder_of(event):
    import os
    base = getattr(event.client, "PATH", None) or "/tmp/"
    folder = os.path.join(base, "speech") + os.sep
    os.makedirs(folder, exist_ok=True)
    return folder


async def run_totext(event, raw):
    S = client.getstrings(STRINGS)
    if reply := event.checkReply(["Music", "Voice", "Video"]):
        return await event.edit(reply)
    if (event.reply_message.file.size or 0) > st.MAX_MEDIA_MB * 1024 * 1024:
        return await event.edit(S["toolarge"].format(st.MAX_MEDIA_MB))
    lang = event.client.DB.get_key("STT_LANG") or "fa-IR"
    with_time = as_file = want_srt = False
    for word in raw.split():
        low = word.lower()
        if low == "file":
            as_file = True
        elif low in ("time", "times", "timestamps"):
            with_time = True
        elif low == "srt":
            want_srt = True
        elif st.lang_code(word):
            lang = st.lang_code(word)
    folder, token = folder_of(event), secrets.token_hex(5)
    source = txt = srt = None

    async def progress(done, total):
        await event.edit(S["converting"].format(lang, done, total))

    try:
        callback = event.progress(download=True)
        source = await event.reply_message.download_media(folder + f"TT-{token}", progress_callback=callback)
        segments, _ = await st.transcribe(source, lang, folder, token, progress)
        if not segments:
            return await event.edit(S["none"])
        result = st.plain_text(segments, with_time)
        if as_file or want_srt or len(result) > MAX_INLINE:
            txt = folder + f"TT-{token}.txt"
            await asyncio.to_thread(lambda: open(txt, "w", encoding="utf-8").write(result))
            await event.client.send_file(event.chat_id, txt, caption=f"**Speech to text** ( `{lang}` )",
                                         reply_to=event.reply_message.id, force_document=True)
            if want_srt:
                srt = folder + f"TT-{token}.srt"
                await asyncio.to_thread(lambda: open(srt, "w", encoding="utf-8").write(st.to_srt(segments)))
                await event.client.send_file(event.chat_id, srt, caption="**Subtitle** ( `.srt` )",
                                             reply_to=event.reply_message.id, force_document=True)
            await event.delete()
        else:
            await event.edit(S["done"].format(lang, f"`{result}`"))
    finally:
        st.rm(source, txt, srt)


@client.Command(command=r"ToText(?:\s+(.*))?", limitCmd=30)
async def totext(event):
    await event.edit(client.STRINGS["wait"])
    raw = (event.pattern_match.group(1) or "").strip()

    async def task():
        try:
            await run_totext(event, raw)
        except Exception as exc:
            client.LOGS.warning("ToText failed: %s", str(exc)[:500])
            await event.edit(client.getstrings(STRINGS)["error"].format((str(exc) or type(exc).__name__)[-400:].replace("`", "'")))

    asyncio.create_task(task())


@client.Command(command=r"ToTextLang (\S+)")
async def totextlang(event):
    code = st.lang_code(event.pattern_match.group(1))
    if not code:
        return await event.edit(client.getstrings(STRINGS)["badlang"])
    event.client.DB.set_key("STT_LANG", code)
    await event.edit(client.getstrings(STRINGS)["lang"].format(code))


@client.Command(command="ToTextLangs")
async def totextlangs(event):
    lines = "  ".join(f"`{k}` {v}" for k, v in st.LANGS.items())
    await event.edit(f"**Speech to text languages:**\n\n{lines}\n\nAny code like `en-GB` also works.\n**Example:** `ToText en` or `ToTextLang fa`")
