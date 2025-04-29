from TNTSelf import client
import pytgcalls
from pytgcalls.types.raw import AudioParameters, VideoParameters
from pytgcalls.types import (
    AudioQuality,
    ChatUpdate,
    MediaStream,
    StreamEnded,
    Update,
    UpdatedGroupCallParticipant,
    VideoQuality,
)
import asyncio

def dynamic_media_stream(
    path: str, video: bool = False, ffmpeg_params: str = None
) -> MediaStream:
    return MediaStream(
        audio_path=path,
        media_path=path,
        audio_parameters=AudioQuality.HIGH,
        video_parameters=VideoQuality.HD_720p if video else VideoQuality.SD_360p,
        video_flags=(
            MediaStream.Flags.AUTO_DETECT if video else MediaStream.Flags.IGNORE
        ),
        ffmpeg_parameters=ffmpeg_params,
    )

@client.Command(command="play")
async def play_video(event):
    try:
        await event.edit("**🔍 Initializing Video Playback ...**")

        callback = event.progress(download=True)
        file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
        
        stream = dynamic_media_stream(path=file, video=True)
        
        try:
            event.client.CALLPY = pytgcalls.PyTgCalls(event.client)
            await event.client.CALLPY.start()
        except:
            pass
        
        await event.edit("**• Starting Video Playback ...**")
        
        await event.client.CALLPY.play(
            event.chat_id,
            stream
        )
        
        await event.edit("**🎥 Video Playback Started Successfully!**")
        
    except Exception as error:
        await event.edit(f"**⚠️ Playback Failed:**\n\n`{str(error)}`")