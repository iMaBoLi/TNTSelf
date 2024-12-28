from TNTSelf import client
from zipfile import ZipFile
import os
import secrets
import asyncio

__INFO__ = {
    "Category": "Tools",
    "Name": "Unzip",
    "Info": {
        "Help": "To Unzip Your Zip Files And Send Files!",
        "Commands": {
            "{CMD}Unzip": {
                "Help": "To Unzip Your Zip",
                "Reply": ["Zip File"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "unziping": "**{STR} Unziping Your Zip File ...**",
    "sending": "**{STR} Sending Your Extracted Zip Files ...**\n**{STR} Count:** ( `{}` )",
    "caption": "**{STR} File Location:** ( `{}` )",
}

@client.Command(command="Unzip")
async def unzip(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["ZIP File"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    event.client.loop.create_task(unzipfile(event))

async def unzipfile(event):
    callback = event.progress(download=True)
    zfile = await event.client.fast.download(event.reply_message, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["unziping"])
    zipObj = ZipFile(zfile)
    token = secrets.token_hex(nbytes=3)
    zippath = event.client.PATH + token + "/"
    zipObj.extractall(zippath)
    zipObj.close()
    files = [os.path.join(dirpath, file) for (dirpath, dirnames, filenames) in os.walk(zippath) for file in filenames]
    await event.edit(client.getstrings(STRINGS)["sending"].format(len(files)))
    for file in files:
        callback = event.progress(upload=True)
        nfile = file.replace(zippath, "")
        caption = client.getstrings(STRINGS)["caption"].format(nfile)
        upfile = await event.client.fats.upload(file, progress_callback=callback)
        await event.client.send_file(event.chat_id, upfile, caption=caption, force_document=True, allow_cache=True)
        await asyncio.sleep(0.5)
    os.remove(zfile)
    await client.functions.runcmd(f"rm -rf {zippath}")
    await event.delete()