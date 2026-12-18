"""Event-loop watchdog.

A blocking call inside a handler freezes the single asyncio loop, so every user
stops getting answers. This module detects that and recovers automatically:
  * a heartbeat task on the loop updates a timestamp every second;
  * a daemon thread (not affected by the loop) checks the timestamp;
  * after WATCHDOG_WARN seconds of silence it logs the stack that is blocking the loop;
  * after WATCHDOG_KILL seconds it exits the process so the platform restarts it.
Environment: WATCHDOG_WARN (default 15), WATCHDOG_KILL (default 90, 0 disables the restart).
"""
import asyncio
import concurrent.futures
import os
import sys
import threading
import time
import traceback

from TNTSelf import client


def _env(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def setup_executor(loop, workers=64):
    """Give asyncio.to_thread enough threads so slow jobs never starve each other."""
    loop.set_default_executor(concurrent.futures.ThreadPoolExecutor(max_workers=workers, thread_name_prefix="tnt"))


def start(loop):
    warn = _env("WATCHDOG_WARN", 15)
    kill = _env("WATCHDOG_KILL", 90)
    state = {"beat": time.monotonic(), "warned": False}
    main_id = threading.main_thread().ident

    async def heartbeat():
        while True:
            state["beat"] = time.monotonic()
            state["warned"] = False
            await asyncio.sleep(1)

    def monitor():
        while True:
            time.sleep(2)
            lag = time.monotonic() - state["beat"]
            if lag >= warn and not state["warned"]:
                state["warned"] = True
                frame = sys._current_frames().get(main_id)
                stack = "".join(traceback.format_stack(frame)[-8:]) if frame else "unknown"
                client.LOGS.error("Event loop blocked for %.0fs. Blocking code:\n%s", lag, stack)
            if kill and lag >= kill:
                client.LOGS.critical("Event loop blocked for %.0fs, restarting process", lag)
                os._exit(1)

    loop.create_task(heartbeat())
    threading.Thread(target=monitor, name="tnt-watchdog", daemon=True).start()
    client.LOGS.info("Watchdog started (warn=%ss, restart=%ss)", warn, kill or "off")
