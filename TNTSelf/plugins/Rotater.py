from TNTSelf import client
from PIL import Image
import os
import secrets

__INFO__ = {
    "Category": "Usage",
    "Name": "Rotater",
    "Info": {
        "Help": "To Rotate Your Photo And Videos!",
        "Commands": {
            "{CMD}SRotate <Num>": {
                "Help": "To Rotate Video Or Photo",
                "Input": {
                    "<Num>": "Number For Rotate ( 1-360 )",
                },
                "Reply": ["Photo", "Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "proted": "**{STR} The Photo Was Rotated To** ( `{}°` )",
    "vrot": "**{STR} Rotating Video To** ( `{}°` ) **...**",
    "vroted": "**{STR} The Video Was Rotated To** ( `{}°` )"
}

@client.Command(command="SRotate (\\d*)")
async def rotatefiles(event):
    await event.edit(client.STRINGS["wait"])
    darge = int(event.pattern_match.group(1))
    if reply:= event.checkReply(["Video", "Photo"]):
        return await event.edit(reply)
    mtype = event.reply_message.mediatype()
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    if "Photo" in mtype:
        file = await event.reply_message.download_media(event.client.PATH)
        newfile = event.client.PATH + f"RotatedImage-{str(darge)}.png"
        img = Image.open(file)
        newimg = img.rotate(darge)
        newimg.save(newfile)
        caption = client.getstrings(STRINGS)["proted"].format(str(darge))
        await event.client.send_file(event.chat_id, newfile, caption=caption)
        await event.client.send_file(event.chat_id, newfile, force_document=True, caption=caption)
    elif "Video" in mtype:
        callback = event.progress(download=True)
        token = secrets.token_hex(nbytes=8)
        filename = event.client.PATH + f"RotateVideo-{token}.mp4"
        file = await event.reply_message.download_media(filename, progress_callback=callback)
        await event.edit(client.getstrings(STRINGS)["vrot"].format(str(darge)))
        newfile = event.client.PATH + f"RotatedVideo-{token}-{str(darge)}.mp4"
        cmd = f'ffmpeg -i {file} -vf "rotate={darge}" {newfile}'
        await client.functions.runcmd(cmd)
        callback = event.progress(upload=True)
        caption = client.getstrings(STRINGS)["vroted"].format(str(darge))
        upfile = await event.client.upload_file(newfile, progress_callback=callback)
        await event.client.send_file(event.chat_id, upfile, caption=caption)        
    os.remove(file)
    os.remove(newfile)
    await event.delete()