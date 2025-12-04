from TNTSelf import client
from pathlib import Path
import datetime
import os

STRINGS = {
    "cfile": "**{STR} The Self Config File!**",
    "dfile": "**{STR} The Self Database File!**",
}

TIMES = []

async def sendfiles():
    ltime = datetime.datetime.now()
    ntime = ltime.strftime("%H:%M")
    if ntime not in TIMES:
        TIMES.append(ntime)
        files = ["../config.json", "../TNTSELF.db"]
        caption = client.getstrings(STRINGS)["cfile"]
        await client.bot.send_file(client.BACKFILES, files[0], caption=caption)
        caption = client.getstrings(STRINGS)["dfile"]
        await client.bot.send_file(client.BACKFILES, files[1], caption=caption)

client.scheduler.add_job(sendfiles, "cron", hour="*/6")
