import asyncio
import importlib
import math
import os
import random
import shlex
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Generator, List, Tuple

from pyrogram import enums
from pyrogram.types import LinkPreviewOptions

from TNTSelf.functions.registry import REGISTRY
from TNTSelf.functions.strings import hbold


def load_plugins(files: List[str]) -> dict:
    """Load plugins independently; one broken plugin never blocks the rest."""
    failures = {}
    for file in sorted(files):
        path = Path(file)
        if path.name.startswith("_") or path.name == "__init__.py":
            continue
        module_path = ".".join(path.with_suffix("").parts)
        started = time.perf_counter()
        try:
            importlib.import_module(module_path)
            REGISTRY.record_load(path.stem, path, True, started=started)
        except Exception as exc:
            REGISTRY.record_load(path.stem, path, False, f"{type(exc).__name__}: {exc}", started=started)
            failures[path.name] = {
                "path": str(path),
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
            }
    return failures


async def report_plugin_failures(bot, failures: dict, log_chat_id: int) -> bool:
    """Send plugin load errors to the configured Telegram diagnostics group."""
    if not failures:
        return True
    if not log_chat_id:
        return False

    sections = ["TNTSelf Plugin Startup Report", f"Failed Plugins: {len(failures)}"]
    for name, details in failures.items():
        error = details.get("error", "Unknown Error")
        trace = details.get("traceback", "")
        sections.append(f"\n--- {name} ---\nReason: {error}\n{trace[-2200:]}")
    report = "\n".join(sections)

    # Keep a margin below Telegram's 4096-character message limit.
    chunks_to_send = [report[i:i + 3800] for i in range(0, len(report), 3800)]
    try:
        for index, chunk in enumerate(chunks_to_send, 1):
            prefix = f"Part {index}/{len(chunks_to_send)}\n" if len(chunks_to_send) > 1 else ""
            await bot.send_message(log_chat_id, hbold(prefix + chunk), parse_mode=enums.ParseMode.HTML,
                                   link_preview_options=LinkPreviewOptions(is_disabled=True))
        return True
    except Exception:
        import logging
        logging.getLogger("TNTSelf").exception("Could not send plugin failure report")
        return False


def shuffle(items: List[Any], count: int = 5) -> List[Any]:
    for _ in range(max(0, count)):
        random.shuffle(items)
    return items


async def runcmd(cmd: str, timeout: float = 1200) -> Tuple[str, str]:
    args = shlex.split(cmd)
    if not args:
        return "", "Empty Command"
    process = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout)
    except BaseException as exc:
        # Timeout or cancellation: never leave a stuck child process behind.
        try:
            process.kill()
            await process.wait()
        except Exception:
            pass
        if isinstance(exc, asyncio.TimeoutError):
            return "", f"Command Timed Out After {timeout:g}s"
        raise
    return stdout.decode("utf-8", "replace").strip(), stderr.decode("utf-8", "replace").strip()


async def retry_async(factory, tries: int = 3, base_delay: float = 1.0, max_flood: float = 120):
    """Await ``factory()`` again after a FloodWait or a network error.

    ``factory`` must build a fresh coroutine each call, e.g. ``lambda: client.send_message(...)``.
    Only use it for calls that are safe to repeat.
    """
    from pyrogram.errors import FloodWait
    for attempt in range(1, max(1, tries) + 1):
        try:
            return await factory()
        except FloodWait as exc:
            wait = float(getattr(exc, "value", 0) or 0)
            if attempt >= tries or wait > max_flood:
                raise
            await asyncio.sleep(wait + 1)
        except (ConnectionError, TimeoutError, asyncio.TimeoutError, OSError):
            if attempt >= tries:
                raise
            await asyncio.sleep(base_delay * 2 ** (attempt - 1))


async def run_background(func: callable, *args, **kwargs) -> Any:
    return await asyncio.to_thread(func, *args, **kwargs)


def chunks(elements: List[Any], size: int) -> Generator[List[Any], None, None]:
    size = max(1, int(size))
    for index in range(0, len(elements), size):
        yield elements[index:index + size]


def chunker(elements: List[Any], sizes: List[int]) -> List[List[Any]]:
    if not sizes or any(int(size) <= 0 for size in sizes):
        raise ValueError("Sizes Must Contain Positive Integers")
    result, index, offset = [], 0, 0
    while offset < len(elements):
        size = int(sizes[index % len(sizes)])
        result.append(elements[offset:offset + size])
        offset += size
        index += 1
    return result


def reversث(mylist: List[Any]) -> List[Any]:
    return [list(reversed(item)) if isinstance(item, list) else item for item in mylist]


def convert_bytes(size_bytes: int) -> str:
    size_bytes = max(0, float(size_bytes))
    if size_bytes == 0:
        return "0B"
    units = ("B", "KB", "MB", "GB", "TB", "PB")
    index = min(int(math.log(size_bytes, 1024)), len(units) - 1)
    value = size_bytes / (1024 ** index)
    return f"{value:.2f}".rstrip("0").rstrip(".") + units[index]


def convert_time(seconds: float, strings: bool = True, ms: bool = False) -> str:
    total_seconds = max(0, int(seconds / 1000 if ms else seconds))
    if total_seconds == 0:
        return "0"
    minutes, secs = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    years, days = divmod(days, 365)
    if strings:
        parts = []
        for value, suffix in ((years, "y"), (days, "d"), (hours, "h"), (minutes, "m")):
            if value:
                parts.append(f"{value}{suffix}:")
        parts.append(f"{secs}s")
    else:
        parts = []
        for value in (years, days, hours, minutes):
            if value:
                parts.append(f"{value}:")
        parts.append(str(secs))
    return "".join(parts).rstrip(":")
