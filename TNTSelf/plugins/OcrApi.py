from TNTSelf import client
import requests, os

__INFO__ = {
    "Category": "Tools",
    "Name": "Ocr",
    "Info": {
        "Help": "To Extract Text From Your Photos!",
        "Commands": {
            "{CMD}SetOcrKey <Key>": {
                "Help": "To Setting OcrApi Key",
                "Input": {
                    "<Key>": "OcrApi Key",
                },
            },
            "{CMD}Ocr <Lang>": {
                "Help": "To Get Ocr Text",
                "Input": {
                    "<Lang>": "Ocr Language",
                },
            },
            "{CMD}OcrLangs": {
                "Help": "To Get Ocr Languages",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setapi": "**{STR} The Ocr ApiKey** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The Ocr ApiKey Is Not Saved!**",
    "notlang": "**{STR} The Entered Language Is Not Found!**",
    "notcom": "**{STR} The Extract Text Not Completed!**\n**Error:** ( `{}` )",
    "notresult": "**{STR} The Extract Text Completed And Not Text Finded!**",
    "result": "**{STR} The Extract Text Completed!**\n**Language:** ( `{}` )\n\n**Result:** ( `{}` )",
    "langs": "**{STR} The Available OcrApi Languages:**\n\n"
}

def ocr_file(event, file, language):
    payload = {
        "isOverlayRequired": True,
        "apikey": event.client.DB.get_key("OCR_APIKEY"),
        "language": language,
    }
    with open(file, "rb") as fget:
        req = requests.post("https://api.ocr.space/parse/image", files={'filename': fget}, data=payload)
    raw = req.json()
    if type(raw) == str:
        if "API Key is not specified" in str(raw) or "The API key is invalid" in str(raw):
            return False, "Invalid Api Key"
        return False, raw
    elif raw['IsErroredOnProcessing']:
        return False, raw['ErrorMessage'][0]
    return True, raw['ParsedResults'][0]['ParsedText']

@client.Command(command="SetOcrKey (.*)")
async def saveocrapi(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("OCR_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="Ocr (.*)", limitCmd=60)
async def ocrapi(event):
    await event.edit(client.STRINGS["wait"])
    event.client.loop.create_task(getocrtext(event))
    
async def getocrtext(event):
    lang = event.pattern_match.group(1)
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    if not event.client.DB.get_key("OCR_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    if not lang in client.functions.OCRLANGS:
        return await event.edit(client.getstrings(STRINGS)["notlang"])
    photo = await event.reply_message.download_media(event.client.PATH)
    stat, res = ocr_file(event, photo, lang)
    if not stat:
        return await event.edit(client.getstrings(STRINGS)["notcom"].format(res))
    elif stat and not res:
        return await event.edit(client.getstrings(STRINGS)["notresult"].format(res))
    await event.edit(client.getstrings(STRINGS)["result"].format(client.functions.OCRLANGS[lang], res))   
    os.remove(photo)

@client.Command(command="OcrLangs")
async def ocrlangs(event):
    await event.edit(client.STRINGS["wait"])
    text = client.getstrings(STRINGS)["langs"]
    for lang in client.functions.OCRLANGS:
        text += f"• `{lang}` - **{client.functions.OCRLANGS[lang]}**\n"
    await event.edit(text)
