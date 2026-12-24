"""Full backups sent to the admins every 6 hours, and /restore on a replied backup file."""
import asyncio
import json
import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from TNTSelf import client
from TNTSelf.compat import Button

from .common import apply_persistent_config, audit, has_perm

KEEP_AUTO = 28                       # local copies of automatic backups (7 days)
MAX_UPLOAD = 500 * 1048576
# Copy of the deployed code, made by the Dockerfile before anything is written next to it.
SOURCE_DIR = Path("/opt/tntself-source")
# Settings of the server itself. DATABASE_URL is left out: a restore always goes into the current database.
ENV_NAMES = ("API_ID", "API_HASH", "BOT_TOKEN", "BOT_SESSION", "SESSIONS_JSON", "ADMINS", "CHANNELS", "REALM",
             "LOG_GROUP_ID", "BACKFILES", "MAX_SIZE", "MAINPATH", "DB_SSLMODE")
PENDING: dict[int, Path] = {}        # admin id -> uploaded file waiting for confirmation


def _allowed(user_id) -> bool:
    return user_id in client.ADMINS and has_perm(user_id, "database")


def _flush_all():
    for db in [client.DB, *client._databases]:
        db.flush()


def _write_zip(prefix):
    """Snapshot the database and server settings; returns (zip path, rows, users)."""
    _flush_all()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    snapshot = client.DB.backup(f"{prefix}-{stamp}.json")
    rows = json.loads(snapshot.read_text(encoding="utf-8"))["rows"]
    target = Path(tempfile.mkdtemp()) / f"tntself-{prefix}-{stamp}.zip"
    env = {name: os.environ[name] for name in ENV_NAMES if os.environ.get(name)}
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(snapshot, "database.json")
        archive.writestr("env.json", json.dumps(env, ensure_ascii=False, indent=2))
        archive.writestr("info.json", json.dumps({"version": client.__version__, "created_at": int(time.time())}))
        if Path("TNT.log").is_file():
            archive.write("TNT.log", "TNT.log")
        for file in sorted(SOURCE_DIR.rglob("*")):
            if file.is_file():
                archive.write(file, Path("source") / file.relative_to(SOURCE_DIR))
    for old in sorted(client.DB.backup_dir().glob("auto-*.json"))[:-KEEP_AUTO]:
        old.unlink(missing_ok=True)
    return target, len(rows), len({row[0] for row in rows})


async def send_backup(admins, prefix="auto"):
    """Create one backup and send it to every admin in ``admins``; returns how many received it."""
    path, rows, users = await asyncio.to_thread(_write_zip, prefix)
    caption = (f"**֍ 💾 TNTSelf Backup** ( `{client.__version__}` )\n\n"
               f"Date: `{time.strftime('%Y-%m-%d %H:%M')}`\nRows: `{rows}` · Accounts: `{users}`\n\n"
               "Reply `/restore` To This File To Restore It.\nThe Deployed Source Code Is In The `source` Folder.\n⚠️ It Contains Sessions And Tokens, Keep It Private.")
    sent = 0
    try:
        for admin in admins:
            try:
                await client.bot.send_document(admin, str(path), caption=caption)
                sent += 1
            except Exception:
                client.LOGS.warning("Could not send the backup to admin %s", admin, exc_info=True)
    finally:
        shutil.rmtree(path.parent, ignore_errors=True)
    return sent


async def auto_backup():
    try:
        await send_backup([uid for uid in client.ADMINS if _allowed(uid)])
    except Exception:
        client.LOGS.exception("Automatic backup failed")


@client.BotCommand(pattern=r"/backup", onlyadmins=True)
async def backup_now(event):
    if not _allowed(event.sender_id):
        return await event.reply("**֍ ⛔ You Do Not Have Access To The Database.**")
    wait = await event.reply("**֍ Creating The Backup...**")
    sent = await send_backup([event.sender_id], "manual")
    audit(event.sender_id, "db_backup", "manual")
    if sent:
        return await wait.delete()
    await wait.edit("**֍ The Backup Could Not Be Sent. Check The Logs.**")


