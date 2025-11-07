from TNTSelf import client

STRINGS = {
    "files": "**{STR} The BackUp Files!**",
}

async def sendfiles():
    caption = client.getstrings(STRINGS)["files"]
    files = ["../config.json", "../TNTSELF.db"]
    await client.bot.send_file(client.BACKFILES, files)

client.scheduler.add_job(sendfiles, "cron", minute="*/30")