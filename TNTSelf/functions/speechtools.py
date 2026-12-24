"""Free speech-to-text with timing, shared by ToText, Subtitle, Dub and TranslateVoice.

Pipeline: ffmpeg converts the media to 16 kHz mono FLAC, ``silencedetect`` finds the pauses,
the speech between pauses is cut into short segments (2-12 s) and each segment is recognised
by Google's free Chromium speech endpoint. The result is a list of
``{"start": s, "end": s, "text": str}`` dicts, so callers get real timing for subtitles and dubbing.
No API key is needed. Never imported with ``*``: use ``from TNTSelf.functions import speechtools``.
"""
import asyncio
import json
import os
import re
import shutil

import aiohttp

GOOGLE_STT = "http://www.google.com/speech-api/v2/recognize"
GOOGLE_KEY = "AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw"  # public key used by Chromium's speech input
MAX_MEDIA_MB = 150
MAX_SECONDS = 1800
MIN_SEG = 0.35
MAX_SEG = 12.0
TARGET_SEG = 8.0

LANGS = {
    "fa": "fa-IR", "en": "en-US", "ar": "ar-SA", "tr": "tr-TR", "ru": "ru-RU", "de": "de-DE", "fr": "fr-FR",
    "es": "es-ES", "it": "it-IT", "pt": "pt-BR", "hi": "hi-IN", "ur": "ur-PK", "zh": "zh-CN", "ja": "ja-JP",
    "ko": "ko-KR", "nl": "nl-NL", "pl": "pl-PL", "uk": "uk-UA", "id": "id-ID", "az": "az-AZ", "he": "he-IL",
    "sv": "sv-SE", "el": "el-GR", "cs": "cs-CZ", "ro": "ro-RO", "th": "th-TH", "vi": "vi-VN", "bn": "bn-BD",
}

# Concurrent heavy jobs (burning subtitles, dubbing) are limited so the bot stays responsive.
HEAVY = asyncio.Semaphore(2)


def lang_code(value):
    """'fa' -> 'fa-IR', 'en-gb' -> 'en-GB', anything that is not a language code -> None."""
    value = str(value).strip()
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,4})?", value):
        return None
    if "-" in value:
        head, tail = value.split("-", 1)
        return f"{head.lower()}-{tail.upper() if len(tail) == 2 else tail.title()}"
    return LANGS.get(value.lower(), f"{value.lower()}-{value.upper()}")


def short(code):
    """'fa-IR' -> 'fa'."""
    return str(code).split("-")[0].lower()


