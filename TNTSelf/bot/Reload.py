import importlib
import sys
from traceback import format_exc

from TNTSelf import client, config


async def reload_plugins():
    """Re-register bot and userbot handlers after safely rebuilding modules."""
    client.clear_handlers()
    client.HELP.clear()
    client.COMMANDS.clear()

    prefixes = ("TNTSelf.events", "TNTSelf.functions", "TNTSelf.plugins", "TNTSelf.bot", "TNTSelf.panel")
    for module_name in list(sys.modules):
        if module_name.startswith(prefixes) and module_name not in {
            "TNTSelf.functions.database", "TNTSelf.bot.common"
        }:
            sys.modules.pop(module_name, None)
    # "from TNTSelf import x" reuses the package attribute, so drop it to run the module again.
    package = sys.modules["TNTSelf"]
    for name in ("panelsettings", "panelthemes"):
        if hasattr(package, name):
            delattr(package, name)
    importlib.invalidate_caches()

    # Import the package first so event decorators and shared functions are refreshed.
    import TNTSelf.functions as functions
    from TNTSelf.events.Command import Command
    from TNTSelf.events.Callback import Callback
    from TNTSelf.events.BotCommand import BotCommand
    from TNTSelf.events.Inline import Inline

    client.functions = functions
    client.Command = Command
    client.Callback = Callback
    client.BotCommand = BotCommand
    client.Inline = Inline

    user_failures = functions.load_plugins(client.PLUGINS)
    bot_failures = functions.load_plugins(client.bot.PLUGINS)
    failures = {
        **{f"user/{name}": detail for name, detail in user_failures.items()},
        **{f"bot/{name}": detail for name, detail in bot_failures.items()},
    }
    if failures:
        await functions.report_plugin_failures(
            client.bot, failures, config.LOG_GROUP_ID or config.REALM
        )
    return failures


@client.BotCommand(pattern=r"/reload", onlyadmins=True)
async def reloadself(event):
    message = await event.reply("**֍ Reloading Modules...**")
    failures = await reload_plugins()
    if failures:
        await message.edit(
            f"**֍ Reload Completed, But {len(failures)} Module(s) Failed. Details Were Sent To The Log Group.**"
        )
    else:
        await message.edit("**֍ Modules Reloaded Successfully.**")
