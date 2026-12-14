import asyncio
import os

import requests

from TNTSelf import client

__NAME__ = "Ocr"
__INFO__ = {
    "Help": "Extract text from photos / image files / PDF first page (OCR.space). Works without a key (shared free key); set your own for better limits.",
    "Commands": {
        "{CMD}Ocr [Lang]": {"Help": "Extract text from the replied photo. Lang is optional (default: your saved language or eng).",
                             "Reply": ["Photo"], "Input": {"[Lang]": "Ocr Language code or name"}},
        "{CMD}OcrLang <Lang>": {"Help": "Set the default OCR language."},
        "{CMD}OcrLangs": {"Help": "List OCR languages."},
        "{CMD}OcrSend [Lang]": {"Help": "Like Ocr but sends the result as a .txt file (for long texts).", "Reply": ["Photo"]},
        "{CMD}SetOcrKey <Key>": {"Help": "Set your OCR.space API key (free at ocr.space)."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The Ocr ApiKey Has Been Saved!**",
    "notsave": "**{STR} The Ocr ApiKey Is Not Saved!**",
    "notlang": "**{STR} The Entered Language Is Not Found!**\nUse `OcrLangs`.",
    "notcom": "**{STR} The Extract Text Not Completed!**\n**Error:** ( `{}` )",
    "notresult": "**{STR} The Extract Text Completed And Not Text Finded!**",
    "result": "**{STR} The Extract Text Completed!**\n**Language:** ( `{}` )\n\n**Result:** ( `{}` )",
    "langs": "**{STR} The Available OcrApi Languages:**\n\n",
    "setlang": "**{STR} The Default OCR Language:** ( `{}` )",
}

SHARED_KEY = "helloworld"  # OCR.space public demo key (rate limited)
ALIASES = {"en": "eng", "fa": "ara", "persian": "ara", "farsi": "ara", "de": "ger", "fr": "fre", "es": "spa", "ru": "rus", "tr": "tur",
           "it": "ita", "ja": "jpn", "ko": "kor", "zh": "chs", "ar": "ara", "hi": "hin", "pt": "por", "nl": "dut"}


def resolve_lang(text):
    text = (text or "").strip().lower()
    if not text:
        return None
    if text in client.functions.OCRLANGS:
        return text
    if text in ALIASES:
        return ALIASES[text]
    for code, name in client.functions.OCRLANGS.items():
        if name.lower() == text:
            return code
    return None


def ocr_file(apikey, file, language, engine=2):
    payload = {"isOverlayRequired": False, "apikey": apikey, "language": language, "OCREngine": engine, "scale": True, "detectOrientation": True}
    with open(file, "rb") as fget:
        req = requests.post("https://api.ocr.space/parse/image", files={"filename": fget}, data=payload, timeout=(10, 90))
    raw = req.json()
    if isinstance(raw, str):
        if "API Key" in raw or "API key" in raw:
            return False, "Invalid Api Key"
        return False, raw
    if raw.get("IsErroredOnProcessing"):
        message = raw.get("ErrorMessage") or "Unknown Error"
        message = message[0] if isinstance(message, list) else str(message)
        if engine == 2 and ("not supported" in message.lower() or "engine" in message.lower()):
            return ocr_file(apikey, file, language, 1)
        return False, message
    text = "\n".join(item.get("ParsedText", "") for item in raw.get("ParsedResults", [])).strip()
    return True, text


async def _prepare(event):
    """Download the replied image (or render the first page of a PDF) and return its path."""
    reply = event.reply_message
    path = await reply.download_media(event.client.PATH)
    if path and path.lower().endswith(".pdf"):
        import fitz
        doc = fitz.open(path)
        png = path + ".png"
        doc.load_page(0).get_pixmap(matrix=fitz.Matrix(2.5, 2.5)).save(png)
        doc.close()
        os.remove(path)
        return png
    return path


async def _run(event, send_file=False):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo", "File"]):
        return await event.edit(reply)
    raw = (event.pattern_match.group(1) or "").strip()
    db = event.client.DB
    lang = resolve_lang(raw) if raw else (db.get_key("OCR_LANG") or "eng")
    if not lang:
        return await event.edit(client.getstrings(STRINGS)["notlang"])
    apikey = db.get_key("OCR_APIKEY") or SHARED_KEY
    photo = None
    try:
        photo = await _prepare(event)
        stat, res = await asyncio.to_thread(ocr_file, apikey, photo, lang)
    except Exception as exc:
        stat, res = False, str(exc)
    finally:
        if photo and os.path.exists(photo):
            os.remove(photo)
    res = str(res)
    if not stat:
        return await event.edit(client.getstrings(STRINGS)["notcom"].format(res.replace("`", "'")[:200]))
    if not res.strip():
        return await event.edit(client.getstrings(STRINGS)["notresult"])
    if send_file or len(res) > 3300:
        path = event.client.PATH + "OCR.txt"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(res)
        try:
            await event.client.send_file(event.chat_id, path, caption=f"**📄 OCR** (`{client.functions.OCRLANGS[lang]}`)")
        finally:
            os.remove(path)
        return await event.delete()
    await event.edit(client.getstrings(STRINGS)["result"].format(client.functions.OCRLANGS[lang], res.replace("`", "'")))


@client.Command(command="SetOcrKey (.*)")
async def saveocrapi(event):
    api = event.pattern_match.group(1).strip()
    event.client.DB.set_key("OCR_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"])


@client.Command(command="Ocr(?: (.*))?", limitCmd=60)
async def ocrapi(event):
    await _run(event)


@client.Command(command="OcrSend(?: (.*))?", limitCmd=60)
async def ocrsend(event):
    await _run(event, True)


@client.Command(command="OcrLang (.*)")
async def ocrlang(event):
    lang = resolve_lang(event.pattern_match.group(1))
    if not lang:
        return await event.edit(client.getstrings(STRINGS)["notlang"])
    event.client.DB.set_key("OCR_LANG", lang)
    await event.edit(client.getstrings(STRINGS)["setlang"].format(f"{lang} - {client.functions.OCRLANGS[lang]}"))


@client.Command(command="OcrLangs")
async def ocrlangs(event):
    text = client.getstrings(STRINGS)["langs"]
    for lang in client.functions.OCRLANGS:
        text += f"• `{lang}` - **{client.functions.OCRLANGS[lang]}**\n"
    await event.edit(text + "\n`Persian is not supported by OCR.space; use ara for Arabic script.`")
