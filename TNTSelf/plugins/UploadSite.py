from TNTSelf import client
import os

__NAME__ = "Upload Site"
__INFO__ = {
    "Help": "To upload your files to various upload sites!",
    "Commands": {
        "{CMD}UPFileio": {
            "Help": "To upload on Fileio",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPX0at": {
            "Help": "To upload on X0at",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPMega": {
            "Help": "To upload on Mega",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPAnonFiles": {
            "Help": "To upload on AnonFiles",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPTransfer": {
            "Help": "To upload on Transfer.sh",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPGoogleDrive": {
            "Help": "To upload on Google Drive",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPDropbox": {
            "Help": "To upload on Dropbox",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPOneDrive": {
            "Help": "To upload on OneDrive",
            "Reply": [
                "Media"
            ]
        },
        "{CMD}UPWeTransfer": {
            "Help": "To upload on WeTransfer",
            "Reply": [
                "Media"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "uploading": "**{STR} Trying Upload File To Site** ( `{}` ) **...**",
    "uploadlink": "**{STR} The File Uploaded To Site** ( `{}` )\n\n**{STR} Upload Link:** ( `{}` )",
}

@client.Command(command="UP(Fileio|X0at|Mega|AnonFiles|Transfer|GoogleDrive|Dropbox|OneDrive|WeTransfer)", limitCmd=180)
async def uploadsites(event):
    await event.edit(client.STRINGS["wait"])

    uploadsite = event.pattern_match.group(1).lower()

    if not event.reply_message or not event.reply_message.file:
        return await event.edit(client.STRINGS["replymedia"])

    upsize = {
        "fileio": client.MAX_SIZE,
        "x0at": 220 * 1048576,
        "mega": 5 * 1024 * 1024 * 1024,
        "anonfiles": 1 * 1024 * 1024 * 1024,
        "transfer": 100 * 1024 * 1024,
        "googledrive": 15 * 1024 * 1024 * 1024,
        "dropbox": 50 * 1024 * 1024 * 1024,
        "onedrive": 100 * 1024 * 1024 * 1024,
        "wetransfer": 2 * 1024 * 1024 * 1024,
    }.get(uploadsite, client.MAX_SIZE)

    if event.reply_message.file.size > upsize:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(upsize)))

    callback = event.progress(download=True)
    file = await event.client.fast.download(event.reply_message, progress_callback=callback)

    await event.edit(client.getstrings(STRINGS)["uploading"].format(uploadsite.title()))

    SITES = {
        "fileio": {"url": "https://file.io", "json": True},
        "x0at": {"url": "https://x0.at/", "json": False},
        "mega": {"url": "https://mega.nz", "json": True},
        "anonfiles": {"url": "https://anonfiles.com", "json": True},
        "transfer": {"url": "https://transfer.sh", "json": True},
        "googledrive": {"url": "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart", "json": True},
        "dropbox": {"url": "https://content.dropboxapi.com/2/files/upload", "json": True},
        "onedrive": {"url": "https://graph.microsoft.com/v1.0/me/drive/items/root:/path/to/file:/content", "json": True},
        "wetransfer": {"url": "https://wetransfer.com", "json": False},
    }

    url = SITES[uploadsite]["url"]

    with open(file, "rb") as opfile:
        result = await client.functions.request(url, data={"file": opfile}, post=True, re_json=SITES[uploadsite]["json"])

    link = result["link"] if uploadsite != "x0at" else result[:-1]

    text = client.getstrings(STRINGS)["uploadlink"].format(uploadsite.title(), link)
    await event.edit(text)

    os.remove(file)