from TNTSelf import client
from TNTSelf import functions
from datetime import datetime
from traceback import format_exc
import importlib
import sys
import os, gc
import glob

STRINGS = {
    "reload": "**{STR} The Reload Selfs Was Completed!**",
    "updates": "**{STR} Updates:**\n\n• `{}`"
}

async def reload_plugins():

    # ---------------- Remove Events ---------------- #

    for _, cli in client.clients.items():
        try:
            for handler, _ in cli.list_event_handlers():
                cli.remove_event_handler(handler)
        except:
            pass

    try:
        for handler, _ in client.bot.list_event_handlers():
            client.bot.remove_event_handler(handler)
    except:
        pass

    # ---------------- Clear Lists ---------------- #

    client.HELP.clear()
    client.COMMANDS.clear()

    # اگر دیکشنری دیگری داری اینجا هم پاک کن
    # client.CALLBACKS.clear()
    # client.INLINE.clear()

    # ---------------- Collect Modules ---------------- #

    modules = []

    modules += sorted(glob.glob("TNTSelf/functions/*.py"))
    modules += sorted(glob.glob("TNTSelf/events/*.py"))
    modules += sorted(glob.glob("TNTSelf/plugins/*.py"))
    modules += sorted(glob.glob("TNTSelf/plugins/games/*.py"))
    modules += sorted(glob.glob("TNTSelf/bot/*.py"))

    # ---------------- Remove Modules ---------------- #

    for name in list(sys.modules.keys()):

        if (
            name.startswith("TNTSelf.functions")
            or name.startswith("TNTSelf.events")
            or name.startswith("TNTSelf.plugins")
            or name.startswith("TNTSelf.bot")
        ):
            try:
                del sys.modules[name]
            except:
                pass

    importlib.invalidate_caches()

    gc.collect()

    # ---------------- Import Again ---------------- #

    for file in modules:

        try:

            module = (
                file.replace("\\", ".")
                    .replace("/", ".")
                    .replace(".py", "")
            )

            importlib.import_module(module)

        except Exception:
            client.LOGS.error(format_exc())

    # ---------------- Restore Vars ---------------- #

    import TNTSelf.functions as functions

    client.functions = functions

    client.functions.add_vars()

    # ---------------- Register Events Again ---------------- #

    for _, cli in client.clients.items():
        await client._add_custom_vars(cli)

    await client.setup_selfs()

@client.BotCommand(pattern="/reload", onlyadmins=True)
async def reloadself(event):

    send = await event.reply(client.STRINGS["wait"])

    update = await client.functions.runcmd("git pull")

    await send.reply(
        client.getstrings(STRINGS)["updates"].format(update[0])
    )

    await reload_plugins()

    await send.edit(
        client.getstrings(STRINGS)["reload"]
    )