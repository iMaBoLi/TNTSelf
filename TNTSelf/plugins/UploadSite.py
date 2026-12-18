from TNTSelf import client
import json
import os
import aiohttp

__NAME__ = "Upload Site"
__INFO__ = {
    "Help": "To upload your files to various upload sites!",
    "Commands": {
        "{CMD}UPFileio": {"Help": "To upload on Fileio (link expires after the first download)", "Reply": ["Media"]},
        "{CMD}UPX0at": {"Help": "To upload on X0at", "Reply": ["Media"]},
        "{CMD}UPTransfer": {"Help": "To upload on Transfer.sh", "Reply": ["Media"]},
        "{CMD}UPCatbox": {"Help": "To upload on Catbox (permanent, up to 200MB)", "Reply": ["Media"]},
        "{CMD}UPLitterbox": {"Help": "To upload on Litterbox (temporary, 72 hours)", "Reply": ["Media"]},
        "{CMD}UP0x0": {"Help": "To upload on 0x0.st", "Reply": ["Media"]},
        "{CMD}UPDropbox": {"Help": "To upload on Dropbox (needs a token saved with SetUPKey)", "Reply": ["Media"]},
        "{CMD}UPMega": {"Help": "Not available: Mega has no anonymous API. The file goes to a working host instead.", "Reply": ["Media"]},
        "{CMD}UPAnonFiles": {"Help": "Not available: AnonFiles is closed. The file goes to a working host instead.", "Reply": ["Media"]},
        "{CMD}UPGoogleDrive": {"Help": "Not available without OAuth. The file goes to a working host instead.", "Reply": ["Media"]},
        "{CMD}UPOneDrive": {"Help": "Not available without OAuth. The file goes to a working host instead.", "Reply": ["Media"]},
        "{CMD}UPWeTransfer": {"Help": "Not available: WeTransfer has no public upload API. The file goes to a working host instead.", "Reply": ["Media"]},
        "{CMD}UPSites": {"Help": "To list upload sites with their limits"},
        "{CMD}SetUPKey Dropbox <Token>": {
            "Help": "To save the Dropbox access token",
            "Input": {"<Token>": "Dropbox access token"}
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "uploading": "**{STR} Trying Upload File To Site** ( `{}` ) **...**",
    "uploadlink": "**{STR} The File Uploaded To Site** ( `{}` )\n\n**{STR} Upload Link:** ( `{}` )",
    "fallback": "**{STR} The Site** ( `{}` ) **Is Not Available:** `{}`\n**{STR} Trying** ( `{}` ) **Instead ...**",
    "failed": "**{STR} All Upload Sites Failed!**\n\n{}",
    "notoken": "**{STR} No Dropbox Token! Save One With** `.SetUPKey Dropbox <Token>`",
    "tokensaved": "**{STR} The Dropbox Token Was Saved!**",
    "sites": "**{STR} Upload Sites:**\n\n{}",
}

MB = 1024 * 1024
TIMEOUT = aiohttp.ClientTimeout(total=1800)
UA = {"User-Agent": "TNTSelf/1.0"}

# name -> (title, max bytes, note)
SITES = {
    "fileio": ("File.io", 2000 * MB, "one download"),
    "x0at": ("X0.at", 512 * MB, "temporary"),
    "transfer": ("Transfer.sh", 10000 * MB, "14 days"),
    "catbox": ("Catbox", 200 * MB, "permanent"),
    "litterbox": ("Litterbox", 1000 * MB, "72 hours"),
    "0x0": ("0x0.st", 512 * MB, "temporary"),
    "dropbox": ("Dropbox", 150 * MB, "needs token"),
}
UNAVAILABLE = {
    "mega": "Mega has no anonymous upload API",
    "anonfiles": "AnonFiles is closed",
    "googledrive": "Google Drive needs OAuth",
    "onedrive": "OneDrive needs OAuth",
    "wetransfer": "WeTransfer has no public API",
}
ORDER = ["catbox", "x0at", "0x0", "litterbox", "fileio", "transfer"]


def _form(file, field="file", extra=None):
    form = aiohttp.FormData()
    for key, value in (extra or {}).items():
        form.add_field(key, value)
    form.add_field(field, open(file, "rb"), filename=os.path.basename(file))
    return form


async def _post(url, **kwargs):
    async with aiohttp.ClientSession(timeout=TIMEOUT, headers=UA) as session:
        async with session.post(url, **kwargs) as response:
            text = (await response.text()).strip()
            if response.status >= 400:
                raise RuntimeError(f"HTTP {response.status}")
            return text


async def _put(url, file):
    async with aiohttp.ClientSession(timeout=TIMEOUT, headers=UA) as session:
        with open(file, "rb") as handle:
            async with session.put(url, data=handle) as response:
                text = (await response.text()).strip()
                if response.status >= 400:
                    raise RuntimeError(f"HTTP {response.status}")
                return text


async def upload_to(site, file, db):
    """Upload to one real site and return the link. Raises on any failure."""
    name = os.path.basename(file)
    if site == "fileio":
        data = json.loads(await _post("https://file.io", data=_form(file)))
        if not data.get("link"):
            raise RuntimeError(str(data.get("message", "no link")))
        return data["link"]
    if site == "x0at":
        link = await _post("https://x0.at/", data=_form(file))
    elif site == "0x0":
        link = await _post("https://0x0.st", data=_form(file))
    elif site == "catbox":
        link = await _post("https://catbox.moe/user/api.php", data=_form(file, "fileToUpload", {"reqtype": "fileupload"}))
    elif site == "litterbox":
        link = await _post("https://litterbox.catbox.moe/resources/internals/api.php",
                           data=_form(file, "fileToUpload", {"reqtype": "fileupload", "time": "72h"}))
    elif site == "transfer":
        link = await _put(f"https://transfer.sh/{name}", file)
    elif site == "dropbox":
        token = db.get_key("DROPBOX_TOKEN")
        if not token:
            raise RuntimeError("no token")
        args = json.dumps({"path": f"/{name}", "mode": "add", "autorename": True})
        headers = {"Authorization": f"Bearer {token}", "Dropbox-API-Arg": args, "Content-Type": "application/octet-stream"}
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            with open(file, "rb") as handle:
                async with session.post("https://content.dropboxapi.com/2/files/upload", data=handle, headers=headers) as response:
                    if response.status >= 400:
                        raise RuntimeError(f"HTTP {response.status}")
                    path = (await response.json())["path_display"]
            async with session.post("https://api.dropboxapi.com/2/sharing/create_shared_link_with_settings",
                                    json={"path": path}, headers={"Authorization": f"Bearer {token}"}) as response:
                if response.status >= 400:
                    raise RuntimeError(f"HTTP {response.status}")
                return (await response.json())["url"]
    else:
        raise RuntimeError("unknown site")
    if not link.startswith("http"):
        raise RuntimeError(link[:60] or "empty answer")
    return link


@client.Command(command="UP(Fileio|X0at|Mega|AnonFiles|Transfer|GoogleDrive|Dropbox|OneDrive|WeTransfer)", limitCmd=180)
async def uploadsites(event):
    await do_upload(event, event.pattern_match.group(1).lower())


@client.Command(command="UP(Catbox|Litterbox|0x0)", limitCmd=180)
async def uploadsites2(event):
    await do_upload(event, event.pattern_match.group(1).lower())


async def do_upload(event, uploadsite):
    await event.edit(client.STRINGS["wait"])
    if not event.reply_message or not event.reply_message.file:
        return await event.edit(client.STRINGS["replymedia"])
    size = event.reply_message.file.size
    if size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))

    queue = [uploadsite] if uploadsite in SITES else []
    notes = []
    if uploadsite in UNAVAILABLE:
        notes.append((uploadsite, UNAVAILABLE[uploadsite]))
    queue += [site for site in ORDER if site not in queue and size <= SITES[site][1]]
    if uploadsite in SITES and size > SITES[uploadsite][1]:
        notes.append((uploadsite, "file is too large for it"))
        queue.remove(uploadsite)
    if not queue:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(max(v[1] for v in SITES.values()))))

    callback = event.progress(download=True)
    file = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
    errors = []
    try:
        for index, site in enumerate(queue):
            if notes and index == 0:
                await event.edit(client.getstrings(STRINGS)["fallback"].format(notes[0][0].title(), notes[0][1], SITES[site][0]))
            else:
                await event.edit(client.getstrings(STRINGS)["uploading"].format(SITES[site][0]))
            try:
                link = await upload_to(site, file, event.client.DB)
            except Exception as exc:
                errors.append(f"• `{SITES[site][0]}`: `{str(exc)[:60] or type(exc).__name__}`")
                if site == "dropbox" and "no token" in str(exc):
                    return await event.edit(client.getstrings(STRINGS)["notoken"])
                continue
            return await event.edit(client.getstrings(STRINGS)["uploadlink"].format(SITES[site][0], link))
        await event.edit(client.getstrings(STRINGS)["failed"].format("\n".join(errors)))
    finally:
        if os.path.exists(file):
            os.remove(file)


@client.Command(command="UPSites")
async def uploadsiteslist(event):
    await event.edit(client.STRINGS["wait"])
    rows = [f"• `{title}` — {client.functions.convert_bytes(limit)} · {note}" for title, limit, note in SITES.values()]
    rows += [f"• `{name.title()}` — ❌ {why}" for name, why in UNAVAILABLE.items()]
    await event.edit(client.getstrings(STRINGS)["sites"].format("\n".join(rows)))


@client.Command(command="SetUPKey Dropbox (.+)")
async def setupkey(event):
    await event.edit(client.STRINGS["wait"])
    event.client.DB.set_key("DROPBOX_TOKEN", event.pattern_match.group(1).strip())
    await event.edit(client.getstrings(STRINGS)["tokensaved"])
