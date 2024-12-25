from TNTSelf import client
from speechmatics.models import ConnectionSettings
from speechmatics.batch_client import BatchClient
from httpx import HTTPStatusError

__INFO__ = {
    "Category": "Tools",
    "Name": "SpeechText",
    "Info": {
        "Help": "To Convert Your Voice And Speech To Text!",
        "Commands": {
            "{CMD}SSpeech <Lang>": {
                "Help": "To Convert To Text",
                "Input": {
                    "<Lang>": "Text Language",
                },
                "Reply": ["Music", "Voice"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setapi": "**{STR} The Speech Text ApiKey** ( `{}` ) **Has Been Saved!**",
    "notapi": "**{STR} The Speech Text ApiKey Is Not Saved!**",
    "converting": "**{STR} Converting Your Speech To Text With Language** ( `{}` ) **...**",
    "errortext": "**{STR} The Convert Is Not Completed!**\n\n**{STR} Error:** ( `{}` )",
    "errorlang": "**{STR} The Language** ( `{}` ) **Is Not Available!**",
    "speechtext": "**{STR} The Speech Converted To Text!**\n\n**{STR} Language:** ( `{}` )\n**{STR} Results:** ( `{}` )",
}

@client.Command(command="SetSpeechKey (.*)")
async def setspeechkey(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("SPEECH_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="SSpeech (.*)")
async def speechtext(event):
    await event.edit(client.STRINGS["wait"])
    apikey = event.client.DB.get_key("SPEECH_APIKEY") or ""
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notapi"])
    event.client.loop.create_task(speechtotext(event, apikey))
    
async def speechtotext(event, apikey):
    lang = str(event.pattern_match.group(1))
    if reply:= event.checkReply(["Music", "Voice"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    callback = event.progress(download=True)
    file = await event.client.fast.download(event.reply_message, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["converting"].format(lang))
    settings = ConnectionSettings(url="https://asr.api.speechmatics.com/v2", auth_token=apikey)
    config = {
        "type": "transcription",
        "transcription_config": {
            "language": lang.lower(),
        },
    }
    with BatchClient(settings) as bclient:
        try:
            jobid = bclient.submit_job(audio=file, transcription_config=config)
            transcript = bclient.wait_for_completion(jobid, transcription_format="txt")
        except Exception as error:
            if "400 Bad Request" in error:
                return await event.edit(client.getstrings(STRINGS)["errorlang"].format(lang))
            return await event.edit(client.getstrings(STRINGS)["errortext"].format(error))
    await event.edit(client.getstrings(STRINGS)["speechtext"].format(lang, transcript))