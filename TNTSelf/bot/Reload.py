import importlib
import sys
from traceback import format_exc

from TNTSelf import client, config
from TNTSelf.functions.i18n import localize_bot_text


async def reload_plugins():
    """Re-register bot and userbot handlers after safely rebuilding modules."""
    for telegram_client in [client.bot, *client.clients.values()]:
        if not telegram_client:
            continue
        for handler, _ in list(telegram_client.list_event_handlers()):
            telegram_client.remove_event_handler(handler)

    client.HELP.clear()
    client.COMMANDS.clear()
    client._command_handlers.clear()
    client._event_handlers.clear()

    prefixes = ("TNTSelf.events", "TNTSelf.functions", "TNTSelf.plugins", "TNTSelf.bot")
    for module_name in list(sys.modules):
        if module_name.startswith(prefixes) and module_name not in {
            "TNTSelf.functions.database", "TNTSelf.bot.common"
        }:
            sys.modules.pop(module_name, None)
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
    message = await event.reply(localize_bot_text("⏳ Reloading modules..."))
    failures = await reload_plugins()
    if failures:
        await message.edit(
            localize_bot_text(f"⚠️ Reload completed, but {len(failures)} module(s) failed. Details were sent to the log group.")
        )
    else:
        await message.edit(localize_bot_text("✅ Modules reloaded successfully."))
