import time

from TNTSelf import client

__NAME__ = "Ping"
__INFO__ = {
    "Help": "Check the Telegram API response time and the userbot uptime.",
    "Commands": {
        "{CMD}Ping": {
            "Help": "Show the current response time and userbot uptime."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "ping": (
        "⚡ **{STR} PING**\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰\n"
        "📡 **{STR} RESPONSE:**  `{ping} ms`\n"
        "⏱ **{STR} UPTIME:**  `{uptime}`\n"
        "🟢 **{STR} STATUS:**  `Online`\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰"
    ),
    "checking": "⏳ **{STR} Checking Telegram connection...**",
}


@client.Command(command="Ping")
async def pingandup(event):
    started = time.perf_counter()
    message = await event.edit(client.getstrings(STRINGS)["checking"])
    latency = (time.perf_counter() - started) * 1000

    start_time = getattr(event.client, "START_TIME", time.time())
    uptime_seconds = max(0, time.time() - float(start_time))
    uptime = client.functions.convert_time(uptime_seconds)

    text = client.getstrings(STRINGS)["ping"].format(
        ping=f"{latency:.2f}",
        uptime=uptime,
    )
    await message.edit(text)
