import platform
import time

from TNTSelf import client

__NAME__ = "Info"
__INFO__ = {
    "Help": "Show Userbot Runtime And Device Information.",
    "Commands": {
        "{CMD}Info": {
            "Help": "Show Uptime, Platform, Python Version And Connected Account Status."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})


@client.Command(command="Info")
async def info(event):
    started = float(getattr(event.client, "START_TIME", time.time()))
    uptime = client.functions.convert_time(max(0, time.time() - started))
    me = getattr(event.client, "me", None)
    account = getattr(me, "first_name", "Unknown")
    await event.edit(
        "**֍ SELF INFORMATION**\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰\n"
        f"**֍ Account:** `{account}`\n"
        f"**֍ ID:** `{event.client.me.id}`\n"
        f"**֍ Uptime:** `{uptime}`\n"
        f"**֍ Platform:** `{platform.system()} {platform.release()}`\n"
        f"**֍ Python:** `{platform.python_version()}`\n"
        "**֍ Status:** `Online`\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰"
    )
