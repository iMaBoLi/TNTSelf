from TNTSelf import client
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
    "ping": "**• P o n g !!**\n\n**{STR} Ping:** ( `{} ms` ) \n**{STR} Uptime:** ( `{}` )",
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