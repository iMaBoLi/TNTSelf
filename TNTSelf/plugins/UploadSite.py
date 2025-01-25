from TNTSelf import client
import os
import re

__INFO__ = {
    "Category": "Tools",
    "Name": "Upload Site",
    "Info": {
        "Help": "To Upload Your Files In Upload Sites!",
        "Commands": {
            "{CMD}UPFileio": {
                 "Help": "To Upload On Fileio",
                "Reply": ["Media"],
            },
            "{CMD}UPX0at": {
                 "Help": "To Upload On X0at",
                "Reply": ["Media"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "uploading": "**{STR} Trying Upload File To Site** ( `{}` ) **...**",
    "uploadlink": "**{STR} The File Uploaded To Site** ( `{}` )\n\n**{STR} Upload Link:** ( `{}` )",
}

@client.Command(command="UP(Fileio|X0at)", limitCmd=180)
async def uploadsites(event):
    await event.edit(client.STRINGS["wait"])
    uploadsite = event.pattern_match.group(1).lower()
    if not event.reply_message or not event.reply_message.file:
        return await event.edit(client.STRINGS["replymedia"])
    upsize = client.MAX_SIZE if uploadsite == "fileio" else 220 * 1048576
    if event.reply_message.file.size > upsize:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    callback = event.progress(download=True)
    file = await event.client.fast.download(event.reply_message, progress_callback=callback)
    await event.edit(client.getstrings(STRINGS)["uploading"].format(uploadsite.title()))
    SITES = {
        "fileio": {"url": "https://file.io", "json": True},
        "x0at": {"url": "https://x0.at/", "json": False},
    }
    url = SITES[uploadsite]["url"]
    opfile = open(file, "rb").read()
    result = await client.functions.request(url, data={"file": opfile}, post=True, re_json=SITES[uploadsite]["json"])
    link = result[:-1] if uploadsite == "x0at" else result["link"]
    text = client.getstrings(STRINGS)["uploadlink"].format(uploadsite.title(), link)
    await event.edit(text)
    os.remove(file)