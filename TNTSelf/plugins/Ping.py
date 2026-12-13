from TNTSelf import client
import time

__NAME__ = "Ping"
__INFO__ = {
    "Help": "To Check Ping And Uptime!",
    "Help_fa": "برای بررسی پینگ و مدت فعالیت سلف‌بات.",
    "Commands": {
        "{CMD}Ping": {
            "Help": "To Get Ping And Uptime",
            "Help_fa": "دریافت پینگ و مدت فعالیت سلف‌بات."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "ping": "**{STR} PiNG:** ( `{} ms` ) {}\n**{STR} UPTiMe :** ( `{}` )",
}

@client.Command(command="Ping")
async def pingandup(event):
    start = time.time()
    await event.edit("`• P o n g . . .`")
    end = time.time()
    ping = round((end - start) * 1000, 2)
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    status = "🟢" if ping < 300 else "🟡" if ping < 800 else "🔴"
    await event.edit(client.getstrings(STRINGS)["ping"].format(ping, status, uptime))
