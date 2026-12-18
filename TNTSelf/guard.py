"""Hard time limit for event handlers.

Each handler occupies one dispatcher worker while it runs. A handler that never
returns (a stuck download, a hung subprocess, a dead connection) would hold its
worker forever, and enough of them leave the bot deaf. Every handler is run
through ``guarded`` so it is cancelled after HANDLER_TIMEOUT seconds and the
worker is freed. Environment: HANDLER_TIMEOUT (default 1800, 0 disables).
"""
import asyncio
import os


def _timeout():
    try:
        return float(os.environ.get("HANDLER_TIMEOUT", 1800))
    except ValueError:
        return 1800.0


HANDLER_TIMEOUT = _timeout()


async def guarded(awaitable):
    if HANDLER_TIMEOUT <= 0:
        return await awaitable
    return await asyncio.wait_for(awaitable, HANDLER_TIMEOUT)
