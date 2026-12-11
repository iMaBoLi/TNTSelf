import gc
import importlib
import sys
from pathlib import Path
from traceback import format_exc

from TNTSelf import client, config


def _clear_handlers():
    for telegram_client in [client.bot, *client.clients.values()]:
        if not telegram_client:
            continue
        for handler, _ in list(telegram_client.list_event_handlers()):
            telegram_client.remove_event_handler(handler)


async def reload_plugins():
    """Reload event modules in a deterministic order and report isolated failures."""
    _clear_handlers()
    client.HELP.clear()
    client.COMMANDS.clear()

    prefixes = ("TNTSelf.functions", "TNTSelf.events", "TNTSelf.plugins", "TNTSelf.bot")
    for module_name in list(sys.modules):
        if module_name.startswith(prefixes) and module_name not in {
            "TNTSelf.functions.database", "TNTSelf.bot.common"
        }:
            sys.modules.pop(module_name, None)
    importlib.invalidate_caches()
    gc.collect()

    groups = [
        sorted(Path("TNTSelf/functions").glob("*.py")),
        sorted(Path("TNTSelf/events").glob("*.py")),
        sorted(Path("TNTSelf/plugins").glob("*.py")),
        sorted(Path("TNTSelf/plugins/games").glob("*.py")),
        sorted(Path("TNTSelf/bot").glob("*.py")),
    ]
    failures = {}
    for group in groups:
        for path in group:
            if path.name.startswith("_") or path.name == "common.py":
                continue
            module_name = ".".join(path.with_suffix("").parts)
            try:
                importlib.import_module(module_name)
            except Exception as exc:
                failures[module_name] = {
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": format_exc(),
                }
                client.LOGS.error("Reload failed for %s:\n%s", module_name, format_exc())

    if failures:
        await client.functions.report_plugin_failures(
            client.bot, failures, config.LOG_GROUP_ID or config.REALM
        )
    return failures


@client.BotCommand(pattern=r"/reload", onlyadmins=True)
async def reloadself(event):
    message = await event.reply("⏳ در حال بارگذاری مجدد ماژول‌ها...")
    failures = await reload_plugins()
    if failures:
        await message.edit(f"⚠️ بارگذاری انجام شد؛ {len(failures)} ماژول خطا داشتند. گزارش به گروه لاگ ارسال شد.")
    else:
        await message.edit("✅ ماژول‌ها با موفقیت بارگذاری مجدد شدند.")