@client.BotCommand(pattern=r"/restore", onlyadmins=True)
async def restore_command(event):
    admin = event.sender_id
    if not _allowed(admin):
        return await event.reply("**֍ ⛔ You Do Not Have Access To The Database.**")
    reply = await event.get_reply_message()
    document = getattr(reply, "document", None)
    if not document or not str(document.file_name or "").lower().endswith((".zip", ".json")):
        return await event.reply("**֍ Reply `/restore` To A Backup File ( `.zip` Or `.json` ).**")
    if int(document.file_size or 0) > MAX_UPLOAD:
        return await event.reply("**֍ The File Is Too Large.**")
    wait = await event.reply("**֍ Reading The Backup...**")
    target = client.DB.backup_dir() / f"restore-{admin}.upload"
    try:
        await reply.download(file_name=str(target))
        payload = await asyncio.to_thread(client.DB.read_backup, target.name)
    except Exception as exc:
        target.unlink(missing_ok=True)
        return await wait.edit(f"**֍ This File Cannot Be Restored:** `{type(exc).__name__}: {exc}`")
    PENDING[admin] = target
    created = payload.get("created_at")
    date = time.strftime("%Y-%m-%d %H:%M", time.localtime(created)) if created else "-"
    rows = payload["rows"]
    await wait.edit(
        f"**֍ Restore Backup**\n\nDate: `{date}`\nRows: `{len(rows)}` · Accounts: `{len({r[0] for r in rows})}`\n\n"
        "♻️ **Restore:** Saved Values Are Written Back, Newer Items Stay.\n"
        "🧹 **Exact:** The Database Becomes Exactly This File, Newer Items Are Deleted.\n\n"
        "A Backup Of The Current Data Is Sent To You First.",
        buttons=[[Button.inline("♻️ Restore", data="BK:merge"), Button.inline("🧹 Exact", data="BK:exact")],
                 [Button.inline("❌ Cancel", data="BK:cancel")]])


@client.Callback(data=r"^BK:(merge|exact|cancel)$", onlysubs=False, onlyadmins=True)
async def restore_confirm(event):
    admin, action = event.sender_id, str(event.data_match.group(1))
    if not _allowed(admin):
        return await event.answer("⛔ You Do Not Have Access To The Database.", show_alert=True)
    # Taken before the first await, so a double tap restores once.
    target = PENDING.pop(admin, None)
    if not target or not target.is_file():
        return await event.edit("**֍ This Request Has Expired. Send /restore Again.**")
    try:
        if action == "cancel":
            return await event.edit("**֍ Cancelled. Nothing Was Changed.**")
        await event.edit("**֍ Restoring...**")
        if not await send_backup([admin], "pre-restore"):
            return await event.edit("**֍ The Safety Backup Could Not Be Sent, Nothing Was Changed.**")
        await asyncio.to_thread(_flush_all)
        applied = await asyncio.to_thread(client.DB.restore, target.name, True, action == "exact")
        for db in client._databases:
            db.load_cache()
        apply_persistent_config()
        audit(admin, "db_restore", action)
        await event.edit(f"**֍ ✅ Restored** `{applied}` **Rows.**\n\nRestart The Bot So All Selfs Use The Restored Data.",
                         buttons=[[Button.inline("🔁 Restart Bot", data="AD:sys:restart")]])
    except Exception as exc:
        client.LOGS.exception("Restore failed")
        await event.edit(f"**֍ Restore Failed:** `{type(exc).__name__}: {exc}`")
    finally:
        target.unlink(missing_ok=True)


client.scheduler.add_job(auto_backup, "cron", hour="0,6,12,18", minute=0, id="bot_auto_backup",
                         replace_existing=True, max_instances=1, coalesce=True, misfire_grace_time=3600)
