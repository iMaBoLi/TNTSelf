from TNTSelf import client
from pathlib import Path
import time
import os

STRINGS = {
    "files": "**{STR} The BackUp Files!**",
}

async def sendfiles():
    files = ["../config.json", "../TNTSELF.db"]
    ntime = time.time()
    ctime = Path(files[0]).stat().st_mtime
    dtime = Path(files[1]).stat().st_mtime
    await client.bot.send_message(client.BACKFILES, str(ctime))
    await client.bot.send_message(client.BACKFILES, str(dtime))
    await client.bot.send_message(client.BACKFILES, str(ntime - ctime))
    return await client.bot.send_message(client.BACKFILES, str(ntime - dtime))
    if (ntime - ctime) < 59 or (ntime - dtime) < 59:
        caption = client.getstrings(STRINGS)["files"]
        await client.bot.send_file(client.BACKFILES, files, caption=caption)

client.scheduler.add_job(sendfiles, "cron", minute="*/1")
