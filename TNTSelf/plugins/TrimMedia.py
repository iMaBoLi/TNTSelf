from TNTSelf import client
from telethon import types
import os
import time
import secrets

__INFO__ = {
    "Category": "Usage",
    "Name": "Trim Video",
    "Info": {
        "Help": "To Trim Your Videos!",
        "Commands": {
            "{CMD}VTrim <Start>-<End>": {
                "Help": "To Trim Video",
                "Input": {
                    "<Start>": "Start Time",
                    "<End>": "End Time",
                },
                "Reply": ["Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)
__INFO__ = {
    "Category": "Usage",
    "Name": "Trim Audio",
    "Info": {
        "Help": "To Trim Your Musics!",
        "Commands": {
            "{CMD}ATrim <Start>-<End>": {
                "Help": "To Trim Music",
                "Input": {
                    "<Start>": "Start Time",
                    "<End>": "End Time",
                },
                "Reply": ["Music"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "trvid": "**{STR} Triming Video From** ( `{}` ) **To** ( `{}` ) **...**",
    "trdvid": "**{STR} The Video Was Trimed From** ( `{}` ) **To** ( `{}` )",
    "traud": "**{STR} Triming Audio From** ( `{}` ) **To** ( `{}` ) **...**",
    "trdaud": "**{STR} The Audio Was Trimed From** ( `{}` ) **To** ( `{}` )"
}

@client.Command(command="VTrim (\\d*)\\-(\\d*)")
async def trimvideo(event):
    await event.edit(client.STRINGS["wait"])
    start = int(event.pattern_match.group(1))
    end = int(event.pattern_match.group(2))
    if reply:= event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(nbytes=5)
    filename = event.client.PATH + f"TrimedVideo-{token}.mp4"
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(filename, progress_callback=callback)
    if end > event.reply_message.file.duration:
        end = event.reply_message.file.duration
    if start >= end:
        start = end - event.reply_message.file.duration
    await event.reply(str(end - start))
    attributes = [types.DocumentAttributeVideo(duration=int(end - start), w=event.reply_message.file.width, h=event.reply_message.file.height, supports_streaming=True)]
    thumb = await event.reply_message.download_media(event.client.PATH, thumb=-1)
    await event.edit(client.getstrings(STRINGS)["trvid"].format(start, end))
    newfile = event.client.PATH + f"TrimedVideo-{token}-{start}-{end}.mp4"
    CMD = f'{client.FFMPEG} -i "{file}" -preset ultrafast -ss {start} -to {end} -codec copy -map 0 "{newfile}" -y'
    await client.functions.runcmd(CMD)
    caption = client.getstrings(STRINGS)["trdvid"].format(start, end)
    callback = event.progress(upload=True)
    uploadfile = await event.client.upload_file(newfile, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, thumb=thumb, caption=caption, attributes=attributes)        
    os.remove(newfile)
    os.remove(file)
    if thumb:
        os.remove(thumb)
    await event.delete()
    
@client.Command(command="ATrim (\\d*)\\-(\\d*)")
async def trimaudio(event):
    await event.edit(client.STRINGS["wait"])
    start = int(event.pattern_match.group(1))
    end = int(event.pattern_match.group(2))
    if reply:= event.checkReply(["Music"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(nbytes=5)
    filename = event.client.PATH + f"TrimedAudio-{token}.mp3"
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(filename, progress_callback=callback)
    if end > event.reply_message.file.duration:
        end = event.reply_message.file.duration
    if start >= end:
        start = end - event.reply_message.file.duration 
    await event.edit(client.getstrings(STRINGS)["traud"].format(start, end))
    newfile = event.client.PATH + f"TrimedAudio-{token}-{start}-{end}.mp3"
    CMD = f'{client.FFMPEG} -i "{file}" -preset ultrafast -ss {start} -to {end} -vn -acodec copy "{newfile}" -y'
    await client.functions.runcmd(CMD)
    attributes = [types.DocumentAttributeAudio(duration=int(end - start), voice=True)]
    caption = client.getstrings(STRINGS)["trdaud"].format(start, end)
    callback = event.progress(upload=True)
    uploadfile = await event.client.upload_file(newfile, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, caption=caption, attributes=attributes)        
    os.remove(newfile)
    os.remove(file)
    await event.delete()