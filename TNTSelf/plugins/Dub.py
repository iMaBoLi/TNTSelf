import asyncio
import os
import secrets

import edge_tts

from TNTSelf import client
from TNTSelf.functions import speechtools as st
from TNTSelf.plugins import Speech

__NAME__ = "Dub"
__INFO__ = {
    "Help": "Dub A Video, Music Or Voice Message Into Another Language For Free: Speech Is Recognised, Translated And Spoken Again With A Neural Voice, Matched To The Original Timing.",
    "Commands": {
        "{CMD}Dub <Lang> [Options]": {
            "Help": "Dub The Replied Video / Music / Voice Into The Target Language (En Fa Ar Tr Ru De Fr Es Ja Ko Zh ... Or A Language Name).",
            "Input": {
                "<Lang>": "Language To Dub Into",
                "[Options]": "From=Xx Or Xx> (Spoken Language, Default: ToTextLang)  Voice=Name  Male | Female  Mix (Keep The Original Sound Quietly)  File (Send As A Document)",
            },
            "Reply": ["Music", "Voice", "Video"],
        },
        "{CMD}DubLang <Lang>": {"Help": "Set The Default Language To Dub Into."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "recognizing": "**{STR} Dub 1/4: Recognizing Speech** ( `{}` ) **...** `{}/{}`",
    "translating": "**{STR} Dub 2/4: Translating To** ( `{}` ) **...**",
    "speaking": "**{STR} Dub 3/4: Speaking With** ( `{}` ) **...** `{}/{}`",
    "mixing": "**{STR} Dub 4/4: Mixing The New Voice ...**",
    "done": "**{STR} Dubbed Into** ( `{}` ) **With** ( `{}` )",
    "none": "**{STR} No Speech Was Recognized.** Set The Spoken Language, e.g. `Dub en from=fa`.",
    "novoice": "**{STR} No Voice Was Found For** ( `{}` ). Send `TTSVoices` To See The List.",
    "error": "**{STR} The Dubbing Is Not Completed:**\n\n`{}`",
    "bad": "**{STR} Unknown Language** ( `{}` ). Send `TRLangs` To See The List.",
    "usage": "**{STR} Send The Target Language,** e.g. `Dub en` **Or** `Dub fa from=en`.",
    "toolong": "**{STR} The Media Is Too Long For Dubbing (Max {} Minutes).**",
    "toomany": "**{STR} Too Many Speech Segments For One Dub (Max {}).** Use A Shorter Media.",
    "toolarge": "**{STR} The File Is Too Large (Max {}MB).**",
    "set": "**{STR} Default Dub Language:** ( `{}` )",
}
MAX_SECONDS = 900
MAX_SEGMENTS = 250
MAX_SPEEDUP = 1.6
SPEECH_GATE = asyncio.Semaphore(3)


def _resolve(value):
    langs = getattr(client.functions, "TRLANGS", None) or {}
    return client.functions.tr_resolve_lang(value, langs)


def parse(raw, default_source, default_target):
    """-> (opts, bad_word). opts: source, target, voice, gender, mix, file."""
    opts = {"source": default_source, "target": default_target, "voice": "auto", "gender": "female", "mix": False, "file": False,
            "has_target": False}
    for word in raw.split():
        low = word.lower()
        if low in ("male", "female"):
            opts["gender"] = low
        elif low == "mix":
            opts["mix"] = True
        elif low == "file":
            opts["file"] = True
        elif low.startswith("voice="):
            opts["voice"] = word.split("=", 1)[1] or "auto"
        elif low.startswith("from=") or low.endswith(">"):
            code = st.lang_code(low.split("=", 1)[1] if "=" in low else low[:-1])
            if not code:
                return None, word
            opts["source"] = code
        else:
            code = _resolve(word)
            if not code:
                return None, word
            opts["target"], opts["has_target"] = code, True
    return opts, None


async def _speak(text, voice, path):
    last = None
    for attempt in range(3):
        try:
            async with SPEECH_GATE:
                await asyncio.wait_for(edge_tts.Communicate(text, voice).save(path), 60)
            if os.path.exists(path) and os.path.getsize(path) > 200:
                return
            raise RuntimeError("The Voice Service Returned No Audio.")
        except Exception as exc:
            last = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Voice Generation Failed: {str(last)[:150]}")


def build_filter(items, mix):
    """items: [(start_seconds, speedup)] for inputs 1..N; input 0 is the original media (kept as a silent or quiet bed)."""
    parts = [f"[0:a]aresample=44100,volume={0.15 if mix else 0}[bg]"]
    labels = ["[bg]"]
    for index, (start, speed) in enumerate(items, 1):
        chain = ["aresample=44100", "aformat=channel_layouts=mono"]
        if speed > 1.03:
            chain.append(f"atempo={speed:.3f}")
        delay = max(0, int(round(start * 1000)))
        chain.append(f"adelay={delay}:all=1")
        parts.append(f"[{index}:a]{','.join(chain)}[s{index}]")
        labels.append(f"[s{index}]")
    parts.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0:dropout_transition=0,alimiter=limit=0.95[out]")
    return ";".join(parts)


def plan_speed(tts_seconds, slot):
    if slot <= 0 or tts_seconds <= slot:
        return 1.0
    return min(tts_seconds / slot, MAX_SPEEDUP)


async def run_dub(event, raw):
    S = client.getstrings(STRINGS)
    if reply := event.checkReply(["Music", "Voice", "Video"]):
        return await event.edit(reply)
    db = event.client.DB
    default_source = db.get_key("STT_LANG") or "fa-IR"
    default_target = db.get_key("DUB_TARGET") or ("en" if default_source.startswith("fa") else "fa")
    opts, bad = parse(raw, default_source, default_target)
    if opts is None:
        return await event.edit(S["bad"].format(bad))
    if not opts["has_target"] and not db.get_key("DUB_TARGET"):
        return await event.edit(S["usage"])
    if (event.reply_message.file.size or 0) > st.MAX_MEDIA_MB * 1024 * 1024:
        return await event.edit(S["toolarge"].format(st.MAX_MEDIA_MB))
    st.need_ffmpeg()
    source_lang, target = opts["source"], opts["target"]
    folder = Speech._folder(event)
    token = secrets.token_hex(5)
    files = []
    try:
        callback = event.progress(download=True)
        media = await event.reply_message.download_media(folder + f"DB-{token}", progress_callback=callback)
        files.append(media)
        info = await st.probe(media)
        if not info["has_audio"]:
            raise RuntimeError("The Media Has No Audio Track.")
        if info["duration"] > MAX_SECONDS:
            return await event.edit(S["toolong"].format(MAX_SECONDS // 60))
        async with st.HEAVY:
            async def progress(done, total):
                await event.edit(S["recognizing"].format(source_lang, done, total))

            segments, _ = await st.transcribe(media, source_lang, folder, token, progress, max_seconds=MAX_SECONDS)
            if not segments:
                return await event.edit(S["none"])
            if len(segments) > MAX_SEGMENTS:
                return await event.edit(S["toomany"].format(MAX_SEGMENTS))
            voice = await Speech._pick_voice(opts["voice"], target, opts["gender"], "")
            if not voice:
                return await event.edit(S["novoice"].format(opts["voice"] if opts["voice"] != "auto" else target))

            await event.edit(S["translating"].format(target))
            gate = asyncio.Semaphore(5)
            src_short = st.short(source_lang)

            async def translate(seg):
                async with gate:
                    text, _ = await client.functions.tr_translate(seg["text"], target, src_short)
                    return (text or "").strip() or seg["text"]

            texts = list(await asyncio.gather(*(translate(seg) for seg in segments)))

            done = 0

            async def synth(index, text):
                nonlocal done
                path = folder + f"DB-{token}-{index:03d}.mp3"
                files.append(path)
                await _speak(text, voice, path)
                done += 1
                if done == 1 or done % 5 == 0 or done == len(texts):
                    try:
                        await event.edit(S["speaking"].format(voice, done, len(texts)))
                    except Exception:
                        pass
                return path

            paths = await asyncio.gather(*(synth(i, t) for i, t in enumerate(texts)))
            durations = [(await st.probe(p))["duration"] for p in paths]
            items = []
            for i, seg in enumerate(segments):
                nxt = segments[i + 1]["start"] if i + 1 < len(segments) else seg["end"] + 1.0
                items.append((seg["start"], plan_speed(durations[i], max(0.4, nxt - seg["start"]))))

            await event.edit(S["mixing"])
            is_voice = bool(getattr(event.reply_message, "voice", None))
            if info["has_video"]:
                ext = "mp4"
            else:
                ext = "ogg" if is_voice else "mp3"
            out = folder + f"DB-{token}-out.{ext}"
            files.append(out)
            args = ["-i", media]
            for p in paths:
                args += ["-i", p]
            args += ["-filter_complex", build_filter(items, opts["mix"])]
            if ext == "mp4":
                args += ["-map", "0:v:0", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart"]
            elif ext == "ogg":
                args += ["-map", "[out]", "-c:a", "libopus", "-b:a", "48k", "-ac", "1", "-ar", "48000"]
            else:
                args += ["-map", "[out]", "-c:a", "libmp3lame", "-q:a", "3"]
            await st.ffmpeg(*args, out, timeout=3600)
            if not os.path.isfile(out) or os.path.getsize(out) < 500:
                raise RuntimeError("ffmpeg Produced An Empty File")
        caption = S["done"].format(target, voice)
        await event.client.send_file(event.chat_id, out, caption=caption, reply_to=event.reply_message.id,
                                     supports_streaming=(ext == "mp4"), voice_note=(ext == "ogg" and not opts["file"]),
                                     force_document=opts["file"], progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        st.rm(*files)


@client.Command(command=r"Dub(?:\s+(.*))?", limitCmd=120)
async def dub(event):
    await event.edit(client.STRINGS["wait"])
    raw = (event.pattern_match.group(1) or "").strip()

    async def task():
        try:
            await run_dub(event, raw)
        except Exception as exc:
            client.LOGS.warning("Dub failed: %s", str(exc)[:500])
            await event.edit(client.getstrings(STRINGS)["error"].format((str(exc) or type(exc).__name__)[-400:].replace("`", "'")))

    asyncio.create_task(task())


@client.Command(command=r"DubLang (\S+)")
async def dublang(event):
    code = _resolve(event.pattern_match.group(1))
    if not code:
        return await event.edit(client.getstrings(STRINGS)["bad"].format(event.pattern_match.group(1)))
    event.client.DB.set_key("DUB_TARGET", code)
    await event.edit(client.getstrings(STRINGS)["set"].format(code))
