from TNTSelf import client
from pytgcalls.types import MediaStream
from pytgcalls.types.raw import AudioParameters, VideoParameters
import asyncio
import logging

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
        stream = MediaStream(
            "http://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",  # Test URL
            audio_parameters=AudioParameters(bitrate=48000, channels=2),
            video_parameters=VideoParameters(width=1280, height=720, frame_rate=30)
        )
        
        # 3. Call initialization with debug
        logger.info("Initializing PyTgCalls...")
        if not hasattr(event.client, 'CALLPY'):
            return await event.edit("❌ CALLPY not initialized")
            
        try:
            if not event.client.CALLPY._initiated:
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