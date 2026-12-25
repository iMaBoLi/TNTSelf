from TNTSelf import client
import time
import platform

__NAME__ = "Utility"
__INFO__ = {
    "Help": "Utility commands: ping, uptime, and bot info.",
    "Commands": {
        "{CMD}Ping": {"Help": "Show latency, status, and uptime."},
        "{CMD}Uptime": {"Help": "Show bot uptime."},
        "{CMD}Info": {"Help": "Show bot and runtime information."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "ping": "**{status} Ping:** `{ping} ms`\n**Uptime:** `{uptime}`",
    "uptime": "**Uptime:** `{uptime}`",
    "info": (
        "**Bot Info**\n"
        "**Ping:** `{ping} ms`\n"
        "**Uptime:** `{uptime}`\n"
        "**Python:** `{python}`\n"
        "**Platform:** `{platform}`"
    ),
}


def _uptime_text(client):
    start = getattr(client, "START_TIME", None)
    if not start:
        return "unknown"
    return client.functions.convert_time(max(0, time.time() - start))


def _elapsed_ms(start):
    return round((time.perf_counter() - start) * 1000, 2)


def _status(ping):
    if ping < 300:
        return "🟢"
    if ping < 800:
        return "🟡"
    return "🔴"


@client.Command(command="Ping")
async def pingandup(event):
    start = time.perf_counter()
    await event.edit("**֍ `• P o n g . . .`**")
    ping = _elapsed_ms(start)
    uptime = _uptime_text(event.client)

    text = client.getstrings(STRINGS)["ping"].format(
        status=_status(ping),
        ping=ping,
        uptime=uptime,
    )
    await event.edit(text)


@client.Command(command="Uptime")
async def uptime_cmd(event):
    uptime = _uptime_text(event.client)
    text = client.getstrings(STRINGS)["uptime"].format(uptime=uptime)
    await event.edit(text)


@client.Command(command="Info")
async def info_cmd(event):
    start = time.perf_counter()
    await event.edit("**֍ `• I n f o . . .`**")
    ping = _elapsed_ms(start)
    uptime = _uptime_text(event.client)

    text = client.getstrings(STRINGS)["info"].format(
        ping=ping,
        uptime=uptime,
        python=platform.python_version(),
        platform=platform.platform(),
    )
    await event.edit(text)
