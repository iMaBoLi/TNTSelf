from TNTSelf import client
import os
import re
import secrets
import shlex

__NAME__ = "Video Shot"
__INFO__ = {
    "Help": "To Take Screen Shot From Your Videos!",
    "Commands": {
        "{CMD}VShot <Time>": {
            "Help": "To Take Shot From Time (Seconds). Without A Value The Middle Of The Video Is Used.",
            "Input": {"<Time>": "Second For Take"},
            "Reply": ["Video"]
        },
        "{CMD}VShotAt <Time>": {
            "Help": "To Take Shot From A Clock Time",
            "Input": {"<Time>": "Time Like 75, 1:15 Or 0:01:15"},
            "Reply": ["Video"]
        },
        "{CMD}VShot -<Count>": {
            "Help": "To Take Multi Shots Spread Over The Whole Video (Max 30)",
            "Input": {"<Count>": "Count Of Shots"},
            "Reply": ["Video"]
        },
        "{CMD}VGrid <Count>": {
            "Help": "To Make One Contact Sheet Image From Many Frames",
            "Input": {"<Count>": "Frames Count 4-36 (Default 9)"},
            "Reply": ["Video"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notduration": "**{STR} The Video Is Not Have Duration!**",
    "failed": "**{STR} Could Not Take A Shot From This Video!**",
    "badtime": "**{STR} Invalid Time!** Use Seconds, `1:15` Or `0:01:15`.",
    "taking": "**{STR} Taking** ( `{}` ) **Screen Shot From Your Video ...**",
    "sending": "**{STR} Sending** ( `{}` ) **Screen Shots ...**",
    "sended": "**{STR} The Screen Shots From Your Video!**",
    "takingdur": "**{STR} Taking Screen Shot From Duration** ( `{}` ) **Of Your Video ...**",
    "takeddur": "**{STR} The Screen Shot From Your Video!** ( `{}` )",
    "grid": "**{STR} The Contact Sheet Of** ( `{}` ) **Frames!**",
}

MAX_SHOTS = 30


def parse_time(text):
    """Turn `90`, `1:30` or `1:02:03` into seconds. Returns None when invalid."""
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


async def save_frame_ffmpeg(input_path, output_path, time_sec):
    cmd = f"ffmpeg -y -ss {int(time_sec)} -i {shlex.quote(input_path)} -frames:v 1 -q:v 2 {shlex.quote(output_path)}"
    await client.functions.runcmd(cmd)
    return os.path.exists(output_path) and os.path.getsize(output_path) > 0


def remove(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


async def prepare(event):
    """Validate the replied video and download it. Returns (file, duration) or (None, error)."""
    if reply := event.checkReply(["Video"]):
        return None, reply
    if event.reply_message.file.size > client.MAX_SIZE:
        return None, client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE))
    duration = event.reply_message.file.duration or 0
    if not duration:
        return None, client.getstrings(STRINGS)["notduration"]
    token = secrets.token_hex(nbytes=8)
    file = event.client.PATH + f"Video-{token}.mp4"
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(file, progress_callback=callback)
    return file, int(duration)


async def single_shot(event, second):
    file, duration = await prepare(event)
    if not file:
        return await event.edit(duration)
    outfile = event.client.PATH + f"VShot-{secrets.token_hex(4)}.jpg"
    try:
        second = min(int(second), max(duration - 1, 0))
        await event.edit(client.getstrings(STRINGS)["takingdur"].format(fmt(second)))
        if not await save_frame_ffmpeg(file, outfile, second):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        await event.client.send_file(event.chat_id, outfile, caption=client.getstrings(STRINGS)["takeddur"].format(fmt(second)))
        await event.delete()
    finally:
        remove(file, outfile)


@client.Command(command=r"VShot ((\-)?\d*)", limitCmd=300)
async def videoshot(event):
    await event.edit(client.STRINGS["wait"])
    data = event.pattern_match.group(1)
    if not str(data).startswith("-"):
        if data == "":
            if reply := event.checkReply(["Video"]):
                return await event.edit(reply)
            data = (event.reply_message.file.duration or 0) // 2
        return await single_shot(event, int(data))
    count = max(1, min(int(data[1:] or 0), MAX_SHOTS))
    file, duration = await prepare(event)
    if not file:
        return await event.edit(duration)
    token = secrets.token_hex(nbytes=4)
    files = []
    try:
        count = min(count, max(duration - 1, 1))
        await event.edit(client.getstrings(STRINGS)["taking"].format(count))
        step = duration / count
        for index in range(count):
            frame = round(step * index + step / 2) if count > 1 else duration // 2
            outfile = event.client.PATH + f"VShot-{token}-{index}.jpg"
            if await save_frame_ffmpeg(file, outfile, min(frame, duration - 1)):
                files.append(outfile)
        if not files:
            return await event.edit(client.getstrings(STRINGS)["failed"])
        await event.edit(client.getstrings(STRINGS)["sending"].format(len(files)))
        for shots in client.functions.chunks(files, 10):
            await event.client.send_file(event.chat_id, shots, caption=client.getstrings(STRINGS)["sended"])
        await event.delete()
    finally:
        remove(file, *files)


@client.Command(command=r"VShotAt ([\d:]+)", limitCmd=300)
async def videoshotat(event):
    await event.edit(client.STRINGS["wait"])
    second = parse_time(event.pattern_match.group(1))
    if second is None:
        return await event.edit(client.getstrings(STRINGS)["badtime"])
    await single_shot(event, second)


@client.Command(command=r"VGrid ?(\d*)", limitCmd=300)
async def videogrid(event):
    await event.edit(client.STRINGS["wait"])
    count = int(event.pattern_match.group(1) or 9)
    count = max(4, min(count, 36))
    file, duration = await prepare(event)
    if not file:
        return await event.edit(duration)
    outfile = event.client.PATH + f"VGrid-{secrets.token_hex(4)}.jpg"
    try:
        cols = 3 if count <= 12 else 4 if count <= 20 else 6
        rows = -(-count // cols)
        fps = count / max(duration, 1)
        cmd = (f"ffmpeg -y -i {shlex.quote(file)} -vf "
               f"{shlex.quote(f'fps={fps:.6f},scale=320:-1,tile={cols}x{rows}')} -frames:v 1 -q:v 3 {shlex.quote(outfile)}")
        await client.functions.runcmd(cmd)
        if not os.path.exists(outfile):
            return await event.edit(client.getstrings(STRINGS)["failed"])
        await event.client.send_file(event.chat_id, outfile, caption=client.getstrings(STRINGS)["grid"].format(count))
        await event.delete()
    finally:
        remove(file, outfile)
