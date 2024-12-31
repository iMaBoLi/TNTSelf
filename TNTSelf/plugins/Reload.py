from TNTSelf import client
from datetime import datetime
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
    "reload": "**{STR} The Reload Self In** ( `{}` ) **Completed!**",
}

def reload_plugins(files):
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        for handler, _ in sinclient.list_event_handlers():
            sinclient.remove_event_handler(handler)
    for handler, _ in client.bot.list_event_handlers():
        client.bot.remove_event_handler(handler)
    notplugs = {}
    for file in files:
        try:
            module = file.replace("/", ".").replace(".py" , "")
            if module in sys.modules:
                smodule = sys.modules[module]
                immodule = importlib.reload(smodule)
                sys.modules[module] = immodule
            else:
                immodule = importlib.import_module(module)
                sys.modules[module] = immodule
        except:
            notplugs.update({os.path.basename(file): format_exc()})
    return notplugs

@client.Command(command="Reload")
async def reloadself(event):
    start = datetime.now()
    await event.edit(client.STRINGS["wait"])
    client.PLUGINS = sorted(glob.glob(f"TNTSelf/plugins/*.py"))
    reload_plugins(client.PLUGINS)
    end = datetime.now()
    tms = (end - start).seconds
    ttaken = client.functions.convert_time(tms)
    await event.edit(client.getstrings(STRINGS)["reload"].format(ttaken))