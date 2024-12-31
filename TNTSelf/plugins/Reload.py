from TNTSelf import client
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
    "reload": "**{STR} The Reload Self In** ( `{}` ) **Completed!**",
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
    files += glob.glob("TNTSelf/functions/*.py")
    files += glob.glob("TNTSelf/events/*.py")
    files += glob.glob("TNTSelf/*.py")
    notloads = []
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
            client.LOGS.error(format_exc())
            notloads.append(file)
    for module in sys.modules:
        try:
            smodule = sys.modules[module]
            immodule = importlib.reload(smodule)
            sys.modules[module] = immodule
        except:
            pass
    return notloads

@client.Command(command="Reload")
async def reloadself(event):
    start = datetime.now()
    await event.edit(client.STRINGS["wait"])
    notloads = reload_plugins()
    end = datetime.now()
    tms = (end - start).seconds
    ttaken = client.functions.convert_time(tms)
    await event.edit(client.getstrings(STRINGS)["reload"].format(ttaken))
    if notloads:
        notlist = ""
        for nload in notloads:
            notlist += f"**•** `{nload}`\n"
        await event.reply(client.getstrings(STRINGS)["notloads"].format(notlist))