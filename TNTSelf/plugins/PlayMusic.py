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
        bitrate=48000,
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
        pass
    
    await event.client.CALLPY.play(
        event.chat_id,
        "https://aspb3.cdn.asset.aparat.com/aparat-video/e7bcd1a8d5e83ebc2eec9b96d46e36016968424-360p.mp4?wmsAuthSign=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbiI6IjA4Y2VjMjUzMzcwYzQ3YmZkN2RjNWY3MjQ0NWYyNGExIiwiZXhwIjoxNzQ1OTM0Njg4LCJpc3MiOiJTYWJhIElkZWEgR1NJRyJ9.I7Oo96uadpqEgehA9yR1eCbbXC91CJvJwDvKjsnPJZ0",
    )
    
    await event.edit(client.getstrings(STRINGS)["playmusic"])