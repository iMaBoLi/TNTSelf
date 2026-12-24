from TNTSelf import client
from TNTSelf import tl as types
import os
import secrets
import shlex

__NAME__ = "Convert Video"
__INFO__ = {
    "Help": "To Convert Video And Gif Formats!",
    "Commands": {
        "{CMD}ToVideo": {"Help": "To Convert VideoNote To Video", "Reply": ["VideoNote"]},
        "{CMD}ToVNote": {
            "Help": "To Convert Video To VideoNote (Cropped To A Square, First 60 Seconds)",
            "Reply": ["Video"]
        },
        "{CMD}ToGif": {
            "Help": "To Convert Video Or VideoNote Or VSticker To Gif (Silent Looping Animation)",
            "Reply": ["Video", "VideoNote", "VideoSticker"]
        },
        "{CMD}ToMP3": {"Help": "To Extract Audio As MP3 From Video, VideoNote Or Voice", "Reply": ["Video", "VideoNote", "Voice", "Music"]},
        "{CMD}ToVoice": {"Help": "To Convert Audio Or Video To A Voice Message", "Reply": ["Video", "VideoNote", "Voice", "Music"]},
        "{CMD}ToMute": {"Help": "To Remove The Sound Of A Video", "Reply": ["Video"]},
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tovideo": "**{STR} The Video Note Converted To Video!**",
    "tovnote": "**{STR} The Video Converted To Video Note!**",
    "togif": "**{STR} The Media Converted To Gif!**",
    "tomp3": "**{STR} The Media Converted To MP3!**",
    "tovoice": "**{STR} The Media Converted To Voice!**",
    "tomute": "**{STR} The Sound Was Removed From The Video!**",
    "failed": "**{STR} Convert Failed!**",
}


def remove(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


async def ffmpeg(source, output, options):
    await client.functions.runcmd(f"ffmpeg -y -loglevel error -i {shlex.quote(source)} {options} {shlex.quote(output)}")
    return os.path.exists(output) and os.path.getsize(output) > 0


async def prepare(event, expected):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(expected):
        await event.edit(reply)
        return None
    if event.reply_message.file.size > client.MAX_SIZE:
        await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        return None
    return await event.reply_message.download_media(event.client.PATH, progress_callback=event.progress(download=True))


@client.Command(command="ToVideo")
async def tovideo(event):
    videonote = await prepare(event, ["VideoNote"])
    if not videonote:
        return
    try:
        file = event.reply_message.file
        attributes = [types.DocumentAttributeVideo(duration=file.duration or 0, w=file.width or 0, h=file.height or 0,
                                                   round_message=False, supports_streaming=True)]
        await event.client.send_file(event.chat_id, videonote, caption=client.getstrings(STRINGS)["tovideo"], attributes=attributes,
                                     progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(videonote)


@client.Command(command="ToVNote")
async def tovnote(event):
    video = await prepare(event, ["Video"])
    if not video:
        return
    output = event.client.PATH + f"VNote-{secrets.token_hex(3)}.mp4"
    try:
        vf = "crop='min(iw,ih)':'min(iw,ih)',scale=384:384"
        if not await ffmpeg(video, output, f"-t 60 -vf {shlex.quote(vf)} -c:v libx264 -preset veryfast -crf 24 -c:a aac -movflags +faststart"):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        duration = min(int(event.reply_message.file.duration or 60), 60)
        attributes = [types.DocumentAttributeVideo(duration=duration, w=384, h=384, round_message=True, supports_streaming=True)]
        await event.client.send_file(event.chat_id, output, attributes=attributes, progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(video, output)


@client.Command(command="ToGif")
async def togif(event):
    video = await prepare(event, ["Video", "VideoNote", "VSticker"])
    if not video:
        return
    output = event.client.PATH + f"VideoGif-{secrets.token_hex(3)}.mp4"
    try:
        vf = "scale='min(480,iw)':-2:flags=lanczos,fps=20"
        if not await ffmpeg(video, output, f"-t 30 -an -vf {shlex.quote(vf)} -c:v libx264 -pix_fmt yuv420p -preset veryfast -crf 26 -movflags +faststart"):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        attributes = [types.DocumentAttributeAnimated()]
        await event.client.send_file(event.chat_id, output, caption=client.getstrings(STRINGS)["togif"], attributes=attributes,
                                     progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(video, output)


@client.Command(command="ToMP3")
async def tomp3(event):
    media = await prepare(event, ["Video", "VideoNote", "Voice", "Music"])
    if not media:
        return
    output = event.client.PATH + f"Audio-{secrets.token_hex(3)}.mp3"
    try:
        if not await ffmpeg(media, output, "-vn -c:a libmp3lame -q:a 2"):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        await event.client.send_file(event.chat_id, output, caption=client.getstrings(STRINGS)["tomp3"], progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(media, output)


@client.Command(command="ToVoice")
async def tovoice(event):
    media = await prepare(event, ["Video", "VideoNote", "Voice", "Music"])
    if not media:
        return
    output = event.client.PATH + f"Voice-{secrets.token_hex(3)}.ogg"
    try:
        if not await ffmpeg(media, output, "-vn -c:a libopus -b:a 48k -ar 48000"):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        duration = int(event.reply_message.file.duration or 0)
        attributes = [types.DocumentAttributeAudio(duration=duration, voice=True)]
        await event.client.send_file(event.chat_id, output, caption=client.getstrings(STRINGS)["tovoice"], attributes=attributes,
                                     voice_note=True, progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(media, output)


@client.Command(command="ToMute")
async def tomute(event):
    video = await prepare(event, ["Video"])
    if not video:
        return
    output = event.client.PATH + f"Mute-{secrets.token_hex(3)}.mp4"
    try:
        if not await ffmpeg(video, output, "-an -c:v copy"):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        file = event.reply_message.file
        attributes = [types.DocumentAttributeVideo(duration=int(file.duration or 0), w=file.width or 0, h=file.height or 0, supports_streaming=True)]
        await event.client.send_file(event.chat_id, output, caption=client.getstrings(STRINGS)["tomute"], attributes=attributes,
                                     progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(video, output)
