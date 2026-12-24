from TNTSelf import client
from PIL import Image
import asyncio
import os
import secrets
import shlex
from TNTSelf.functions.strings import hbold

__NAME__ = "Rotater"
__INFO__ = {
    "Help": "To Rotate Your Photo And Videos!",
    "Commands": {
        "{CMD}SRotate <Num>": {
            "Help": "To Rotate Video Or Photo",
            "Input": {
                "<Num>": "Number For Rotate ( 1-360 )"
            },
            "Reply": [
                "Photo",
                "Video"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "badnum": "**{STR} The Number Must Be Between 1 And 360!**",
    "proted": "**{STR} The Photo Was Rotated To** ( `{}°` )",
    "vrot": "**{STR} Rotating Video To** ( `{}°` ) **...**",
    "vroted": "**{STR} The Video Was Rotated To** ( `{}°` )"
}

def _rotate(source, output, degrees):
    with Image.open(source) as img:
        img.rotate(degrees, expand=True).save(output)

@client.Command(command=r"SRotate (\d+)")
async def rotatefiles(event):
    await event.edit(client.STRINGS["wait"])
    darge = int(event.pattern_match.group(1))
    if not 1 <= darge <= 360:
        return await event.edit(client.getstrings(STRINGS)["badnum"])
    if reply := event.checkReply(["Video", "Photo"]):
        return await event.edit(reply)
    mtype = event.reply_message.mediatype()
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(nbytes=8)
    file = newfile = None
    try:
        if "Photo" in mtype:
            file = await event.reply_message.download_media(event.client.PATH + f"RotateImage-{token}.jpg")
            newfile = event.client.PATH + f"RotatedImage-{token}-{darge}.png"
            await asyncio.to_thread(_rotate, file, newfile, darge)
            caption = client.getstrings(STRINGS)["proted"].format(str(darge))
            await event.client.send_file(event.chat_id, newfile, caption=caption)
            await event.client.send_file(event.chat_id, newfile, force_document=True, caption=caption)
        else:
            callback = event.progress(download=True)
            file = await event.reply_message.download_media(event.client.PATH + f"RotateVideo-{token}.mp4", progress_callback=callback)
            await event.edit(client.getstrings(STRINGS)["vrot"].format(str(darge)))
            newfile = event.client.PATH + f"RotatedVideo-{token}-{darge}.mp4"
            # The ffmpeg rotate filter takes radians and needs a bigger canvas to avoid cropping.
            vf = f"rotate={darge}*PI/180:ow=rotw({darge}*PI/180):oh=roth({darge}*PI/180)"
            _, error = await client.functions.runcmd(f"ffmpeg -y -loglevel error -i {shlex.quote(file)} -vf {shlex.quote(vf)} -c:a copy {shlex.quote(newfile)}")
            if not os.path.exists(newfile) or not os.path.getsize(newfile):
                return await event.edit(hbold("**֍ Rotating Failed:** " + (error or "ffmpeg Error")[:150]), parse_mode="html")
            callback = event.progress(upload=True)
            caption = client.getstrings(STRINGS)["vroted"].format(str(darge))
            await event.client.send_file(event.chat_id, newfile, caption=caption, progress_callback=callback)
        await event.delete()
    finally:
        for path in (file, newfile):
            if path and os.path.exists(path):
                os.remove(path)
