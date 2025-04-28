from TNTSelf import client
from pytgcalls.types import MediaStream
from pytgcalls.types.raw import AudioParameters, VideoParameters
import secrets
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Play Music",
    "Info": {
        "Help": "To Edit Title And Performer For Music!",
        "Commands": {
            "{CMD}SMInfo <Title>:<Name>": {
                "Help": "To Edit Info",
                "Reply": ["Music", "Voice"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "playmusic": "**{STR} Playing in Voice Chat ...**",
}

@client.Command(command="Play")
async def play_music(event):
    await event.edit(client.STRINGS["wait"])
    
    if reply := event.checkReply(["Video", "Music", "Voice"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    
    mtype = event.reply_message.mediatype()
    
    token = secrets.token_hex(nbytes=8)
    if mtype == "Video":
        filename = event.client.PATH + f"PlayMusic-{token}.mp4"
    else:
        filename = event.client.PATH + f"PlayMusic-{token}.mp3"
        
    callback = event.progress(download=True)
    file_path = await event.reply_message.download_media(filename, progress_callback=callback)
    
    if not os.path.exists(file_path):
        return await event.edit("❌ دانلود فایل موفق نبود!")
    
    audio_params = AudioParameters(
        bitrate=128000,
        channels=2
    )
    
    video_params = VideoParameters(
        width=720,
        height=720,
        frame_rate=30
    )
    
    try:
        await event.client.CALLPY.start()
    except Exception as e:
        print("Error starting CALLPY:", e)
    
    await event.client.CALLPY.play(
        event.chat_id,
        MediaStream(
            file_path,
            audio_parameters=audio_params,
            video_parameters=video_params
        )
    )
    
    await event.edit(client.getstrings(STRINGS)["playmusic"])
    # اینجا حذف نکن، صبر کن تا پخش تموم شه بعد حذف کن