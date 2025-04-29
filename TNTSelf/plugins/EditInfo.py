from TNTSelf import client
from telethon import types
import subprocess
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3
import os
import time
import secrets

__INFO__ = {
    "Category": "Usage",
    "Name": "Edit Duration",
    "Info": {
        "Help": "To Edit Duration Of Music And Videos!",
        "Commands": {
            "{CMD}SDuration <Time>": {
                "Help": "To Set Duration",
                "Input": {
                    "<Time>": "Duration Time",
                },
                "Reply": ["Video", "Music", "Voice"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)
__INFO__ = {
    "Category": "Usage",
    "Name": "Music Info",
    "Info": {
        "Help": "To Edit Title And Performer For Music!",
        "Commands": {
            "{CMD}SMInfo <Title>:<Name>": {
                "Help": "To Edit Info",
                "Input": {
                    "<Title>": "Title For Music",
                    "<Name>": "Name Of Performer",
                },
                "Reply": ["Music", "Voice"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "audioduration": "**{STR} The Duration Of This Audio Was Changed To** ( `{}` )",
    "videoduration": "**{STR} The Duration Of This Video Was Changed To** ( `{}` )",
    "settilper": "**{STR} The Title And Performer Of This Audio Was Changed To** ( `{}` ) **And** ( `{}` )"
}

@client.Command(command="SDuration (\\d*)")
async def setduration(event):
    await event.edit(client.STRINGS["wait"])
    dur = int(event.pattern_match.group(1))
    if dur > 2147483647: dur = 2147483647
    if reply:= event.checkReply(["Video", "Music", "Voice"]):
        return await event.edit(reply)
    mtype = event.reply_message.mediatype()
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    callback = event.progress(download=True)
    file = await event.client.fast.download(event.reply_message, progress_callback=callback)
    if mtype == "Music":
        attributes = [types.DocumentAttributeAudio(duration=dur, voice=False, title=event.reply_message.file.title, performer=event.reply_message.file.performer)] 
    elif mtype == "Voice":
        attributes = [types.DocumentAttributeAudio(duration=dur, voice=True)] 
    elif mtype == "Video":
        attributes = [types.DocumentAttributeVideo(duration=dur, w=event.reply_message.file.width, h=event.reply_message.file.height)]
    caption = client.getstrings(STRINGS)["audioduration"] if mtype in ["Music", "Voice"] else client.getstrings(STRINGS)["videoduration"]
    caption = caption.format(client.functions.convert_time(dur))
    callback = event.progress(upload=True)
    upfile = await event.client.fast.upload(file, progress_callback=callback)
    await event.client.send_file(event.chat_id, upfile, caption=caption, attributes=attributes)        
    os.remove(file)
    await event.delete()

@client.Command(command="SMInfo (.*)\\:(.*)")
async def editaudio(event):
    
    await event.edit(client.STRINGS["wait"])
    
    title = str(event.pattern_match.group(1))
    performer = str(event.pattern_match.group(2))
    
    if reply:= event.checkReply(["Music", "Voice"]):
        return await event.edit(reply)
        
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        
    callback = event.progress(download=True)
    token = secrets.token_hex(nbytes=8)
    file = event.client.PATH + f"MusicInfo-{token}.mp3"
    audio = await event.reply_message.download_media(file, progress_callback=callback)
    
    try:
        meta = MP3(audio, ID3=EasyID3)
        metadata = dict(meta)
    except Exception:
        metadata = {}

    newfile = event.client.PATH + "Edited-" + os.path.basename(audio)

    ffmpeg_cmd = [
        "ffmpeg", "-i", audio,
        "-map", "0:a", "-c", "copy", "-id3v2_version", "3",
        "-metadata", f"title={title}",
        "-metadata", f"artist={performer}",
    ]

    for key, values in metadata.items():
        if key not in ["title", "artist"]:
            for value in values:
                ffmpeg_cmd += ["-metadata", f"{key}={value}"]

    thumb = None
    if event.reply_message.document.thumbs:
        thumb = await event.reply_message.download_media(thumb=-1)
        ffmpeg_cmd += ["-i", thumb, "-map", "1", "-metadata:s:v", "title=Album cover", "-metadata:s:v", "comment=Cover (front)"]

    ffmpeg_cmd.append(newfile)
    subprocess.run(ffmpeg_cmd)

    attributes = [types.DocumentAttributeAudio(duration=event.reply_message.file.duration, voice=False, title=title, performer=performer)] 

    caption = client.getstrings(STRINGS)["settilper"].format(performer, title)
    
    callback = event.progress(upload=True)
    upfile = await event.client.upload_file(newfile, progress_callback=callback)

    await event.client.send_file(event.chat_id, upfile, caption=caption, thumb=thumb, attributes=attributes)  
    
    os.remove(audio)
    os.remove(newfile)
    if thumb:
        os.remove(thumb)
        
    await event.delete()