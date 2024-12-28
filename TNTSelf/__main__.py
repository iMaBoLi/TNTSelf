from . import client
from TNTSelf import functions
from telethon import __version__
import platform
import asyncio
import sys

client.add_coustom_vars()
client.functions = functions

client.LOGS.info("• Installing Self Plugins ...")
notplugs = client.functions.load_plugins(client.PLUGINS)
installed = len(client.PLUGINS) - len(notplugs)
client.LOGS.info(f"• Successfully Installed {installed} Plugin From Main Plugins!")
for plug in notplugs:
    client.LOGS.info(f"• {plug} --->  {notplugs[plug]}")

client.LOGS.info(f"• Python Version: {platform.python_version()}")
client.LOGS.info(f"• Telethon Version: {__version__}")
client.LOGS.info(f"• TNTSelf Version: {client.__version__}")
client.LOGS.info("\n----------------------------------------\n  • Starting TNTSelf Was Successful!\n----------------------------------------")

async def send_setup(sinclient):
    message = client.STRINGS["setup"].format(client.functions.mention(sinclient.me), client.functions.mention(sinclient.bot.me), client.__version__)
    try:
        await sinclient.bot.send_message(sinclient.REALM, message)
    except:
        try:
            await sinclient.bot.send_message(sinclient.me.id, message)
        except:
            pass

for sinclient in client.clients:
    sinclient.loop.run_until_complete(send_setup(sinclient))

asyncio.run(client.run_all_clients())
client.LOGS.info("\n----------------------------------------\n  • Starting TNTSelf Was Successful!\n----------------------------------------")

sys.exit()