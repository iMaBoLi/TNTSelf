from TNTSelf import client
from telethon import types
import subprocess
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3
import os
import time
import secrets

__NAME__ = "Edit Duration"
__INFO__ = {
    "Help": "To Edit Duration Of Music And Videos!",
    "Commands": {
        "{CMD}SDuration <Time>": {
            "Help": "To Set Duration",
            "Input": {
                "<Time>": "Duration Time"
            },
            "Reply": [
                "Video",
                "Music",
                "Voice"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

__NAME__ = "Music Info"
__INFO__ = {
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
}
client.HELP.update({__NAME__: __INFO__})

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

    title = event.pattern_match.group(1).strip()
    performer = event.pattern_match.group(2).strip()

    if reply := event.checkReply(["Music", "Voice"]):
        return await event.edit(reply)

    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(
            client.STRINGS["LargeSize"].format(
                client.functions.convert_bytes(client.MAX_SIZE)
            )
        )

    token = secrets.token_hex(8)

    audio_file = event.client.PATH + f"MusicInfo-{token}.mp3"
    output_file = event.client.PATH + f"Edited-{token}.mp3"

    callback = event.progress(download=True)

    audio = await event.reply_message.download_media(
        audio_file,
        progress_callback=callback
    )

    thumb = None

    try:

        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            audio,

            "-map",
            "0:a",

            "-c:a",
            "copy",

            "-id3v2_version",
            "3",

            "-metadata",
            f"title={title}",

            "-metadata",
            f"artist={performer}",

            output_file
        ]


        # اضافه کردن کاور موزیک
        if hasattr(event.reply_message.document, "thumbs") and event.reply_message.document.thumbs:

            thumb = await event.reply_message.download_media(
                thumb=-1
            )

            ffmpeg_cmd = [
                "ffmpeg",
                "-y",

                "-i",
                audio,

                "-i",
                thumb,

                "-map",
                "0:a",

                "-map",
                "1:v",

                "-c:a",
                "copy",

                "-c:v",
                "mjpeg",

                "-id3v2_version",
                "3",

                "-metadata",
                f"title={title}",

                "-metadata",
                f"artist={performer}",

                "-metadata:s:v",
                "title=Album cover",

                "-metadata:s:v",
                "comment=Cover (front)",

                output_file
            ]


        result = subprocess.run(
            ffmpeg_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )


        if result.returncode != 0:
            return await event.edit(
                f"FFMPEG ERROR:\n{result.stderr.decode()[-1000:]}"
            )


        if not os.path.exists(output_file):
            return await event.edit("Failed To Create File!")


        # نوع فایل
        is_voice = event.reply_message.mediatype() == "Voice"


        attributes = [
            types.DocumentAttributeAudio(
                duration=event.reply_message.file.duration,
                voice=is_voice,
                title=title,
                performer=performer
            )
        ]


        caption = client.getstrings(STRINGS)["settilper"].format(
            title,
            performer
        )


        callback = event.progress(upload=True)

        upfile = await event.client.upload_file(
            output_file,
            progress_callback=callback
        )


        await event.client.send_file(
            event.chat_id,
            upfile,
            caption=caption,
            thumb=thumb,
            attributes=attributes
        )


    finally:

        for f in [audio_file, output_file, thumb]:
            if f and os.path.exists(f):
                os.remove(f)

        await event.delete()