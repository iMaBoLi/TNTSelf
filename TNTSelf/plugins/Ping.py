from TNTSelf import client
from datetime import datetime
import time

__INFO__ = {
    "Category": "Setting",
    "Name": "Ping",
    "Info": {
        "Help": "To Check Ping And Uptime!",
        "Commands": {
            "{CMD}Ping": {
                "Help": "To Get Ping And Uptime",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "ping": "🏓 **Pong!!**\n📶 **Ping:** `{}` ms\n⏳ **Uptime:** `{}`",
}

@client.Command(command="Ping")
async def pingandup(event):
    start = time.time()
    await event.edit("🏓 Pong... ")
    end = time.time()
    ping = round((end - start) * 1000, 2)
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    await event.edit(client.getstrings(STRINGS)["ping"].format(ping, uptime))