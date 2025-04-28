from TNTSelf import client
from telethon import types
import secrets
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Extract Audio",
    "Info": {
        "Help": "To Extraxt Audio From Video!",
        "Commands": {
            "{CMD}ExAudio": {
                "Help": "To Exctract Audio",
                "Reply": ["Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "exing": "**{STR} Extracting Audio From Video ...**",
    "notaudio": "**{STR} The Video Is Haven't Audio To Extract!**",
    "exaudio": "**{STR} The Audio Was Extracted From Video!**"
}

@client.Command(command="ExAudio")
async def exaudio(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(nbytes=5)
    filename = event.client.PATH + f"ExAudio-{token}.mp4"
    callback = event.progress(download=True)
    video = await event.reply_message.download_media(filename, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["exing"])
    audio = event.client.PATH + f"ExedAudio-{token}.mp3"
    CMD = f'{client.FFMPEG} -i {video} -q:a 0 -map a {audio}'
    await client.functions.runcmd(CMD)
    if not os.path.exists(audio):
        os.remove(video)
        return await event.edit(client.getstrings(STRINGS)["notaudio"])
    duration = int((event.reply_message.file.duration or 0))
    attributes = [types.DocumentAttributeAudio(duration=duration, voice=True)]
    caption = client.getstrings(STRINGS)["exaudio"]
    callback = event.progress(upload=True)
    uploadfile = await event.client.upload_file(audio, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, caption=caption, attributes=attributes)        
    os.remove(video)
    os.remove(audio)
    await event.delete()
