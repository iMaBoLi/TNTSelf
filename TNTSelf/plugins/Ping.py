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
    "ping": """
╭──────────────
├─ {STR} Ping   : ( `{}` ) [`{}`]
├─ {STR} Uptime : ( `{}` )
╰──────────────
""",
}

@client.Command(command="Ping")
async def pingandup(event):
    start = time.time()
    await event.edit("`• P o n g . . .`")
    end = time.time()
    ping = round((end - start) * 1000, 2)
    if ping < 100:
        picon = "🟢"
    elif ping < 300:
        picon = "🟡"
    else:
        picon = "🔴"
    uptime = time.time() - event.client.START_TIME
    uptime = client.functions.convert_time(uptime)
    await event.edit(client.getstrings(STRINGS)["ping"].format(ping, picon, uptime))