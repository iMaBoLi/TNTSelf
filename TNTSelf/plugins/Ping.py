from TNTSelf import client
import time

__NAME__ = "Ping"
__INFO__ = {
    "Help": "To Check Ping And Uptime!",
    "Commands": {
        "{CMD}Ping": {
            "Help": "To Get Ping And Uptime"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "ping": "**{STR} Ping:** ( `{} ms` ) \n**{STR} Uptime:** ( `{}` )",
}

@client.Command(command="Ping")
async def pingandup(event):
    start = time.time()
    await event.edit("`• P o n g . . .`")
    end = time.time()
    ping = round((end - start) * 1000, 2)
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    await event.edit(client.getstrings(STRINGS)["ping"].format(ping, uptime))

async def checklinux():
    await client.functions.runcmd("ls")
    await client.functions.request("https://google.com")
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    errortext = f"**• Self Checked!**\n\n**• Uptime:** ( `{uptime}` )"
    await client.bot.send_message(client.REALM, errortext)
    
client.scheduler.add_job(checklinux, "cron", minute="*/5")