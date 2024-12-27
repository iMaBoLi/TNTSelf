from . import client
from .bot import bot
from TNTSelf import functions
from telethon import __version__
import platform
import asyncio
import glob
import os

client.add_coustom_vars()
client.functions = functions

client.LOGS.info("• Installing Plugins ...")
PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
notplugs = client.functions.load_plugins(PLUGINS)
installed = len(PLUGINS) - len(notplugs)
client.LOGS.info(f"• Successfully Installed {installed} Plugin From Main Plugins!")
for plug in notplugs:
    client.LOGS.info(f"• {plug} --->  {notplugs[plug]}")

client.LOGS.info(f"• Python Version: {platform.python_version()}")
client.LOGS.info(f"• Telethon Version: {__version__}")
client.LOGS.info(f"• TNTSelf Version: {client.__version__}")
client.LOGS.info("\n----------------------------------------\n  • Starting TNTSelf Was Successful!\n----------------------------------------")

loop = asyncio.get_event_loop()
loop.run_until_complete(client.run_all_clients())
loop.run_until_complete(bot.run_until_disconnected())