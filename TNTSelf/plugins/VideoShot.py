from TNTSelf import client
from telethon import functions, types
import os
import secrets

__INFO__ = {
    "Category": "Usage",
    "Name": "Video Shot",
    "Info": {
        "Help": "To Take Screen Shot From Your Videos!",
        "Commands": {
            "{CMD}VShot <Time>": {
                "Help": "To Take Shot From Time",
                "Input": {
                    "<Time>": "Time For Take",
                },
                "Reply": ["Video"],
            },
            "{CMD}VShot -<Count>": {
                "Help": "To Take Multi Shots",
                "Input": {
                    "<Count>": "Count Of Shots",
                },
                "Reply": ["Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notduration": "**{STR} The Video Is Not Have Duration!**",
    "notsupport": "**{STR} The Video Type Is Not Supported!**",
    "convertvideo": "**{STR} Download Video Completed!**\n\n`{STR} Converting ...`",
    "taking": "**{STR} Taking** ( `{}` ) **Screen Shot From Your Video ...**",
    "taked": "**{STR} Taked** ( `{}` ) **Screen Shot From Your Video ...**",
    "sending": "**{STR} Sending** ( `{}` ) **Screen Shots ...**",
    "sended": "**{STR} The Screen Shots From Your Video!**",
    "takingdur": "**{STR} Taking Screen Shot From Duration** ( `{}` ) **Of Your Video ...**",
    "takeddur": "**{STR} The Screen Shot From Your Video!**",
}

async def save_frame_ffmpeg(input_path, output_path, time_sec):
    cmd = f'{client.FFMPEG} -ss {time_sec} -i "{input_path}" "{output_path}"'
    await client.functions.runcmd(cmd)

@client.Command(command=r"VShot ((\-)?\d*)")
async def videoshot(event):
    await event.edit(client.STRINGS["wait"])
    data = event.pattern_match.group(1)
    if reply := event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    duration = 0
    if event.reply_message.file.duration:
        duration = event.reply_message.file.duration
    if not duration:
        return await event.edit(client.getstrings(STRINGS)["notduration"])
    callback = event.progress(download=True)
    token = secrets.token_hex(nbytes=8)
    newfile = event.client.PATH + f"Video-{token}"
    file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["convertvideo"])
    await client.functions.runcmd(f"{client.FFMPEG} -i '{file}' -ac 2 -b:v 2000k -c:a aac -c:v libx264 -b:a 160k -vprofile high -bf 0 -strict experimental -f mp4 '{newfile}.mp4'")
    if not os.path.exists(newfile + ".mp4"):
        await event.edit(client.getstrings(STRINGS)["notsupport"])
        try:
            os.remove(file)
        except:
            pass
        return
    file = newfile + ".mp4"
    if str(data).startswith("-"):
        count = int(data.replace("-", ""))
        await event.edit(client.getstrings(STRINGS)["taking"].format(count))
        count = count if count <= (duration - 1) else int(duration - 1)
        fframe = duration / count
        files = []
        for dur in range(count):
            frame = round(fframe * dur)
            outfile = event.client.PATH + f"VShot-{token}-{frame}.jpg"
            await save_frame_ffmpeg(file, outfile, frame)
            files.append(outfile)
        await event.edit(client.getstrings(STRINGS)["sending"].format(len(files)))
        for shots in list(client.functions.chunks(files, 10)):
            await event.client.send_file(event.chat_id, shots, caption=client.getstrings(STRINGS)["sended"])
        try:
            os.remove(file)
        except:
            pass
        for f in files:
            try:
                os.remove(f)
            except:
                pass
        await event.delete()
    else:
        if int(data) > duration:
            data = int(duration - 1)
        await event.edit(client.getstrings(STRINGS)["takingdur"].format(data))
        outfile = event.client.PATH + f"VShot-{token}-{data}.jpg"
        await save_frame_ffmpeg(file, outfile, int(data))
        await event.client.send_file(event.chat_id, outfile, caption=client.getstrings(STRINGS)["takeddur"])
        try:
            os.remove(file)
        except:
            pass
        try:
            os.remove(outfile)
        except:
            pass
        await event.delete()