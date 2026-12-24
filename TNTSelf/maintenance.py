"""Background upkeep jobs, started once with the scheduler.

* cleanup_temp: removes old leftovers (failed downloads, half-made media) from MAINPATH.
* send_error_digest: one daily summary of runtime errors (grouped, with counts) to LOG_GROUP_ID.
Environment: ERROR_DIGEST_HOUR (default 9), ERROR_DIGEST=0 disables, TEMP_MAX_AGE_HOURS (default 6), TEMP_CLEAN_INTERVAL_MIN (default 30), TEMP_CLEAN=0 disables.
"""
import asyncio
import os
import time

from TNTSelf import client, config
from TNTSelf.functions.strings import hbold

KEEP_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".session", ".env")


def _env(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def _clean_dir(root, max_age):
    """Delete files older than max_age seconds, then empty folders. Returns (files, bytes)."""
    removed = freed = 0
    cutoff = time.time() - max_age
    for folder, _, names in os.walk(root, topdown=False):
        for name in names:
            if name.lower().endswith(KEEP_SUFFIXES):
                continue
            path = os.path.join(folder, name)
            try:
                info = os.stat(path)
                if info.st_mtime < cutoff:
                    os.remove(path)
                    removed += 1
                    freed += info.st_size
            except OSError:
                continue
        if folder != root:
            try:
                os.rmdir(folder)  # only succeeds when empty
            except OSError:
                pass
    return removed, freed


async def cleanup_temp():
    root = os.path.abspath(config.MAINPATH)
    if not os.path.isdir(root):
        return
    try:
        removed, freed = await asyncio.to_thread(_clean_dir, root, _env("TEMP_MAX_AGE_HOURS", 6) * 3600)
        if removed:
            client.LOGS.info("Temp cleanup: removed %s files (%.1f MB)", removed, freed / 1048576)
    except Exception:
        client.LOGS.exception("Temp cleanup failed")


async def send_error_digest():
    """Post one summary of the errors seen since the last digest to the log group."""
    from TNTSelf.functions.registry import REGISTRY
    items = REGISTRY.drain_digest()
    if not items:
        return
    total = sum(n for _, _, n in items)
    lines = [f"TNTSelf Daily Error Report: {total} Errors, {len(items)} Kinds", ""]
    for plugin, error, count in items[:25]:
        lines.append(f"{count}x [{plugin}] {error}")
    if len(items) > 25:
        lines.append(f"... And {len(items) - 25} More Kinds")
    text = "\n".join(lines)[:3900]
    try:
        from pyrogram import enums
        await client.bot.send_message(config.LOG_GROUP_ID or config.REALM, hbold(text), parse_mode=enums.ParseMode.HTML)
    except Exception:
        client.LOGS.exception("Could not send the daily error report")


def setup():
    """Register the jobs on client.scheduler (call before scheduler.start())."""
    if os.environ.get("TEMP_CLEAN", "1") != "0":
        client.scheduler.add_job(
            cleanup_temp, "interval", minutes=max(1, _env("TEMP_CLEAN_INTERVAL_MIN", 30)),
            id="tnt-temp-cleanup", replace_existing=True, max_instances=1, coalesce=True,
        )
    if os.environ.get("ERROR_DIGEST", "1") != "0":
        client.scheduler.add_job(
            send_error_digest, "cron", hour=int(_env("ERROR_DIGEST_HOUR", 9)), minute=0,
            id="tnt-error-digest", replace_existing=True, max_instances=1, coalesce=True,
        )
