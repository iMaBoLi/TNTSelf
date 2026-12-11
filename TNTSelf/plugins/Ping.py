import time

from TNTSelf import client

__NAME__ = "Ping"
__INFO__ = {
    "Help": "Measure the Telegram API response time.",
    "Commands": {
        "{CMD}Ping": {
            "Help": "Show only the Telegram API response time in milliseconds."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})


@client.Command(command="Ping")
async def ping(event):
    started = time.perf_counter()
    message = await event.edit("⏳ **Checking Telegram response time...**")
    latency = (time.perf_counter() - started) * 1000
    await message.edit(
        "⚡ **PONG**\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰\n"
        f"📡 **Response:** `{latency:.2f} ms`\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰"
    )
