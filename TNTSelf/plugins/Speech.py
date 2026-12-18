import asyncio
import glob
import json
import os
import re
import secrets
import shutil
import time

import aiohttp
import edge_tts

from TNTSelf import client

__NAME__ = "Speech"
__INFO__ = {
    "Help": "Free text to speech (300+ neural voices, 70+ languages) and speech to text (voice, audio, video). No API key needed.",
    "Commands": {
        "{CMD}TTS <Text> [Options]": {
            "Help": "Convert text (or the replied text) to a voice message. Language is auto-detected unless set.",
            "Input": {
                "<Text>": "Text to speak",
                "[Options]": "lang=fa voice=Farid male female rate=+20 pitch=-5 vol=+10 mp3 file (options go before the text)",
            },
            "Reply": ["Text"],
        },
        "{CMD}TTSVoices [Lang/Name]": {"Help": "List the available voices, e.g. TTSVoices fa"},
        "{CMD}TTSSet <Key> <Value>": {
            "Help": "Set defaults. Keys: voice (auto or name), gender (female|male), rate (-50..100), pitch (-50..50), volume (-50..50), format (voice|mp3).",
        },
        "{CMD}TTSInfo": {"Help": "Show the text to speech and speech to text defaults."},
        "{CMD}TTSReset": {"Help": "Reset the text to speech defaults."},
        "{CMD}STT [Lang] [Options]": {
            "Help": "Convert the replied voice / audio / video to text. Long media is split automatically.",
            "Input": {"[Lang]": "fa en ar tr ru de fr es ... or a full code like en-GB", "[Options]": "file (send the result as a .txt file)"},
            "Reply": ["Music", "Voice", "Video"],
        },
        "{CMD}STTLang <Lang>": {"Help": "Set the default speech to text language (default: fa)."},
        "{CMD}STTLangs": {"Help": "Show the supported language shortcuts."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tts_wait": "**{STR} Generating the voice ...**",
    "tts_done": "**{STR} Voice:** ( `{}` )",
    "tts_empty": "**{STR} Send a text or reply to a text message.** e.g. `TTS lang=en Hello world`",
    "tts_toolong": "**{STR} The text is too long (max {} characters).**",
    "tts_novoice": "**{STR} No voice was found for** ( `{}` )**. Send** `TTSVoices` **to see the list.**",
    "tts_error": "**{STR} The voice could not be generated:**\n\n`{}`",
    "stt_converting": "**{STR} Converting speech to text** ( `{}` ) **...** `{}/{}`",
    "stt_done": "**{STR} Speech converted to text!**\n\n**{STR} Language:** ( `{}` )\n**{STR} Results:**\n\n{}",
    "stt_none": "**{STR} No speech was recognized.** Try another language, e.g. `STT en`.",
    "stt_error": "**{STR} The convert is not completed:**\n\n`{}`",
    "stt_toolarge": "**{STR} The file is too large (max {}MB).**",
    "stt_noffmpeg": "**{STR} ffmpeg is not installed on this server.**",
    "set": "**{STR} Speech default** `{}` **=** `{}`",
    "badset": "**{STR} Invalid key/value.** Send `TTSInfo` to see the options.",
    "reset": "**{STR} Speech defaults were reset.**",
    "stt_lang": "**{STR} Speech to text language:** ( `{}` )",
}

MAX_TEXT = 6000
MAX_STT_MB = 150
MAX_STT_SECONDS = 1800
CHUNK_SECONDS = 45
GOOGLE_STT = "http://www.google.com/speech-api/v2/recognize"
GOOGLE_KEY = "AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw"  # public key used by Chromium's speech input
DEFAULTS = {"voice": "auto", "gender": "female", "rate": 0, "pitch": 0, "volume": 0, "format": "voice"}
LIMITS = {"rate": (-50, 100), "pitch": (-50, 50), "volume": (-50, 50)}
LANGS = {
    "fa": "fa-IR", "en": "en-US", "ar": "ar-SA", "tr": "tr-TR", "ru": "ru-RU", "de": "de-DE", "fr": "fr-FR",
    "es": "es-ES", "it": "it-IT", "pt": "pt-BR", "hi": "hi-IN", "ur": "ur-PK", "zh": "zh-CN", "ja": "ja-JP",
    "ko": "ko-KR", "nl": "nl-NL", "pl": "pl-PL", "uk": "uk-UA", "id": "id-ID", "az": "az-AZ", "he": "he-IL",
    "sv": "sv-SE", "el": "el-GR", "cs": "cs-CZ", "ro": "ro-RO", "th": "th-TH", "vi": "vi-VN", "bn": "bn-BD",
}
_VOICES = {"time": 0, "data": []}
_LOCK = asyncio.Semaphore(2)


# ---- helpers -------------------------------------------------------------------------
def _folder(event):
    base = getattr(event.client, "PATH", None) or "/tmp/"
    folder = os.path.join(base, "speech") + os.sep
    os.makedirs(folder, exist_ok=True)
    return folder


def _rm(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def _defaults(db):
    saved = db.get_key("TTS_DEFAULTS")
    merged = dict(DEFAULTS)
    if isinstance(saved, dict):
        merged.update({k: v for k, v in saved.items() if k in DEFAULTS})
    return merged


def _num(value):
    """'+20', '20%', '-5hz' -> int, or None."""
    match = re.fullmatch(r"([+-]?\d+)(?:%|hz)?", str(value).strip().lower())
    return int(match.group(1)) if match else None


def _lang_code(value):
    value = str(value).strip()
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,4})?", value):
        return None
    if "-" in value:
        head, tail = value.split("-", 1)
        return f"{head.lower()}-{tail.upper() if len(tail) == 2 else tail.title()}"
    return LANGS.get(value.lower(), f"{value.lower()}-{value.upper()}")


def _detect_locale(text):
    counts = {"fa": 0, "ru": 0, "en": 0, "zh": 0, "ja": 0, "ko": 0, "hi": 0, "el": 0, "he": 0}
    for ch in text:
        code = ord(ch)
        if 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F:
            counts["fa"] += 1
        elif 0x0400 <= code <= 0x04FF:
            counts["ru"] += 1
        elif 0x3040 <= code <= 0x30FF:
            counts["ja"] += 1
        elif 0x4E00 <= code <= 0x9FFF:
            counts["zh"] += 1
        elif 0xAC00 <= code <= 0xD7AF:
            counts["ko"] += 1
        elif 0x0900 <= code <= 0x097F:
            counts["hi"] += 1
        elif 0x0370 <= code <= 0x03FF:
            counts["el"] += 1
        elif 0x0590 <= code <= 0x05FF:
            counts["he"] += 1
        elif ch.isascii() and ch.isalpha():
            counts["en"] += 1
    best = max(counts, key=counts.get)
    if counts[best] == 0:
        return "fa-IR"
    return LANGS[best]


async def _voices():
    if time.time() - _VOICES["time"] > 3600 or not _VOICES["data"]:
        _VOICES["data"] = await edge_tts.list_voices()
        _VOICES["time"] = time.time()
    return _VOICES["data"]


async def _pick_voice(voice, lang, gender, text):
    voices = await _voices()
    if voice and voice != "auto":
        low = voice.lower()
        for item in voices:
            if item["ShortName"].lower() == low:
                return item["ShortName"]
        found = [item for item in voices if low in item["ShortName"].lower() and (not lang or item["Locale"].lower().startswith(lang.lower()[:2]))] \
            or [item for item in voices if low in item["ShortName"].lower()]
        return found[0]["ShortName"] if found else None
    locale = lang or _detect_locale(text)
    exact = [item for item in voices if item["Locale"].lower() == locale.lower()] if "-" in locale else []
    pool = exact or [item for item in voices if item["Locale"].lower().startswith(locale.lower()[:2] + "-")]
    if not pool:
        return None
    same = [item for item in pool if item["Gender"].lower() == gender.lower()]
    return (same or pool)[0]["ShortName"]


def _parse_tts(text, defaults):
    """Leading options (k=v / flags) followed by the text to speak."""
    opts = {"voice": defaults["voice"], "gender": defaults["gender"], "rate": defaults["rate"], "pitch": defaults["pitch"],
            "volume": defaults["volume"], "format": defaults["format"], "lang": None, "file": False}
    rest = text.strip()
    while rest:
        parts = rest.split(None, 1)
        word = parts[0]
        low = word.lower()
        if low in ("male", "female"):
            opts["gender"] = low
        elif low in ("mp3", "audio"):
            opts["format"] = "mp3"
        elif low in ("voicenote", "ogg"):
            opts["format"] = "voice"
        elif low == "file":
            opts["file"] = True
        elif re.match(r"^[a-z]+=\S", low):
            key, value = word.split("=", 1)
            key = {"l": "lang", "v": "voice", "r": "rate", "p": "pitch", "vol": "volume", "g": "gender"}.get(key.lower(), key.lower())
            if key == "lang" and _lang_code(value):
                opts["lang"] = _lang_code(value)
            elif key == "voice":
                opts["voice"] = value
            elif key == "gender" and value.lower() in ("male", "female"):
                opts["gender"] = value.lower()
            elif key in LIMITS and _num(value) is not None:
                low_, high_ = LIMITS[key]
                opts[key] = max(low_, min(high_, _num(value)))
            else:
                break
        else:
            break
        rest = parts[1].strip() if len(parts) > 1 else ""
    return opts, rest


async def _ffmpeg(*args):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg is not installed")
    proc = await asyncio.create_subprocess_exec(exe, "-y", "-loglevel", "error", *args,
                                                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError((err or b"ffmpeg failed").decode(errors="ignore")[-300:])


def _clean_error(exc):
    return (str(exc) or type(exc).__name__)[-400:].replace("`", "'")


async def _guard(event, coro, key):
    try:
        await coro
    except Exception as exc:
        client.LOGS.warning("Speech failed: %s", str(exc)[:500])
        await event.edit(client.getstrings(STRINGS)[key].format(_clean_error(exc)))


# ---- text to speech ------------------------------------------------------------------
async def do_tts(event, raw):
    defaults = _defaults(event.client.DB)
    opts, text = _parse_tts(raw, defaults)
    if not text and event.reply_message:
        text = (event.reply_message.text or event.reply_message.caption or "").strip()
    if not text:
        return await event.edit(client.getstrings(STRINGS)["tts_empty"])
    if len(text) > MAX_TEXT:
        return await event.edit(client.getstrings(STRINGS)["tts_toolong"].format(MAX_TEXT))
    voice = await _pick_voice(opts["voice"], opts["lang"], opts["gender"], text)
    if not voice:
        return await event.edit(client.getstrings(STRINGS)["tts_novoice"].format(opts["voice"] if opts["voice"] != "auto" else opts["lang"]))
    folder = _folder(event)
    token = secrets.token_hex(5)
    mp3 = folder + f"TTS-{token}.mp3"
    ogg = folder + f"TTS-{token}.ogg"
    try:
        async with _LOCK:
            comm = edge_tts.Communicate(text, voice, rate=f"{opts['rate']:+d}%", pitch=f"{opts['pitch']:+d}Hz",
                                        volume=f"{opts['volume']:+d}%")
            await asyncio.wait_for(comm.save(mp3), 90)
        if not os.path.exists(mp3) or os.path.getsize(mp3) < 200:
            raise RuntimeError("The service returned no audio.")
        caption = client.getstrings(STRINGS)["tts_done"].format(voice)
        kwargs = {"reply_to": event.reply_message.id} if event.reply_message else {}
        send_path, as_voice = mp3, False
        if opts["format"] == "voice" and not opts["file"]:
            try:
                await _ffmpeg("-i", mp3, "-vn", "-c:a", "libopus", "-b:a", "48k", "-ar", "48000", "-ac", "1", ogg)
                send_path, as_voice = ogg, True
            except Exception:
                send_path, as_voice = mp3, False
        await event.client.send_file(event.chat_id, send_path, caption=caption, voice_note=as_voice,
                                     force_document=opts["file"], **kwargs)
        await event.delete()
    finally:
        _rm(mp3, ogg)


@client.Command(command=r"TTS(?:\s+([\s\S]*))?", limitCmd=30)
async def tts(event):
    await event.edit(client.getstrings(STRINGS)["tts_wait"])
    asyncio.create_task(_guard(event, do_tts(event, (event.pattern_match.group(1) or "").strip()), "tts_error"))


@client.Command(command=r"TTSVoices(?:\s+(.*))?")
async def ttsvoices(event):
    query = (event.pattern_match.group(1) or "").strip().lower()
    try:
        voices = await _voices()
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["tts_error"].format(_clean_error(exc)))
    if not query:
        langs = {}
        for item in voices:
            code = item["Locale"].split("-")[0]
            langs[code] = langs.get(code, 0) + 1
        line = "  ".join(f"`{k}`({v})" for k, v in sorted(langs.items()))
        return await event.edit(f"**{len(voices)} voices, {len(langs)} languages:**\n\n{line}\n\n**Example:** `TTSVoices fa`")
    found = [v for v in voices if query in v["ShortName"].lower() or query in v["Locale"].lower() or query == v["Gender"].lower()]
    if not found:
        return await event.edit(client.getstrings(STRINGS)["tts_novoice"].format(query))
    lines = [f"`{v['ShortName']}` ({v['Gender'][0]})" for v in found[:60]]
    more = f"\n\n+{len(found) - 60} more, narrow the search." if len(found) > 60 else ""
    await event.edit(f"**{len(found)} voices for** `{query}`**:**\n\n" + "\n".join(lines) + more + "\n\n**Use:** `TTS voice=<name> text`")


@client.Command(command=r"TTSSet (\w+) (\S+)")
async def ttsset(event):
    key, value = event.pattern_match.group(1).lower(), event.pattern_match.group(2)
    ok = False
    if key in LIMITS and _num(value) is not None:
        low, high = LIMITS[key]
        value, ok = max(low, min(high, _num(value))), True
    elif key == "gender" and value.lower() in ("male", "female"):
        value, ok = value.lower(), True
    elif key == "format" and value.lower() in ("voice", "mp3"):
        value, ok = value.lower(), True
    elif key == "voice":
        if value.lower() == "auto":
            value, ok = "auto", True
        else:
            try:
                ok = await _pick_voice(value, None, "female", "") is not None
            except Exception:
                ok = False
    if not ok:
        return await event.edit(client.getstrings(STRINGS)["badset"])
    saved = _defaults(event.client.DB)
    saved[key] = value
    event.client.DB.set_key("TTS_DEFAULTS", saved)
    await event.edit(client.getstrings(STRINGS)["set"].format(key, value))


@client.Command(command="TTSInfo")
async def ttsinfo(event):
    d = _defaults(event.client.DB)
    lines = ["**Text to speech defaults**\n"] + [f"- **{k}:** `{v}`" for k, v in d.items()]
    lines.append(f"\n**Speech to text language:** `{event.client.DB.get_key('STT_LANG') or 'fa-IR'}`")
    lines.append("\n**TTS options:** `lang=fa` `voice=Farid` `male` `female` `rate=+20` `pitch=-5` `vol=+10` `mp3` `file`")
    lines.append("**Examples:** `TTS سلام دنیا`  `TTS lang=en voice=Guy rate=+10 Hello`  `STT en`")
    await event.edit("\n".join(lines))


@client.Command(command="TTSReset")
async def ttsreset(event):
    event.client.DB.del_key("TTS_DEFAULTS")
    await event.edit(client.getstrings(STRINGS)["reset"])


# ---- speech to text ------------------------------------------------------------------
async def _recognize(session, flac, lang):
    params = {"client": "chromium", "lang": lang, "key": GOOGLE_KEY, "maxresults": 1}
    last = None
    for attempt in range(3):
        try:
            async with session.post(GOOGLE_STT, params=params, data=flac,
                                    headers={"Content-Type": "audio/x-flac; rate=16000"}) as resp:
                body = await resp.text()
                if resp.status != 200:
                    raise RuntimeError(f"Recognition service answered HTTP {resp.status}")
            for line in body.splitlines():
                try:
                    data = json.loads(line)
                except ValueError:
                    continue
                for result in data.get("result") or []:
                    alts = result.get("alternative") or []
                    if alts and alts[0].get("transcript"):
                        return alts[0]["transcript"]
            return ""
        except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as exc:
            last = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(str(last) or "Recognition service is unreachable")


async def do_stt(event, raw):
    if reply := event.checkReply(["Music", "Voice", "Video"]):
        return await event.edit(reply)
    size = event.reply_message.file.size or 0
    if size > MAX_STT_MB * 1024 * 1024:
        return await event.edit(client.getstrings(STRINGS)["stt_toolarge"].format(MAX_STT_MB))
    if not shutil.which("ffmpeg"):
        return await event.edit(client.getstrings(STRINGS)["stt_noffmpeg"])
    lang = event.client.DB.get_key("STT_LANG") or "fa-IR"
    as_file = False
    for word in raw.split():
        if word.lower() == "file":
            as_file = True
        elif _lang_code(word):
            lang = _lang_code(word)
    folder = _folder(event)
    token = secrets.token_hex(5)
    source = None
    chunks = []
    try:
        callback = event.progress(download=True)
        source = await event.reply_message.download_media(folder + f"STT-{token}", progress_callback=callback)
        await _ffmpeg("-i", source, "-vn", "-t", str(MAX_STT_SECONDS), "-ac", "1", "-ar", "16000", "-c:a", "flac",
                      "-f", "segment", "-segment_time", str(CHUNK_SECONDS), "-reset_timestamps", "1", folder + f"STT-{token}-%03d.flac")
        chunks = sorted(glob.glob(folder + f"STT-{token}-*.flac"))
        if not chunks:
            raise RuntimeError("The media has no audio track.")
        parts = []
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
            for index, chunk in enumerate(chunks, 1):
                if index == 1 or index % 3 == 0:
                    try:
                        await event.edit(client.getstrings(STRINGS)["stt_converting"].format(lang, index, len(chunks)))
                    except Exception:
                        pass
                with open(chunk, "rb") as stream:
                    text = await _recognize(session, stream.read(), lang)
                if text:
                    parts.append(text.strip())
        result = " ".join(parts).strip()
        if not result:
            return await event.edit(client.getstrings(STRINGS)["stt_none"])
        if as_file or len(result) > 3300:
            path = folder + f"STT-{token}.txt"
            with open(path, "w", encoding="utf-8") as stream:
                stream.write(result)
            try:
                await event.client.send_file(event.chat_id, path, caption=f"**Speech to text** ( `{lang}` )",
                                             reply_to=event.reply_message.id, force_document=True)
            finally:
                _rm(path)
            await event.delete()
        else:
            await event.edit(client.getstrings(STRINGS)["stt_done"].format(lang, f"`{result}`"))
    finally:
        _rm(source, *chunks)


@client.Command(command=r"STT(?:\s+(.*))?", limitCmd=60)
async def stt(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(_guard(event, do_stt(event, (event.pattern_match.group(1) or "").strip()), "stt_error"))


@client.Command(command=r"STTLang (\S+)")
async def sttlang(event):
    code = _lang_code(event.pattern_match.group(1))
    if not code:
        return await event.edit(client.getstrings(STRINGS)["badset"])
    event.client.DB.set_key("STT_LANG", code)
    await event.edit(client.getstrings(STRINGS)["stt_lang"].format(code))


@client.Command(command="STTLangs")
async def sttlangs(event):
    lines = "  ".join(f"`{k}` {v}" for k, v in LANGS.items())
    await event.edit(f"**Speech to text languages:**\n\n{lines}\n\nAny code like `en-GB` also works.\n**Example:** `STT en` or `STTLang fa`")
