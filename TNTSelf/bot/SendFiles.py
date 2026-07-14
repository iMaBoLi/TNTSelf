from TNTSelf import client
from pathlib import Path
from zoneinfo import ZoneInfo
import time
import os

STRINGS = {
    "cfile": "**{STR} The Self Config File!**",
    "dfile": "**{STR} The Self Database File!**",
}

async def sendfiles():
    ltime = client.DB.get_key("SEND_FILES") or 0
    ntime = time.time()

    if (ntime - ltime) > 30:
        client.DB.set_key("SEND_FILES", ntime)

        files = ["../config.json", "../TNTSELF.db"]

        caption = client.getstrings(STRINGS)["cfile"]
        await client.bot.send_file(client.BACKFILES, files[0], caption=caption)

        caption = client.getstrings(STRINGS)["dfile"]
        await client.bot.send_file(client.BACKFILES, files[1], caption=caption)


client.scheduler.add_job(
    sendfiles,
    "cron",
    hour="*/6",
    timezone=ZoneInfo("Asia/Tehran")
)