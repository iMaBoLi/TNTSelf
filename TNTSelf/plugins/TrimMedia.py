from TNTSelf import client
from TNTSelf import tl as types
import os
import re
import secrets
import shlex

__NAME__ = "Trim Video"
__INFO__ = {
    "Help": "To Trim Your Videos!",
    "Commands": {
        "{CMD}VTrim <Start>-<End>": {
            "Help": "To Trim Video (fast, seconds). An empty End means until the end.",
            "Input": {"<Start>": "Start Second", "<End>": "End Second"},
            "Reply": ["Video"]
        },
        "{CMD}VTrimAt <Start>-<End>": {
            "Help": "To Trim Video Exactly (re-encodes) With Clock Times",
            "Input": {"<Start>": "Start Like 90, 1:30 Or 0:01:30", "<End>": "End Time"},
            "Reply": ["Video"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

__NAME__ = "Trim Audio"
__INFO__ = {
    "Help": "To Trim Your Musics!",
    "Commands": {
        "{CMD}ATrim <Start>-<End>": {
            "Help": "To Trim Music (seconds). An empty End means until the end.",
            "Input": {"<Start>": "Start Second", "<End>": "End Second"},
            "Reply": ["Music"],
        },
        "{CMD}ATrimAt <Start>-<End>": {
            "Help": "To Trim Music With Clock Times",
            "Input": {"<Start>": "Start Like 90, 1:30 Or 0:01:30", "<End>": "End Time"},
            "Reply": ["Music"],
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "trvid": "**{STR} Triming Video From** ( `{}` ) **To** ( `{}` ) **...**",
    "trdvid": "**{STR} The Video Was Trimed From** ( `{}` ) **To** ( `{}` )",
    "traud": "**{STR} Triming Audio From** ( `{}` ) **To** ( `{}` ) **...**",
    "trdaud": "**{STR} The Audio Was Trimed From** ( `{}` ) **To** ( `{}` )",
    "badrange": "**{STR} Invalid Range!** The start must be before the end and inside the media.",
    "badtime": "**{STR} Invalid Time!** Use seconds, `1:30` or `0:01:30`.",
    "failed": "**{STR} Trimming Failed!**",
    "noduration": "**{STR} The Media Has No Duration!**",
}


def parse_time(text):
    text = str(text).strip()
    if not re.fullmatch(r"\d+(?::\d{1,2}){0,2}", text):
        return None
    seconds = 0
    for part in text.split(":"):
        seconds = seconds * 60 + int(part)
    return seconds


def fmt(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def normalize(start, end, duration):
    """Clamp the range into the media. Returns (start, end) or None if unusable."""
    end = duration if end in (None, "") or end > duration else end
    if start >= end or start >= duration:
        return None
    return int(start), int(end)


def remove(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


async def run_ffmpeg(args):
    await client.functions.runcmd("ffmpeg -y -loglevel error " + args)


def exists(path):
    return os.path.exists(path) and os.path.getsize(path) > 0


async def trim_video(event, start_text, end_text, clock):
    if reply := event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    start, end = parse_time(start_text or "0"), (parse_time(end_text) if end_text else None)
    if start is None or (end_text and end is None):
        return await event.edit(client.getstrings(STRINGS)["badtime"])
    duration = event.reply_message.file.duration
    if not duration:
        return await event.edit(client.getstrings(STRINGS)["noduration"])
    rng = normalize(start, end, int(duration))
    if not rng:
        return await event.edit(client.getstrings(STRINGS)["badrange"])
    start, end = rng
    token = secrets.token_hex(nbytes=5)
    file = event.client.PATH + f"TrimedVideo-{token}.mp4"
    newfile = event.client.PATH + f"TrimedVideo-{token}-{start}-{end}.mp4"
    thumb = None
    try:
        file = await event.reply_message.download_media(file, progress_callback=event.progress(download=True))
        await event.edit(client.getstrings(STRINGS)["trvid"].format(fmt(start), fmt(end)))
        source, span = shlex.quote(file), f"-ss {start} -to {end}"
        if not clock:
            await run_ffmpeg(f"-ss {start} -to {end} -i {source} -codec copy -map 0 -avoid_negative_ts make_zero {shlex.quote(newfile)}")
        if clock or not exists(newfile):
            remove(newfile)
            await run_ffmpeg(f"-i {source} {span} -c:v libx264 -preset veryfast -crf 23 -c:a aac -movflags +faststart {shlex.quote(newfile)}")
        if not exists(newfile):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        thumbs = getattr(event.reply_message.video, "thumbs", None)
        thumb = await event.client.download_media(thumbs[0].file_id, event.client.PATH) if thumbs else None
        attributes = [types.DocumentAttributeVideo(duration=int(end - start), w=event.reply_message.file.width or 0,
                                                   h=event.reply_message.file.height or 0, supports_streaming=True)]
        await event.client.send_file(event.chat_id, newfile, thumb=thumb, attributes=attributes,
                                     caption=client.getstrings(STRINGS)["trdvid"].format(fmt(start), fmt(end)),
                                     progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(file, newfile, thumb)


async def trim_audio(event, start_text, end_text, clock):
    if reply := event.checkReply(["Music"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    start, end = parse_time(start_text or "0"), (parse_time(end_text) if end_text else None)
    if start is None or (end_text and end is None):
        return await event.edit(client.getstrings(STRINGS)["badtime"])
    duration = event.reply_message.file.duration
    if not duration:
        return await event.edit(client.getstrings(STRINGS)["noduration"])
    rng = normalize(start, end, int(duration))
    if not rng:
        return await event.edit(client.getstrings(STRINGS)["badrange"])
    start, end = rng
    token = secrets.token_hex(nbytes=5)
    ext = os.path.splitext(event.reply_message.file.name or "")[1] or ".mp3"
    file = event.client.PATH + f"TrimedAudio-{token}{ext}"
    newfile = event.client.PATH + f"TrimedAudio-{token}-{start}-{end}.mp3"
    try:
        file = await event.reply_message.download_media(file, progress_callback=event.progress(download=True))
        await event.edit(client.getstrings(STRINGS)["traud"].format(fmt(start), fmt(end)))
        await run_ffmpeg(f"-i {shlex.quote(file)} -ss {start} -to {end} -vn -c:a libmp3lame -q:a 2 {shlex.quote(newfile)}")
        if not exists(newfile):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        old = event.reply_message.file
        attributes = [types.DocumentAttributeAudio(duration=int(end - start), voice=False,
                                                   title=getattr(old, "title", None), performer=getattr(old, "performer", None))]
        await event.client.send_file(event.chat_id, newfile, attributes=attributes,
                                     caption=client.getstrings(STRINGS)["trdaud"].format(fmt(start), fmt(end)),
                                     progress_callback=event.progress(upload=True))
        await event.delete()
    finally:
        remove(file, newfile)


@client.Command(command="VTrim (\\d*)\\-(\\d*)")
async def trimvideo(event):
    await event.edit(client.STRINGS["wait"])
    await trim_video(event, event.pattern_match.group(1), event.pattern_match.group(2), False)


@client.Command(command="VTrimAt ([\\d:]+)\\-([\\d:]*)")
async def trimvideoat(event):
    await event.edit(client.STRINGS["wait"])
    await trim_video(event, event.pattern_match.group(1), event.pattern_match.group(2), True)


@client.Command(command="ATrim (\\d*)\\-(\\d*)")
async def trimaudio(event):
    await event.edit(client.STRINGS["wait"])
    await trim_audio(event, event.pattern_match.group(1), event.pattern_match.group(2), False)


@client.Command(command="ATrimAt ([\\d:]+)\\-([\\d:]*)")
async def trimaudioat(event):
    await event.edit(client.STRINGS["wait"])
    await trim_audio(event, event.pattern_match.group(1), event.pattern_match.group(2), True)
