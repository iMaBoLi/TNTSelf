import asyncio
import platform

from telethon import __version__ as telethon_version

from TNTSelf import client, config
from TNTSelf import functions


async def _load_and_report(files, label):
    failures = functions.load_plugins(files)
    loaded = len(files) - len(failures)
    client.LOGS.info("%s plugins loaded: %s; failed: %s", label, loaded, len(failures))
    if failures:
        for name, details in failures.items():
            client.LOGS.error("Plugin %s failed: %s", name, details["error"])
        await functions.report_plugin_failures(
            client.bot,
            {f"{label}/{name}": details for name, details in failures.items()},
            config.LOG_GROUP_ID or config.REALM,
        )
    return failures


async def setup_selfs():
    try:
        info = await client.bot.get_me()
        client.bot.me = info
        users = "".join(f"**•** `{userid}`\n" for userid in client.clients)
        message = client.STRINGS["setup"].format(
            client.functions.mention(info), users, client.__version__
        )
        target = config.REALM or info.id
        await client.bot.send_message(target, message)
    except Exception:
        client.LOGS.exception("Could not send startup message")


async def main():
    client.functions = functions
    client.LOGS.info("Starting TNTSelf %s", client.__version__)
    client.LOGS.info("Python %s | Telethon %s", platform.python_version(), telethon_version)

    # Connect the main bot first: it is also the diagnostics transport.
    await client.bot.start()
    client.LOGS.info("Main bot connected")

    await client.create_clients()
    if not client.clients:
        client.LOGS.warning("No user sessions connected; check SESSIONS_JSON")

    await functions.add_vars()
    await client.add_custom_vars()

    main_failures = await _load_and_report(client.PLUGINS, "User")
    bot_failures = await _load_and_report(client.bot.PLUGINS, "Bot")

    await setup_selfs()
    client.scheduler.start()
    client.LOGS.info(
        "Startup complete | user plugins failed=%s | bot plugins failed=%s",
        len(main_failures), len(bot_failures)
    )

    try:
        await client._run_all_clients()
    finally:
        if client.scheduler.running:
            client.scheduler.shutdown(wait=False)
        await client.close()


if __name__ == "__main__":
    try:
        client.LOOP.run_until_complete(main())
    except KeyboardInterrupt:
        client.LOGS.info("Shutdown requested")
    except Exception:
        client.LOGS.exception("Fatal startup/runtime error")
        raise
    finally:
        if not client.LOOP.is_closed():
            client.LOOP.close()
