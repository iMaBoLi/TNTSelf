from TNTSelf import client
from datetime import datetime
import time
import sys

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
    "EN": {
        "ping": "**{STR} PonG!!** ( `{}` )\n**{STR} UpTime:** ( `{}` )",
    },
    "FA": {
        "ping": "**{STR} پونگ!!** ( `{}` )\n**{STR} آپ تایم:** ( `{}` )",
    },
}

@client.Command(command="Ping")
async def pingandup(event):
    start = datetime.now()
    await event.edit(client.STRINGS["wait"])
    end = datetime.now()
    tms = (end - start).microseconds / 1000
    ping = round(tms / 3, 2)
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    await event.edit(event.client.GET_STRINGS(STRINGS)["ping"].format(ping, uptime))