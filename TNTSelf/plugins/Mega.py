from TNTSelf import client
from mega import Mega
import os

__NAME__ = "Mega"
__INFO__ = {
    "Help": "To Download And Upload Files In Mega.nz Site!",
    "Commands": {
        "{CMD}SetMega <Email>:<Password>": {
            "Help": "To Setting Mega Account",
            "Input": {
                "<Email>": "Email Of Account",
                "<Password>": "Password Of Account",
            }
        },
        "{CMD}DLMega <Link>": {
            "Help": "To Download Mega Files",
            "Input": {
                "<Link>": "Link Of Mega File"
            }
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "logincom": "**{STR} The Mega Account Details Has Been Saved!**\n\n**{STR} Email:** ( `{}` )\n**{STR} Password:** ( `{}` )",
    "loginerror": "**{STR} The Mega Account Is Not Valid!**\n**Error:** ( `{}` )",
    "notsave": "**{STR} The Ocr ApiKey Is Not Saved!**",
    "notlang": "**{STR} The Entered Language Is Not Found!**",
    "notcom": "**{STR} The Extract Text Not Completed!**\n**Error:** ( `{}` )",
    "notresult": "**{STR} The Extract Text Completed And Not Text Finded!**",
    "result": "**{STR} The Extract Text Completed!**\n**Language:** ( `{}` )\n\n**Result:** ( `{}` )",
    "langs": "**{STR} The Available OcrApi Languages:**\n\n"
}

MEGAACCS = {}

@client.Command(command=r"SetMega (.*)\:(.*)")
async def setmegaacc(event):
    await event.edit(client.STRINGS["wait"])
    email = event.pattern_match.group(1)
    password = event.pattern_match.group(2)
    mega = Mega()
    try:
        megaacc = mega.login(email, password)
        MEGAACCS[event.sender_id] = megaacc
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["loginerror"].format(error))
    event.client.DB.set_key("MEGA_ACCOUNT", {"email": email, "password": password})
    await event.edit(client.getstrings(STRINGS)["logincom"].format(email, password))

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