def rm(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


# ---- ffmpeg ---------------------------------------------------------------------------
async def run(args, timeout=900, capture_out=False):
    """Run a program; returns (returncode, stdout bytes, stderr text). Kills it on timeout or cancel."""
    proc = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE if capture_out else asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except BaseException:
        try:
            proc.kill()
            await proc.wait()
        except Exception:
            pass
        raise
    return proc.returncode, out or b"", (err or b"").decode(errors="ignore")


def need_ffmpeg():
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg Is Not Installed On This Server.")
    return exe


async def ffmpeg(*args, timeout=900):
    code, _, err = await run([need_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", *args], timeout)
    if code != 0:
        raise RuntimeError((err or "ffmpeg failed").strip()[-300:])


async def probe(path):
    """Return {'duration', 'width', 'height', 'has_video', 'has_audio'} for a media file."""
    exe = shutil.which("ffprobe")
    info = {"duration": 0.0, "width": 0, "height": 0, "has_video": False, "has_audio": False}
    if not exe:
        return info
    code, out, _ = await run([exe, "-v", "error", "-show_entries",
                              "format=duration:stream=codec_type,width,height:stream_tags=rotate:stream_side_data=rotation",
                              "-of", "json", path], 60, capture_out=True)
    if code != 0:
        return info
    try:
        data = json.loads(out.decode() or "{}")
    except ValueError:
        return info
    try:
        info["duration"] = float((data.get("format") or {}).get("duration") or 0)
    except (TypeError, ValueError):
        pass
    for stream in data.get("streams") or []:
        kind = stream.get("codec_type")
        if kind == "audio":
            info["has_audio"] = True
        elif kind == "video" and not info["has_video"] and stream.get("width"):
            info["has_video"] = True
            width, height = int(stream.get("width") or 0), int(stream.get("height") or 0)
            rotation = (stream.get("tags") or {}).get("rotate")
            for side in stream.get("side_data_list") or []:
                rotation = side.get("rotation", rotation)
            try:
                if abs(int(float(rotation or 0))) % 180 == 90:
                    width, height = height, width
            except (TypeError, ValueError):
                pass
            info["width"], info["height"] = width, height
    return info


# ---- segmentation ----------------------------------------------------------------------
def plan_segments(duration, silences):
    """Turn silence intervals [(start, end)] into speech segments [(start, end)] of at most MAX_SEG seconds."""
    speech, cursor = [], 0.0
    for s_start, s_end in sorted(silences):
        if s_start - cursor >= MIN_SEG:
            speech.append((cursor, s_start))
        cursor = max(cursor, s_end)
    if duration - cursor >= MIN_SEG:
        speech.append((cursor, duration))
    # join pieces separated by tiny gaps so sentences are not cut into one-word segments
    merged = []
    for start, end in speech:
        if merged and start - merged[-1][1] < 0.6 and end - merged[-1][0] <= TARGET_SEG:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    result = []
    for start, end in merged:
        length = end - start
        if length <= MAX_SEG:
            result.append((start, end))
            continue
        pieces = int(length // TARGET_SEG) + 1
        step = length / pieces
        result.extend((start + i * step, start + (i + 1) * step) for i in range(pieces))
    return result


async def _silences(flac):
    code, _, err = await run([need_ffmpeg(), "-hide_banner", "-nostats", "-i", flac, "-af",
                              "silencedetect=noise=-33dB:d=0.35", "-f", "null", "-"], 600)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    pairs = []
    for index, start in enumerate(starts):
        pairs.append((max(0.0, start), ends[index] if index < len(ends) else float("inf")))
    return pairs


async def _recognize(session, flac, lang):
    params = {"client": "chromium", "lang": lang, "key": GOOGLE_KEY, "maxresults": 1}
    last = None
    for attempt in range(3):
        try:
            async with session.post(GOOGLE_STT, params=params, data=flac,
                                    headers={"Content-Type": "audio/x-flac; rate=16000"}) as resp:
                body = await resp.text()
                if resp.status != 200:
                    raise RuntimeError(f"Recognition Service Answered HTTP {resp.status}")
            for line in body.splitlines():
                try:
                    data = json.loads(line)
                except ValueError:
                    continue
                for result in data.get("result") or []:
                    alts = result.get("alternative") or []
                    if alts and alts[0].get("transcript"):
                        return alts[0]["transcript"].strip()
            return ""
        except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError) as exc:
            last = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(str(last) or "Recognition Service Is Unreachable")


async def transcribe(source, lang, folder, token, progress=None, max_seconds=MAX_SECONDS):
    """Recognise the speech of any audio/video file.

    Returns ``(segments, duration)``. ``progress`` is an optional ``async def (done, total)``.
    Raises RuntimeError with a readable message on failure.
    """
    info = await probe(source)
    if info["duration"] and not info["has_audio"]:
        raise RuntimeError("The Media Has No Audio Track.")
    full = os.path.join(folder, f"SP-{token}-full.flac")
    cuts = []
    try:
        await ffmpeg("-i", source, "-vn", "-t", str(max_seconds), "-ac", "1", "-ar", "16000", "-c:a", "flac", full)
        if not os.path.exists(full):
            raise RuntimeError("The Media Has No Audio Track.")
        duration = (await probe(full))["duration"] or info["duration"] or 0.0
        if duration <= 0:
            raise RuntimeError("The Media Has No Audio Track.")
        plan = plan_segments(duration, [(a, min(b, duration)) for a, b in await _silences(full)])
        if not plan:
            plan = plan_segments(duration, [])
        gate = asyncio.Semaphore(4)
        done = 0
        results = [None] * len(plan)
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
            async def work(index, start, end):
                nonlocal done
                async with gate:
                    code, data, err = await run(
                        [need_ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}",
                         "-i", full, "-c:a", "flac", "-f", "flac", "pipe:1"], 120, capture_out=True)
                    if code != 0 or not data:
                        raise RuntimeError((err or "ffmpeg failed").strip()[-200:])
                    text = await _recognize(session, data, lang)
                    results[index] = {"start": round(start, 2), "end": round(end, 2), "text": text}
                    done += 1
                    if progress and (done == 1 or done % 5 == 0 or done == len(plan)):
                        try:
                            await progress(done, len(plan))
                        except Exception:
                            pass
            await asyncio.gather(*(work(i, s, e) for i, (s, e) in enumerate(plan)))
        return [seg for seg in results if seg and seg["text"]], duration
    finally:
        rm(full, *cuts)


# ---- text formats ----------------------------------------------------------------------
def timestamp(seconds, sep=","):
    ms = int(round(max(0.0, seconds) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


def to_srt(segments):
    blocks = []
    for index, seg in enumerate(segments, 1):
        blocks.append(f"{index}\n{timestamp(seg['start'])} --> {timestamp(seg['end'])}\n{seg['text']}\n")
    return "\n".join(blocks)


def plain_text(segments, with_time=False):
    if with_time:
        return "\n".join(f"[{timestamp(s['start'], '.')[:-4]}] {s['text']}" for s in segments)
    return " ".join(s["text"] for s in segments)


def wrap(text, width):
    """Wrap subtitle text on spaces into lines of at most ``width`` characters (max 3 lines)."""
    words, lines, current = text.split(), [], ""
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines
