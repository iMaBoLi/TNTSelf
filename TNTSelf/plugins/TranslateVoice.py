import asyncio
import secrets
import shutil


from TNTSelf import client
from TNTSelf.functions import speechtools as st
from TNTSelf.plugins import Speech

__NAME__ = "Translate Voice"
__INFO__ = {
    "Help": "Convert A Voice / Audio / Video Message To Text And Translate It In One Step (Free, No API Key). Builds On The Speech Plugin.",
    "Commands": {
        "{CMD}TVoice [Target] [Source] [Options]": {
            "Help": "Transcribe The Replied Voice And Translate The Text. Target Is The Language To Translate Into, Source Is The Spoken Language.",
            "Input": {
                "[Target]": "Translate Into: Fa En Ar Tr Ru De Fr Es ... Or A Language Name (Default: TVoiceLang)",
                "[Source]": "Spoken Language As `src>` Or `from=xx`, e.g. `TVoice fa en>` Or `TVoice from=en` (Default: The ToTextLang Setting)",
                "[Options]": "File (Send The Result As A .txt File)  Orig (Show Only The Translation)",
            },
            "Reply": ["Music", "Voice", "Video"],
        },
        "{CMD}TVoiceLang <Lang>": {"Help": "Set The Default Language The Voice Is Translated Into."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tv_converting": "**{STR} Converting Speech To Text** ( `{}` ) **...** `{}/{}`",
    "tv_translating": "**{STR} Translating To** ( `{}` ) **...**",
    "tv_done": "**{STR} Voice Translated!**\n\n**{STR} From:** ( `{}` )  **To:** ( `{}` )\n\n**{STR} Text:**\n{}\n\n**{STR} Translation:**\n{}",
    "tv_done_short": "**{STR} Voice Translated!**\n\n**{STR} From:** ( `{}` )  **To:** ( `{}` )\n\n{}",
    "tv_none": "**{STR} No Speech Was Recognized.** Set The Spoken Language, e.g. `TVoice fa en>`.",
    "tv_error": "**{STR} The Voice Could Not Be Translated:**\n\n`{}`",
    "tv_bad": "**{STR} Unknown Language** ( `{}` ). Send `TRLangs` To See The List.",
    "tv_set": "**{STR} Voice Translation Target:** ( `{}` )",
}
MAX_INLINE = 3000


def _resolve(value):
    """Language word -> Google translate code, or None."""
    langs = getattr(client.functions, "TRLANGS", None) or {}
    return client.functions.tr_resolve_lang(value, langs)


def _parse(raw, default_source, default_target):
    """Pull the spoken language, target language and options out of the argument text."""
    source, target, opts = default_source, default_target, set()
    for word in raw.split():
        low = word.lower()
        if low in ("file", "orig"):
            opts.add(low)
        elif low.startswith("from=") or low.endswith(">"):
            code = st.lang_code(low.split("=", 1)[1] if "=" in low else low[:-1])
            if not code:
                return None, word, None
            source = code
        else:
            code = _resolve(word)
            if not code:
                return None, word, None
            target = code
    return (source, target), None, opts


async def _run(event, raw):
    S = client.getstrings(STRINGS)
    if reply := event.checkReply(["Music", "Voice", "Video"]):
        return await event.edit(reply)
    if (event.reply_message.file.size or 0) > st.MAX_MEDIA_MB * 1024 * 1024:
        return await event.edit("**{STR} The File Is Too Large (Max {}MB).**".replace("{STR}", client.STR).format(st.MAX_MEDIA_MB))
    if not shutil.which("ffmpeg"):
        return await event.edit("**" + client.STR + " ffmpeg Is Not Installed On This Server.**")
    db = event.client.DB
    default_source = db.get_key("STT_LANG") or "fa-IR"
    default_target = db.get_key("TVOICE_TARGET") or ("en" if default_source.startswith("fa") else "fa")
    langs, bad, opts = _parse(raw, default_source, default_target)
    if langs is None:
        return await event.edit(S["tv_bad"].format(bad))
    source, target = langs
    folder = Speech._folder(event)
    token = secrets.token_hex(5)
    source_file = None

    async def progress(done, total):
        await event.edit(S["tv_converting"].format(source, done, total))

    try:
        callback = event.progress(download=True)
        source_file = await event.reply_message.download_media(folder + f"TV-{token}", progress_callback=callback)
        segments, _ = await st.transcribe(source_file, source, folder, token, progress)
        original = st.plain_text(segments).strip()
        if not original:
            return await event.edit(S["tv_none"])
        try:
            await event.edit(S["tv_translating"].format(target))
        except Exception:
            pass
        translated, _ = await client.functions.tr_translate(original, target, source.split("-")[0])
        translated = (translated or "").strip() or original
        only_translation = "orig" in opts
        total = len(translated) + (0 if only_translation else len(original))
        if "file" in opts or total > MAX_INLINE:
            path = folder + f"TV-{token}.txt"
            body = translated if only_translation else f"[{source}]\n{original}\n\n[{target}]\n{translated}"
            await asyncio.to_thread(lambda: open(path, "w", encoding="utf-8").write(body))
            try:
                await event.client.send_file(event.chat_id, path, caption=f"**֍ Voice Translation** ( `{source}` > `{target}` )",
                                             reply_to=event.reply_message.id, force_document=True)
            finally:
                Speech._rm(path)
            await event.delete()
        elif only_translation:
            await event.edit(S["tv_done_short"].format(source, target, translated))
        else:
            await event.edit(S["tv_done"].format(source, target, original, translated))
    finally:
        Speech._rm(source_file)


@client.Command(command=r"TVoice(?:\s+(.*))?", limitCmd=60)
async def tvoice(event):
    await event.edit(client.STRINGS["wait"])
    raw = (event.pattern_match.group(1) or "").strip()

    async def task():
        try:
            await _run(event, raw)
        except Exception as exc:
            client.LOGS.warning("TVoice failed: %s", str(exc)[:500])
            await event.edit(client.getstrings(STRINGS)["tv_error"].format(Speech._clean_error(exc)))

    asyncio.create_task(task())


@client.Command(command=r"TVoiceLang (\S+)")
async def tvoicelang(event):
    code = _resolve(event.pattern_match.group(1))
    if not code:
        return await event.edit(client.getstrings(STRINGS)["tv_bad"].format(event.pattern_match.group(1)))
    event.client.DB.set_key("TVOICE_TARGET", code)
    await event.edit(client.getstrings(STRINGS)["tv_set"].format(code))
