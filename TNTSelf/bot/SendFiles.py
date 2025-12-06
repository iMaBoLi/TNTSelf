from TNTSelf import client
from pathlib import Path
import time
import os

STRINGS = {
    "cfile": "**{STR} The Self Config File!**",
    "dfile": "**{STR} The Self Database File!**",
}

TIME = 999

async def sendfiles():
    ntime = time.time()
    if (ntime - TIME) > 30:
        TIME = ntime
        files = ["../config.json", "../TNTSELF.db"]
        caption = client.getstrings(STRINGS)["cfile"]
        await client.bot.send_file(client.BACKFILES, files[0], caption=caption)
        caption = client.getstrings(STRINGS)["dfile"]
        await client.bot.send_file(client.BACKFILES, files[1], caption=caption)

client.scheduler.add_job(sendfiles, "cron", hour="*/6")
