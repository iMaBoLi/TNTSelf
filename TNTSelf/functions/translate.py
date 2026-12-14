"""Translation helpers shared by the Translate / AutoTranslate plugins (no API key needed)."""
import asyncio
import re

import aiohttp

__all__ = ["tr_resolve_lang", "tr_translate", "tr_detect", "tr_split", "TR_ALIASES"]

TR_ALIASES = {
    "farsi": "fa", "persian": "fa", "parsi": "fa", "iran": "fa", "chinese": "zh-CN", "zh": "zh-CN", "cn": "zh-CN",
    "tw": "zh-TW", "english": "en", "eng": "en", "arab": "ar", "turk": "tr", "turkish": "tr", "russian": "ru",
    "german": "de", "french": "fr", "spanish": "es", "italian": "it", "japanese": "ja", "korean": "ko", "hindi": "hi",
    "he": "iw", "hebrew": "iw", "jw": "jw", "fil": "tl",
}
_GTX = "https://translate.googleapis.com/translate_a/single"
_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}


def tr_resolve_lang(value, langs):
    """Language code or name (any case) -> valid code, else None."""
    if not value:
        return None
    value = value.strip().lower().replace("_", "-")
    by_code = {k.lower(): k for k in langs}
    if value in by_code:
        return by_code[value]
    if value in TR_ALIASES:
        return TR_ALIASES[value] if TR_ALIASES[value] in langs else by_code.get(TR_ALIASES[value].lower())
    by_name = {str(v).lower(): k for k, v in langs.items()}
    return by_name.get(value)


def tr_split(text, size=4000):
    """Split long text on paragraph / line / sentence boundaries."""
    if len(text) <= size:
        return [text]
    parts, current = [], ""
    for piece in re.split(r"(?<=\n)|(?<=[.!?؟۔]\s)", text):
        if len(current) + len(piece) > size and current:
            parts.append(current)
            current = ""
        while len(piece) > size:
            parts.append(piece[:size])
            piece = piece[size:]
        current += piece
    if current:
        parts.append(current)
    return parts


async def _gtx(text, source, target, session):
    params = {"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text}
    async with session.get(_GTX, params=params) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        data = await r.json(content_type=None)
    out = "".join(seg[0] for seg in data[0] if seg and seg[0])
    return out, (data[2] if len(data) > 2 else source)


def _deep(text, source, target):
    from deep_translator import GoogleTranslator, MyMemoryTranslator
    try:
        return GoogleTranslator(source=source, target=target).translate(text)
    except Exception:
        return MyMemoryTranslator(source="auto" if source == "auto" else source, target=target).translate(text)


async def tr_translate(text, target, source="auto"):
    """Return (translated_text, detected_source_language)."""
    chunks = tr_split(text)
    result, detected = [], source
    timeout = aiohttp.ClientTimeout(total=25)
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=_HEAD) as session:
            for chunk in chunks:
                out, det = await _gtx(chunk, source, target, session)
                result.append(out)
                if detected == "auto":
                    detected = det
        return "".join(result), detected
    except Exception:
        result = []
        for chunk in chunks:
            result.append(await asyncio.to_thread(_deep, chunk, source, target) or "")
        return "".join(result), detected


async def tr_detect(text):
    _, lang = await tr_translate(text[:500], "en")
    return lang
