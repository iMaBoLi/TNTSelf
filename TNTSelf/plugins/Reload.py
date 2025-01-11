from TNTSelf import client
from TNTSelf import functions
from datetime import datetime
from traceback import format_exc
import importlib
import sys
import os
import glob

__INFO__ = {
    "Category": "Setting",
    "Name": "Reload",
    "Info": {
        "Help": "To Reload Self And Update To Last Version!",
        "Commands": {
            "{CMD}Reload": {
                "Help": "To Reload Self",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "reload": "**{STR} The Reload Self Was Completed!**",
    "notloads": "**{STR} Not Imported Files:**\n\n",
}

def reload_plugins():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        for handler, _ in sinclient.list_event_handlers():
            sinclient.remove_event_handler(handler)
    for handler, _ in client.bot.list_event_handlers():
        client.bot.remove_event_handler(handler)
    client.PLUGINS = sorted(glob.glob("TNTSelf/plugins/*.py"))
    files = client.PLUGINS
    client.bot.PLUGINS = sorted(glob.glob("TNTSelf/bot/*.py"))
    files += client.bot.PLUGINS
    files += glob.glob("TNTSelf/functions/*.py")
    files += glob.glob("TNTSelf/events/*.py")
    files += glob.glob("TNTSelf/*.py")
    for file in files:
        try:
            module = file.replace("/", ".").replace(".py" , "")
            if module in sys.modules:
                del sys.modules[module]
            immodule = importlib.import_module(module)
            sys.modules[module] = immodule
        except:
            client.LOGS.error(format_exc())

@client.Command(command="Reload")
async def reloadself(event):
    await event.edit(client.STRINGS["wait"])
    helpinfo = client.HELP
    commands = event.client.COMMANDS
    for sinclient in client.clients:
        sinclient = client.clients[sinclient] 
        await client._add_coustom_vars(sinclient)
    reload_plugins()
    client.functions = functions
    client.functions.add_vars()
    client.HELP = helpinfo
    event.client.COMMANDS = commands
    await event.edit(client.getstrings(STRINGS)["reload"])