from TNTSelf import client
from telethon import types
from moviepy.editor import VideoFileClip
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
    event.client.loop.create_task(converttoaudio(event))

async def converttoaudio(event):
    callback = event.progress(download=True)
    vduration = 0
    if hasattr(event.reply_message.file, "duration"):
        vduration = int(event.reply_message.file.duration)
    video = await event.client.fast.download(event.reply_message, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["exing"])
    audiofile = event.client.PATH + "ExtractAudio.mp3"
    clip = VideoFileClip(video)
    clip.audio.write_audiofile(audiofile)
    clip.close()
    if not os.path.exists(audiofile):
        return await event.edit(client.getstrings(STRINGS)["notaudio"])
    voicefile = event.client.PATH + "ExtractAudio.ogg"
    os.rename(audiofile, voicefile)
    attributes = [types.DocumentAttributeAudio(duration=vduration, voice=True)]
    caption = client.getstrings(STRINGS)["exaudio"]
    callback = event.progress(upload=True)
    uploadfile = await event.client.fast.upload(voicefile, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, caption=caption, attributes=attributes)        
    os.remove(video)
    os.remove(voicefile)
    await event.delete()
