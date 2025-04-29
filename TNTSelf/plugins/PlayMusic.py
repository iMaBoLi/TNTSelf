from TNTSelf import client
from pytgcalls.types import MediaStream
from pytgcalls.types.raw import AudioParameters, VideoParameters
from traceback import format_exc
import asyncio

__INFO__ = {
    "Category": "Usage",
    "Name": "Play Video",
}

client.functions.AddInfo(__INFO__)

@client.Command(command="Play")
async def play_video(event):
    try:
        await event.edit("Please wait...")
        
        # Set audio and video parameters
        audio_params = AudioParameters(
            bitrate=48000,
            channels=2,
        )
        
        video_params = VideoParameters(
            width=640,
            height=360,
            frame_rate=30
        )
        
        # Create media stream (replace with actual video URL)
        stream = MediaStream(
            "https://aspb3.cdn.asset.aparat.com/aparat-video/e7bcd1a8d5e83ebc2eec9b96d46e36016968424-360p.mp4?wmsAuthSign=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbiI6IjA4Y2VjMjUzMzcwYzQ3YmZkN2RjNWY3MjQ0NWYyNGExIiwiZXhwIjoxNzQ1OTM0Njg4LCJpc3MiOiJTYWJhIElkZWEgR1NJRyJ9.I7Oo96uadpqEgehA9yR1eCbbXC91CJvJwDvKjsnPJZ0",  # Replace with real video URL
            audio_parameters=audio_params,
            video_parameters=video_params
        )
            
        # Start playing
        await client.CALLPY.play(
            event.chat_id,
            stream
        )
        
        await event.edit("▶️ Now playing in voice chat...")
        
    except:
        await event.edit(f"❌ Error: {str(format_exc())}")