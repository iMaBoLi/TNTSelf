from TNTSelf import client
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
import logging

def dynamic_media_stream(
    path: str, video: bool = False, ffmpeg_params: str = None
) -> MediaStream:
    return MediaStream(
        audio_path=path,
        media_path=path,
        audio_parameters=AudioQuality.MEDIUM if video else AudioQuality.STUDIO,
        video_parameters=VideoQuality.HD_720p if video else VideoQuality.SD_360p,
        video_flags=(
            MediaStream.Flags.AUTO_DETECT if video else MediaStream.Flags.IGNORE
        ),
        ffmpeg_parameters=ffmpeg_params,
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@client.Command(command="play")
async def play_video(event):
    try:
        await event.edit("🔍 Initializing video playback...")
        
        # 1. Validate voice chat
        if not event.chat:
            return await event.edit("❌ Error: Not in a valid chat")
            
        # 2. Media parameters (optimized for most clients)
        callback = event.progress(download=True)
        file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
        
        stream = dynamic_media_stream(path=file, video=True)
        
        # 3. Call initialization with debug
        logger.info("Initializing PyTgCalls...")
        if not hasattr(event.client, 'CALLPY'):
            return await event.edit("❌ CALLPY not initialized")
            
        try:
            if not event.client.CALLPY._app:
                await event.client.CALLPY.start()
                await asyncio.sleep(3)  # Warm-up delay
        except Exception as call_error:
            logger.error(f"Call init failed: {call_error}")
            return await event.edit(f"❌ Call failed: {call_error}")
        
        # 4. Start playback with status checks
        logger.info(f"Attempting playback in chat {event.chat_id}")
        await event.client.CALLPY.play(
            event.chat_id,
            stream
        )
        
        await event.edit("🎥 Video playback started successfully!")
        
    except Exception as e:
        logger.exception("Playback error")
        await event.edit(f"⚠️ Playback failed: {str(e)}")