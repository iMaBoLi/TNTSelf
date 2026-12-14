from TNTSelf import client
import os

__NAME__ = "Cover File"
__INFO__ = {
    "Help": "To Setting Cover Photo Of Files!",
    "Commands": {
        "{CMD}SetCover": {
            "Help": "To Set Cover Photo",
            "Reply": [
                "Photo"
            ]
        },
        "{CMD}AddCover": {
            "Help": "To Add Cover To Files",
            "Reply": [
                "File",
                "Music"
            ]
        },
        "{CMD}GetCover": {
            "Help": "To Get Cover Of File",
            "Reply": [
                "File",
                "Video",
                "Music"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "save": "**{STR} The Cover Photo For Files Has Been Saved!**",
    "notsave": "**{STR} The Cover Photo Is Not Saved!**",
    "adding": "**{STR} Adding Cover To Your File ...**",
    "added": "**{STR} The Cover Photo Is Added To Your File!**",
    "notcover": "**{STR} The File Has No Cover Photo!**",
    "getcover": "**{STR} The Cover Photo For File!**"
}

@client.Command(command="SetCover")
async def setcover(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("FILE_COVER", info)
    await event.edit(client.getstrings(STRINGS)["save"])  

@client.Command(command="AddCover")
async def addcover(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["File", "Music"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    info = event.client.DB.get_key("FILE_COVER") or {}
    if not info:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    cover = event.client.PATH + "Cover.png"
    get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
    if not get or not get.media:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    await get.download_media(cover)
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["adding"])
    caption = client.getstrings(STRINGS)["added"]
    callback = event.progress(upload=True)
    try:
        await event.client.send_file(event.chat_id, file, thumb=cover, caption=caption, progress_callback=callback)
    finally:
        for path in (file, cover):
            if path and os.path.exists(path):
                os.remove(path)
    await event.delete()
    
@client.Command(command="GetCover")
async def getcover(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["File", "Video", "Music"]):
        return await event.edit(reply)
    reply = event.reply_message
    media = reply.document or reply.video or reply.audio
    thumbs = getattr(media, "thumbs", None)
    if not thumbs:
        return await event.edit(client.getstrings(STRINGS)["notcover"])
    cover = await event.client.download_media(thumbs[-1].file_id, file_name=event.client.PATH)
    await event.client.send_file(event.chat_id, cover, caption=client.getstrings(STRINGS)["getcover"])
    os.remove(cover)
    await event.delete()
