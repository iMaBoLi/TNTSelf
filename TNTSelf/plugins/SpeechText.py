import asyncio
from TNTSelf import client
from speechmatics.models import ConnectionSettings
from speechmatics.batch_client import BatchClient
from httpx import HTTPStatusError
import os

__NAME__ = "SpeechText"
__INFO__ = {
    "Help": "To Convert Your Voice And Speech To Text!",
    "Commands": {
        "{CMD}SetSpeechKey <Key>": {
            "Help": "To Setting Speech Text Key",
            "Input": {
                "<Key>": "Speec Text Key"
            }
        },
        "{CMD}SSpeech <Lang>": {
            "Help": "To Convert To Text",
            "Input": {
                "<Lang>": "Text Language"
            },
            "Reply": [
                "Music",
                "Voice"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The Speech Text ApiKey** ( `{}` ) **Has Been Saved!**",
    "notapi": "**{STR} The Speech Text ApiKey Is Not Saved!**",
    "converting": "**{STR} Converting Your Speech To Text With Language** ( `{}` ) **...**",
    "invkey": "**{STR} The Speech Text ApiKey Is Invalid!**",
    "errortext": "**{STR} The Convert Is Not Completed!**\n\n**{STR} Error:** ( `{}` )",
    "errorlang": "**{STR} The Language** ( `{}` ) **Is Not Available!**",
    "speechtext": "**{STR} The Speech Converted To Text!**\n\n**{STR} Language:** ( `{}` )\n**{STR} Results:**\n\n`{}`",
}

@client.Command(command="SetSpeechKey (.*)")
async def setspeechkey(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("SPEECH_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="SSpeech (.*)", limitCmd=120)
async def speechtext(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(speechtotext(event))
    
async def speechtotext(event):
    lang = str(event.pattern_match.group(1))
    if reply:= event.checkReply(["Music", "Voice", "Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    apikey = event.client.DB.get_key("SPEECH_APIKEY") or ""
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notapi"])
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["converting"].format(lang))
    settings = ConnectionSettings(url="https://asr.api.speechmatics.com/v2", auth_token=apikey)
    config = {
        "type": "transcription",
        "transcription_config": {
            "language": lang.lower(),
        },
    }
    def transcribe():
        with BatchClient(settings) as bclient:
            jobid = bclient.submit_job(audio=file, transcription_config=config)
            return bclient.wait_for_completion(jobid, transcription_format="txt")

    try:
        transcript = await asyncio.to_thread(transcribe)
    except HTTPStatusError as error:
        if error.response.status_code == 401:
            return await event.edit(client.getstrings(STRINGS)["invkey"])
        elif error.response.status_code == 400:
            return await event.edit(client.getstrings(STRINGS)["errortext"].format(error.response.json()['detail']))
        return await event.edit(client.getstrings(STRINGS)["errortext"].format(str(error)))
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["errortext"].format(str(error)))
    finally:
        if os.path.exists(file):
            os.remove(file)
    await event.edit(client.getstrings(STRINGS)["speechtext"].format(lang, transcript[:3500]))
