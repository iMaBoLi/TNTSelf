import asyncio
import platform

import pyrogram

from TNTSelf.Clients import boot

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
            client.bot, {f"{label}/{name}": item for name, item in failures.items()},
            config.LOG_GROUP_ID or config.REALM,
        )
    return failures


async def setup_selfs():
    try:
        info = client.bot.me
        users = "".join(f"• `{user_id}`\n" for user_id in client.clients)
        message = client.STRINGS["setup"].format(
            client.functions.mention(info), users, client.__version__
        )
        await client.bot.send_message(config.REALM or info.id, message)
    except Exception:
        client.LOGS.exception("Could not send startup message")


async def main():
    from TNTSelf import watchdog
    watchdog.setup_executor(asyncio.get_running_loop())
    watchdog.start(asyncio.get_running_loop())
    client.functions = functions
    client.LOGS.info("Starting TNTSelf %s", client.__version__)
    client.LOGS.info("Python %s | Kurigram %s", platform.python_version(), pyrogram.__version__)

    if config.BOT_TOKEN:
        await client.bot.start()
    else:
        await boot(client.bot, bot=True)
    client.bot.me = await client.bot.get_me()
    client.LOGS.info("Main bot connected: @%s", client.bot.me.username)

    functions.add_vars()
    # Database-backed sessions survive Railway restarts and environment changes.
    stored_sessions = client.DB.get_key("SESSIONS")
    if isinstance(stored_sessions, dict):
        config.SESSIONS.clear()
        config.SESSIONS.update(stored_sessions)
    client.sessions = config.SESSIONS

    await client.create_clients()
    if not client.clients:
        client.LOGS.warning("No user sessions connected; check SESSIONS_JSON or database")

    await client.add_custom_vars()
    main_failures = await _load_and_report(client.PLUGINS, "User")
    bot_failures = await _load_and_report(client.bot.PLUGINS, "Bot")

    await setup_selfs()
    from TNTSelf import maintenance
    maintenance.setup()
    client.scheduler.start()
    client.LOGS.info(
        "Startup complete | user plugin failures=%s | bot plugin failures=%s",
        len(main_failures), len(bot_failures)
    )
    try:
        await pyrogram.idle()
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
