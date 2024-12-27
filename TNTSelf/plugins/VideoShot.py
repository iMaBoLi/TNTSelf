from TNTSelf import client
from telethon import functions, types
from moviepy.editor import VideoFileClip
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Video Shot",
    "Info": {
        "Help": "To Take Screen Shot From Your Videos!",
        "Commands": {
            "{CMD}VShot <Time>": {
                 "Help": "To Take Shot From Time",
                "Input": {
                    "<Time>" : "Time For Take",
                },
                "Reply": ["Video"],
            },
            "{CMD}VShot -<Count>": {
                 "Help": "To Take Multi Shots",
                "Input": {
                    "<Count>" : "Count Of Shots",
                },
                "Reply": ["Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "taking": "**{STR} Taking** ( `{}` ) **Screen Shot From Your Video ...**",
    "taked": "**{STR} Taked** ( `{}` ) **Screen Shot From Your Video ...**",
    "sending": "**{STR} Sending** ( `{}` ) **Screen Shots ...**",
    "sended": "**{STR} The Screen Shots From Your Video!**",
    "takingdur": "**{STR} Taking Screen Shot From Duration** ( `{}` ) **Of Your Video ...**",
    "takeddur": "**{STR} The Screen Shot From Your Video!**"
}
    
@client.Command(command="VShot ((\\-)?\\d*)")
async def videoshot(event):
    await event.edit(client.STRINGS["wait"])
    data = event.pattern_match.group(1)
    if reply:= event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    callback = event.progress(download=True)
    file = await event.client.fast.download(event.reply_message, progress_callback=callback)
    duration = event.reply_message.file.duration
    clip = VideoFileClip(file)
    if str(data).startswith("-"):
        count = int(data.replace("-", ""))
        await event.edit(client.getstrings(STRINGS)["taking"].format(count))
        count = count if count <= (duration - 1) else duration - 1
        fframe = round(duration / count, 2)
        files = []
        for dur in range(count):
            frame = fframe * dur
            outfile = event.client.PATH + f"Shot-{str(frame)}.jpg"
            clip.save_frame(outfile, int(data))
            files.append(outfile)
        await event.edit(client.getstrings(STRINGS)["sending"].format(len(files)))
        for shots in list(client.functions.chunks(files, 9)):
            await event.client.send_file(event.chat_id, shots, caption=client.getstrings(STRINGS)["sended"])
        os.remove(file)
        for file in files:
            os.remove(file)
        await event.delete()
    else:
        if int(data) > duration:
            data = duration - 1
        data = client.functions.convert_time(int(data), strings=False)
        await event.edit(client.getstrings(STRINGS)["takingdur"].format(data))
        outfile = event.client.PATH + f"Shot-{data}.jpg"
        clip.save_frame(outfile, int(data))
        await event.client.send_file(event.chat_id, outfile, caption=client.getstrings(STRINGS)["takeddur"])
        os.remove(file)
        os.remove(outfile)
        await event.delete()