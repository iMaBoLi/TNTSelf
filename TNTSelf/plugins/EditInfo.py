import asyncio
from TNTSelf import client
from TNTSelf import tl as types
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
    "notedited": "**{STR} The Title And Performer Of This Audio Was Not Edited!**",
    "settilper": "**{STR} The Title And Performer Of This Audio Was Changed To** ( `{}` ) **And** ( `{}` )"
}

@client.Command(command="SDuration (\\d*)")
async def setduration(event):

    await event.edit(client.STRINGS["wait"])

    dur = int(event.pattern_match.group(1))

    if dur > 2147483647:
        dur = 2147483647


    if reply := event.checkReply(["Video", "Music", "Voice"]):
        return await event.edit(reply)


    mtype = event.reply_message.mediatype()


    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(
            client.STRINGS["LargeSize"].format(
                client.functions.convert_bytes(client.MAX_SIZE)
            )
        )


    token = secrets.token_hex(8)

    input_file = event.client.PATH + f"Duration-{token}"

    callback = event.progress(download=True)

    file = await event.reply_message.download_media(
        input_file,
        progress_callback=callback
    )


    output_file = event.client.PATH + f"DurationEdited-{token}"


    if mtype in ["Music", "Voice"]:

        output_file += ".mp3"


        ffmpeg_cmd = [
            "ffmpeg",
            "-y",

            "-i",
            file,

            "-t",
            str(dur),

            "-map",
            "0:a:0",

            "-codec:a",
            "libmp3lame",

            "-b:a",
            "320k",

            output_file
        ]


        attributes = [
            types.DocumentAttributeAudio(
                duration=dur,
                voice=(mtype == "Voice"),
                title=getattr(event.reply_message.file, "title", None),
                performer=getattr(event.reply_message.file, "performer", None)
            )
        ]


    elif mtype == "Video":

        output_file += ".mp4"


        ffmpeg_cmd = [
            "ffmpeg",
            "-y",

            "-i",
            file,

            "-t",
            str(dur),

            "-map",
            "0:v:0",

            "-map",
            "0:a:0?",

            "-c:v",
            "libx264",

            "-preset",
            "fast",

            "-crf",
            "23",

            "-c:a",
            "aac",

            "-b:a",
            "128k",

            "-movflags",
            "+faststart",

            output_file
        ]


        attributes = [
            types.DocumentAttributeVideo(
                duration=dur,
                w=event.reply_message.file.width,
                h=event.reply_message.file.height,
                supports_streaming=True
            )
        ]


    result = await asyncio.to_thread(
        subprocess.run,
        ffmpeg_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )


    if result.returncode != 0 or not os.path.exists(output_file):

        return await event.edit(
            f"**֍ FFMPEG ERROR:**\n{result.stderr.decode(errors='ignore')[-2000:]}"
        )


    callback = event.progress(upload=True)


    if mtype in ["Music", "Voice"]:

        caption = client.getstrings(STRINGS)["audioduration"].format(
            client.functions.convert_time(dur)
        )

    else:

        caption = client.getstrings(STRINGS)["videoduration"].format(
            client.functions.convert_time(dur)
        )


    await event.client.send_file(
        event.chat_id,
        output_file,
        caption=caption,
        attributes=attributes,
        progress_callback=callback
    )


    for f in [file, output_file]:

        if os.path.exists(f):
            os.remove(f)


    await event.delete()

@client.Command(command="SMInfo (.*)\\:(.*)")
async def editaudio(event):
    await event.edit(client.STRINGS["wait"])
    title = event.pattern_match.group(1).strip()
    performer = event.pattern_match.group(2).strip()
    if reply := event.checkReply(["Music", "Voice"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(8)
    audio_file = event.client.PATH + f"MusicInfo-{token}"
    output_file = event.client.PATH + f"Edited-{token}.mp3"
    callback = event.progress(download=True)
    audio = await event.reply_message.download_media(audio_file, progress_callback=callback)
    thumb = None
    media = event.reply_message.audio or event.reply_message.voice or event.reply_message.document
    thumbs = getattr(media, "thumbs", None)
    if thumbs:
        thumb = await event.client.download_media(thumbs[0].file_id, event.client.PATH)
    if thumb is None:
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            audio,
            "-map",
            "0:a:0",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "320k",
            "-id3v2_version",
            "3",
            "-metadata",
            f"title={title}",
            "-metadata",
            f"artist={performer}",
            output_file
        ]
    else:
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            audio,
            "-i",
            thumb,
            "-map",
            "0:a:0",
            "-map",
            "1:v:0",
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "320k",
            "-codec:v",
            "mjpeg",
            "-disposition:v",
            "attached_pic",
            "-id3v2_version",
            "3",
            "-metadata",
            f"title={title}",
            "-metadata",
            f"artist={performer}",
            output_file
        ]
    result = await asyncio.to_thread(subprocess.run, ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0 or not os.path.exists(output_file):
        return await event.edit(client.getstrings(STRINGS)["notedited"])
    attributes = [types.DocumentAttributeAudio(duration=event.reply_message.file.duration, voice=False, title=title, performer=performer)]
    caption = client.getstrings(STRINGS)["settilper"].format(title, performer)
    callback = event.progress(upload=True)
    await event.client.send_file(event.chat_id, output_file, caption=caption, thumb=thumb, attributes=attributes,
                                 progress_callback=callback)
    for f in [audio, output_file, thumb]:
        if f and os.path.exists(f):
            os.remove(f)
    await event.delete()