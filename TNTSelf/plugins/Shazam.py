from TNTSelf import client
import asyncio
from shazamio import Shazam
import os

__NAME__ = "Shazam"
__INFO__ = {
    "Help": "To Recognize Your Music With Shazam!",
    "Commands": {
        "{CMD}SShazam": {
            "Help": "To Search Shazam",
            "Reply": [
                "Music",
                "Video",
                "Voice"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfound": "**{STR} The Music Is Not Found In Shazam!**",
    "caption": "**{STR} The Music In Shazam!**\n\n**{STR} Title:** ( `{}` )\n**{STR} Artist:** ( `{}` )",
}

@client.Command(command="SShazam")
async def searchshazam(event):
    await event.edit(client.STRINGS.get("wait", "Processing..."))
    
    # Check if there's a reply message with media
    if not event.reply_message:
        return await event.edit("Please reply to a music, video, or voice message.")
    
    # Check file size
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS.get("LargeSize", "File too large!").format(
            client.functions.convert_bytes(client.MAX_SIZE)
        ))
    
    # Check if it's a supported media type
    supported_types = ["Music", "Video", "Voice"]
    if not any(event.reply_message.file.mime_type.startswith(t.lower()) for t in supported_types):
        return await event.edit("Please reply to a music, video, or voice message.")
    
    try:
        # Download the file with progress
        callback = event.progress(download=True)
        file_path = await event.reply_message.download_media(
            event.client.PATH, 
            progress_callback=callback
        )
        
        # Recognize with Shazam
        shazam = Shazam()
        out = await shazam.recognize(file_path)
        
        # Check if track was found
        if out and "track" in out:
            track = out["track"]
            title = track.get("title", "Unknown")
            artist = track.get("subtitle", "Unknown")
            
            # Format caption
            caption = STRINGS["caption"].format(
                client.STRINGS.get("STR", "🔍"),
                title,
                artist
            )
            
            await event.edit(caption)
        else:
            await event.edit(STRINGS["notfound"].format(
                client.STRINGS.get("STR", "🔍")
            ))
            
    except Exception as e:
        await event.edit(f"Error: {str(e)}")
    
    finally:
        # Clean up downloaded file
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass