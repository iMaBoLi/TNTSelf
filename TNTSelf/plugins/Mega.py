from TNTSelf import client
from mega import Mega
import asyncio
import os
import re
import shutil
import tempfile

__NAME__ = "Mega"
__INFO__ = {
    "Help": "To Download And Upload Files In Mega.nz Site!",
    "Commands": {
        "{CMD}SetMega <Email>:<Password>": {
            "Help": "To Setting Mega Account",
            "Input": {
                "<Email>": "Email Of Account",
                "<Password>": "Password Of Account",
            }
        },
        "{CMD}DLMega <Link>": {
            "Help": "To Download Mega Files",
            "Input": {
                "<Link>": "Link Of Mega File"
            }
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "logincom": "**{STR} The Mega Account Details Has Been Saved!**\n\n**{STR} Email:** ( `{}` )\n**{STR} Password:** ( `{}` )",
    "loginerror": "**{STR} The Mega Account Is Not Valid!**\n**֍ Error:** ( `{}` )",
    "dlstart": "**{STR} Downloading The Mega File . . .**",
    "dlerror": "**{STR} The Mega Download Failed!**\n**֍ Error:** ( `{}` )",
    "dldone": "**{STR} The Mega File Has Been Downloaded!**",
    "invalidlink": "**{STR} The Entered Mega Link Is Not Valid!**",
}

MEGAACCS = {}

@client.Command(command=r"SetMega (.*)\:(.*)")
async def setmegaacc(event):
    await event.edit(client.STRINGS["wait"])
    email = event.pattern_match.group(1)
    password = event.pattern_match.group(2)
    try:
        megaacc = await asyncio.to_thread(Mega().login, email, password)
        MEGAACCS[event.sender_id] = megaacc
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["loginerror"].format(error))
    event.client.DB.set_key("MEGA_ACCOUNT", {"email": email, "password": password})
    await event.edit(client.getstrings(STRINGS)["logincom"].format(email, "•" * 8))


MEGA_LINK = re.compile(r"^https?://mega\.(?:nz|io|co\.nz)/\S+$", re.I)


def _download_mega(account, link, folder):
    """Blocking download executed in a worker thread; returns the file path."""
    mega = account or Mega().login()  # anonymous login when no account is saved
    return str(mega.download_url(link, dest_path=folder))


@client.Command(command="DLMega (.*)", limitCmd=30)
async def dlmega(event):
    link = event.pattern_match.group(1).strip()
    if not MEGA_LINK.match(link):
        return await event.edit(client.getstrings(STRINGS)["invalidlink"])
    await event.edit(client.getstrings(STRINGS)["dlstart"])
    account = MEGAACCS.get(event.sender_id)
    if account is None:
        saved = event.client.DB.get_key("MEGA_ACCOUNT")
        if isinstance(saved, dict) and saved.get("email"):
            try:
                account = await asyncio.to_thread(Mega().login, saved["email"], saved.get("password", ""))
                MEGAACCS[event.sender_id] = account
            except Exception:
                account = None
    folder = tempfile.mkdtemp(prefix="mega_", dir=event.client.PATH)
    try:
        path = await asyncio.to_thread(_download_mega, account, link, folder)
        if os.path.getsize(path) > client.MAX_SIZE:
            raise ValueError("File Is Larger Than MAX_SIZE")
        await event.client.send_file(event.chat_id, path, caption=client.getstrings(STRINGS)["dldone"],
                                     reply_to=event.reply_to_msg_id or None)
        await event.delete()
    except Exception as error:
        client.LOGS.warning("DLMega failed: %s", type(error).__name__)
        await event.edit(client.getstrings(STRINGS)["dlerror"].format(str(error)[:200]))
    finally:
        await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
