from TNTSelf import client
import asyncio
import requests
import os

__NAME__ = "Ocr"
__INFO__ = {
    "Help": "To Extract Text From Your Photos!",
    "Commands": {
        "{CMD}SetOcrKey <Key>": {
            "Help": "To Setting OcrApi Key",
            "Input": {
                "<Key>": "OcrApi Key"
            }
        },
        "{CMD}Ocr <Lang>": {
            "Help": "To Get Ocr Text",
            "Input": {
                "<Lang>": "Ocr Language"
            }
        },
        "{CMD}OcrLangs": {
            "Help": "To Get Ocr Languages"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The Ocr ApiKey** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The Ocr ApiKey Is Not Saved!**",
    "notlang": "**{STR} The Entered Language Is Not Found!**",
    "notcom": "**{STR} The Extract Text Not Completed!**\n**Error:** ( `{}` )",
    "notresult": "**{STR} The Extract Text Completed And Not Text Finded!**",
    "result": "**{STR} The Extract Text Completed!**\n**Language:** ( `{}` )\n\n**Result:** ( `{}` )",
    "langs": "**{STR} The Available OcrApi Languages:**\n\n"
}

def ocr_file(apikey, file, language):
    payload = {"isOverlayRequired": True, "apikey": apikey, "language": language}
    with open(file, "rb") as fget:
        req = requests.post("https://api.ocr.space/parse/image", files={"filename": fget}, data=payload, timeout=(10, 90))
    raw = req.json()
    if isinstance(raw, str):
        if "API Key is not specified" in raw or "The API key is invalid" in raw:
            return False, "Invalid Api Key"
        return False, raw
    if raw.get("IsErroredOnProcessing"):
        message = raw.get("ErrorMessage") or "Unknown Error"
        return False, message[0] if isinstance(message, list) else str(message)
    return True, "\n".join(item.get("ParsedText", "") for item in raw.get("ParsedResults", [])).strip()

@client.Command(command="SetOcrKey (.*)")
async def saveocrapi(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1).strip()
    event.client.DB.set_key("OCR_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="Ocr (.*)", limitCmd=60)
async def ocrapi(event):
    await event.edit(client.STRINGS["wait"])
    lang = event.pattern_match.group(1).strip()
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    apikey = event.client.DB.get_key("OCR_APIKEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    if lang not in client.functions.OCRLANGS:
        return await event.edit(client.getstrings(STRINGS)["notlang"])
    photo = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        stat, res = await asyncio.to_thread(ocr_file, apikey, photo, lang)
    except Exception as exc:
        stat, res = False, str(exc)
    finally:
        if photo and os.path.exists(photo):
            os.remove(photo)
    res = str(res).replace("`", "'")
    if not stat:
        return await event.edit(client.getstrings(STRINGS)["notcom"].format(res[:200]))
    if not res:
        return await event.edit(client.getstrings(STRINGS)["notresult"])
    await event.edit(client.getstrings(STRINGS)["result"].format(client.functions.OCRLANGS[lang], res[:3300]))

@client.Command(command="OcrLangs")
async def ocrlangs(event):
    await event.edit(client.STRINGS["wait"])
    text = client.getstrings(STRINGS)["langs"]
    for lang in client.functions.OCRLANGS:
        text += f"• `{lang}` - **{client.functions.OCRLANGS[lang]}**\n"
    await event.edit(text)
