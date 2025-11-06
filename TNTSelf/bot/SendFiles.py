from TNTSelf import client

async def sendfiles():
    files = ["../config.json", "../TNTSELF.db"]
    await client.bot.send_file(client.BACKFILES, files)

client.scheduler.add_job(sendfiles, "cron", minute="*/30")