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

        shazam = Shazam()
        out = await shazam.recognize(file_path)
        open("file.txt", "w").write(str(out))
        await event.reply(file="file.txt")

        os.remove(file_path)
        await event.delete()
    else:
        return await event.edit(reply)