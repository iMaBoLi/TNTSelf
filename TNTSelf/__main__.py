from . import client
from TNTSelf import functions
from telethon import __version__
import platform
import asyncio
import sys
import glob

client.add_coustom_vars()
client.functions = functions

client.LOGS.info("• Installing Self Plugins ...")
notplugs = client.functions.load_plugins(client.PLUGINS)
installed = len(client.PLUGINS) - len(notplugs)
client.LOGS.info(f"• Successfully Installed {installed} Plugin From Main Plugins!")
for plug in notplugs:
    client.LOGS.info(f"• {plug} --->  {notplugs[plug]}")
    
client.LOGS.info("• Installing Bot Plugins ...")
notplugs = client.functions.load_plugins(client.bot.PLUGINS)
installed = len(client.bot.PLUGINS) - len(notplugs)
client.LOGS.info(f"• Successfully Installed {installed} Plugin From Bot Plugins!")
for plug in notplugs:
    client.LOGS.info(f"• {plug} --->  {notplugs[plug]}")

client.LOGS.info(f"• Python Version: {platform.python_version()}")
client.LOGS.info(f"• Telethon Version: {__version__}")
client.LOGS.info(f"• TNTSelf Version: {client.__version__}")
client.LOGS.info("\n----------------------------------------\n  • Starting TNTSelf Was Successful!\n----------------------------------------")

async def setup_selfs():
    info = await client.bot.get_me()
    setattr(client.bot, "me", info)
    users = ""
    for userid in client.clients:
        cl = client.clients[userid]
        if cl.RUBIKA:
            client.LOGS.info("• Installing Rubika Plugins ...")
            rubplugs = sorted(glob.glob(f"TNTSelf/plugins/rubika/*.py"))
            notplugs = client.functions.load_plugins(rubplugs)
            installed = len(rubplugs) - len(notplugs)
            client.LOGS.info(f"• Successfully Installed {installed} Plugin From Rubika Plugins!")
            for plug in notplugs:
                client.LOGS.info(f"• {plug} --->  {notplugs[plug]}")
        setattr(cl, "COMMANDS", client.COMMANDS)
        users += f"**•** `{userid}`\n"
    message = client.STRINGS["setup"].format(client.functions.mention(client.bot.me), users, client.__version__)
    try:
        await client.bot.send_message(client.REALM, message)
    except:
        pass

client.setup_selfs = setup_selfs
client.bot.loop.run_until_complete(setup_selfs())
client.scheduler.start()
client.run_all_clients()