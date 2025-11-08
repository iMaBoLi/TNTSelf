from TNTSelf import client
import time
import os

STRINGS = {
    "files": "**{STR} The BackUp Files!**",
}

async def sendfiles():
    files = ["../config.json", "../TNTSELF.db"]
    ntime = time.time()
    ctime = os.path.getmtime("../config.json")
    dtime = os.path.getmtime("../TNTSELF.db")
    if (ntime - ctime) < 50000 or (ntime - dtime) < 50000:
        caption = client.getstrings(STRINGS)["files"]
        await client.bot.send_file(client.BACKFILES, files, caption=caption)

#client.scheduler.add_job(sendfiles, "cron", minute="*/1")