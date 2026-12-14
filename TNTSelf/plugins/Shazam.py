from TNTSelf import client
import asyncio
from shazamio import Shazam
import os

__NAME__ = "Shazam"
__INFO__ = {
    "Help": "To Recognize Your Musics In ACRCloud!",
    "Commands": {
        "{CMD}SShazam": {
            "Help": "To Search ACRCloud",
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
    "notfound": "**{STR} The Music Is Not Find In ACRCloud!**",
    "caption": "**{STR} The Music In ACRCloud!**\n\n**{STR} Title:** ( `{}` )\n**{STR} Artist:** ( `{}` )",
}

@client.Command(command="SShazam")
async def searchshazam(event):
    await event.edit(client.STRINGS["wait"])
    if not (reply := event.checkReply(["Music", "Video", "Voice"])):
        if event.reply_message.file.size > client.MAX_SIZE:
            return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        callback = event.progress(download=True)
        file_path = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
        try:
            out = await Shazam().recognize(file_path)
        finally:
            os.remove(file_path)
        track = out.get("track") if isinstance(out, dict) else None
        if not track:
            return await event.edit(client.getstrings(STRINGS)["notfound"])
        caption = client.getstrings(STRINGS)["caption"].format(track.get("title", "-"), track.get("subtitle", "-"))
        cover = (track.get("images") or {}).get("coverart")
        if cover:
            await event.client.send_file(event.chat_id, cover, caption=caption, reply_to=event.reply_message.id)
        else:
            await event.client.send_message(event.chat_id, caption, reply_to_message_id=event.reply_message.id)
        await event.delete()
    else:
        return await event.edit(reply)