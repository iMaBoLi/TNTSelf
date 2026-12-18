import asyncio
import glob
import secrets
import shutil

import aiohttp

from TNTSelf import client
from TNTSelf.plugins import Speech

__NAME__ = "Translate Voice"
__INFO__ = {
    "Help": "Convert a voice / audio / video message to text and translate it in one step (free, no API key). Builds on the Speech plugin.",
    "Commands": {
        "{CMD}TVoice [Target] [Source] [Options]": {
            "Help": "Transcribe the replied voice and translate the text. Target is the language to translate into, Source is the spoken language.",
            "Input": {
                "[Target]": "Translate into: fa en ar tr ru de fr es ... or a language name (default: TVoiceLang)",
                "[Source]": "Spoken language as `src>` or `from=xx`, e.g. `TVoice fa en>` or `TVoice from=en` (default: the STTLang setting)",
                "[Options]": "file (send the result as a .txt file)  orig (show only the translation)",
            },
            "Reply": ["Music", "Voice", "Video"],
        },
        "{CMD}TVoiceLang <Lang>": {"Help": "Set the default language the voice is translated into."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tv_converting": "**{STR} Converting speech to text** ( `{}` ) **...** `{}/{}`",
    "tv_translating": "**{STR} Translating to** ( `{}` ) **...**",
    "tv_done": "**{STR} Voice translated!**\n\n**{STR} From:** ( `{}` )  **To:** ( `{}` )\n\n**{STR} Text:**\n{}\n\n**{STR} Translation:**\n{}",
    "tv_done_short": "**{STR} Voice translated!**\n\n**{STR} From:** ( `{}` )  **To:** ( `{}` )\n\n{}",
    "tv_none": "**{STR} No speech was recognized.** Set the spoken language, e.g. `TVoice fa en>`.",
    "tv_error": "**{STR} The voice could not be translated:**\n\n`{}`",
    "tv_bad": "**{STR} Unknown language** ( `{}` ). Send `TRLangs` to see the list.",
    "tv_set": "**{STR} Voice translation target:** ( `{}` )",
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
            code = Speech._lang_code(low.split("=", 1)[1] if "=" in low else low[:-1])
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
    if (event.reply_message.file.size or 0) > Speech.MAX_STT_MB * 1024 * 1024:
        return await event.edit(client.getstrings(Speech.STRINGS)["stt_toolarge"].format(Speech.MAX_STT_MB))
    if not shutil.which("ffmpeg"):
        return await event.edit(client.getstrings(Speech.STRINGS)["stt_noffmpeg"])
    db = event.client.DB
    default_source = db.get_key("STT_LANG") or "fa-IR"
    default_target = db.get_key("TVOICE_TARGET") or ("en" if default_source.startswith("fa") else "fa")
    langs, bad, opts = _parse(raw, default_source, default_target)
    if langs is None:
        return await event.edit(S["tv_bad"].format(bad))
    source, target = langs
    folder = Speech._folder(event)
    token = secrets.token_hex(5)
    source_file, chunks = None, []
    try:
        callback = event.progress(download=True)
        source_file = await event.reply_message.download_media(folder + f"TV-{token}", progress_callback=callback)
        await Speech._ffmpeg("-i", source_file, "-vn", "-t", str(Speech.MAX_STT_SECONDS), "-ac", "1", "-ar", "16000",
                             "-c:a", "flac", "-f", "segment", "-segment_time", str(Speech.CHUNK_SECONDS),
                             "-reset_timestamps", "1", folder + f"TV-{token}-%03d.flac")
        chunks = sorted(glob.glob(folder + f"TV-{token}-*.flac"))
        if not chunks:
            raise RuntimeError("The media has no audio track.")
        parts = []
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
            for index, chunk in enumerate(chunks, 1):
                if index == 1 or index % 3 == 0:
                    try:
                        await event.edit(S["tv_converting"].format(source, index, len(chunks)))
                    except Exception:
                        pass
                data = await asyncio.to_thread(lambda p=chunk: open(p, "rb").read())
                text = await Speech._recognize(session, data, source)
                if text:
                    parts.append(text.strip())
        original = " ".join(parts).strip()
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
                await event.client.send_file(event.chat_id, path, caption=f"**Voice translation** ( `{source}` > `{target}` )",
                                             reply_to=event.reply_message.id, force_document=True)
            finally:
                Speech._rm(path)
            await event.delete()
        elif only_translation:
            await event.edit(S["tv_done_short"].format(source, target, translated))
        else:
            await event.edit(S["tv_done"].format(source, target, original, translated))
    finally:
        Speech._rm(source_file, *chunks)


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
