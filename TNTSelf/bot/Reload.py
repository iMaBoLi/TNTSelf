from TNTSelf import client
from TNTSelf import functions
from datetime import datetime
from traceback import format_exc
import importlib
import sys
import os
import glob

STRINGS = {
    "reload": "**{STR} The Reload Selfs Was Completed!**",
    "updates": "**{STR} Updates:**\n\n• `{}`"
}

async def reload_plugins():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        for handler, _ in sinclient.list_event_handlers():
            sinclient.remove_event_handler(handler)
    for handler, _ in client.bot.list_event_handlers():
        client.bot.remove_event_handler(handler)
    client.PLUGINS = sorted(glob.glob("TNTSelf/plugins/*.py"))
    client.PLUGINS += sorted(glob.glob("TNTSelf/plugins/games/*.py"))
    files = client.PLUGINS
    client.bot.PLUGINS = sorted(glob.glob("TNTSelf/bot/*.py"))
    files += client.bot.PLUGINS
    files += glob.glob("TNTSelf/functions/*.py")
    files += glob.glob("TNTSelf/events/*.py")
    for file in files:
        try:
            module = file.replace("/", ".").replace(".py" , "")
            if module in sys.modules:
                del sys.modules[module]
            immodule = importlib.import_module(module)
            sys.modules[module] = immodule
        except:
            client.LOGS.error(format_exc())
    for sinclient in client.clients:
        sinclient = client.clients[sinclient] 
        await client._add_coustom_vars(sinclient)

@client.BotCommand(pattern="/reload", onlyadmins=True)
async def reloadself(event):
    send = await event.reply(client.STRINGS["wait"])
    update = await client.functions.runcmd("git rebase master")
    update = await client.functions.runcmd("git pull")
    await send.reply(client.getstrings(STRINGS)["updates"].format(update[0]))
    helpinfo = client.HELP
    selfcmds = client.COMMANDS
    await reload_plugins()
    client.functions = functions
    client.functions.add_vars()
    client.HELP = helpinfo
    client.COMMANDS = selfcmds
    await send.edit(client.getstrings(STRINGS)["reload"])
    await client.setup_selfs()
