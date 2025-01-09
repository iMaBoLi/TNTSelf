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
    "ping": "**{STR} PonG!!** ( `{}` )\n**{STR} UpTime:** ( `{}` )",
}

@client.Command(command="Ping")
async def ping(event):
    start = datetime.now()
    await event.edit(client.STRINGS["wait"])
    end = datetime.now()
    tms = (end - start).microseconds / 1000
    ping = round(tms / 3, 2)
    uptime = time.time() - client.START_TIME
    uptime = client.functions.convert_time(uptime)
    await event.edit(client.getstrings(STRINGS)["ping"].format(ping, uptime))
    
from telethon import events, types

@client.on(events.Raw(types.FoundStory))
async def rawhandler(update):
    file = "FoundUpdate.txt"
    open(file, "w").write(str(update))
    await client.bot.send_file(client.REALM, file)
    
@client.on(events.Raw(types.StoryItem))
async def rawhandler(update):
    file = "ItemUpdate.txt"
    open(file, "w").write(str(update))
    await client.bot.send_file(client.REALM, file)