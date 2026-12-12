"""Health dashboard and database backup/restore (administrators only)."""
from TNTSelf import client
from TNTSelf.functions import convert_time
from TNTSelf.functions.i18n import DEFAULT_LANGUAGE, get_language, text
from TNTSelf.functions.registry import REGISTRY

__NAME__ = "Health"
__INFO__ = {
    "Help": "Bot health dashboard (plugin status, errors, duplicate commands) and database backup/restore. (Admins only)",
    "Help_fa": "داشبورد سلامت ربات (وضعیت پلاگین‌ها، خطاها، دستورهای تکراری) و پشتیبان‌گیری/بازیابی دیتابیس. (فقط مدیران)",
    "Commands": {
        "{CMD}Health": {"Help": "Show the health report. (Admins only)", "Help_fa": "نمایش گزارش سلامت. (فقط مدیران)"},
        "{CMD}Health <Plugin>": {
            "Help": "Show status, load time and errors of one plugin. (Admins only)",
            "Help_fa": "نمایش وضعیت، زمان بارگذاری و خطاهای یک پلاگین. (فقط مدیران)",
            "Input": {"<Plugin>": "Plugin file name, e.g. Ping."},
        },
        "{CMD}DBBackup": {"Help": "Create a database backup file. (Admins only)", "Help_fa": "ساخت فایل پشتیبان دیتابیس. (فقط مدیران)"},
        "{CMD}DBBackups": {"Help": "List database backups. (Admins only)", "Help_fa": "نمایش فهرست پشتیبان‌های دیتابیس. (فقط مدیران)"},
        "{CMD}DBRestore <Name>": {
            "Help": "Restore a database backup (never deletes existing keys). (Admins only)",
            "Help_fa": "بازیابی پشتیبان دیتابیس (هیچ کلید موجودی حذف نمی‌شود). (فقط مدیران)",
            "Input": {"<Name>": "Backup file name from DBBackups."},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})


def _lang(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB)


def _report(language):
    summary = REGISTRY.summary()
    lines = [text("health.title", language), "", text(
        "health.body", language, loaded=summary["loaded"], failed=summary["failed"],
        duplicates=summary["duplicates"], runtime=summary["runtime_errors"],
        schema=client.DB.schema_version(), language=DEFAULT_LANGUAGE,
        uptime=convert_time(max(0, __import__("time").time() - client.START_TIME)))]
    failed = [r for r in REGISTRY.records.values() if r.status == "failed"]
    if failed:
        lines += ["", text("health.failed_header", language)]
        lines += [f"• `{r.name}` — {r.error[:120]}" for r in failed[:15]]
    noisy = sorted((r for r in REGISTRY.records.values() if r.runtime_errors),
                   key=lambda r: -r.runtime_errors)
    if noisy:
        lines += ["", text("health.noisy_header", language)]
        lines += [f"• `{r.name}` — {r.runtime_errors}" for r in noisy[:10]]
    if REGISTRY.duplicates:
        lines += ["", text("health.duplicates_header", language)]
        lines += [f"• `{p}` — {a} / {b}" for p, a, b in REGISTRY.duplicates[:10]]
    return "\n".join(lines)


@client.Command(command="Health( .+)?", onlyadmins=True, custom=False)
async def health(event):
    language = _lang(event)
    name = (event.text or "").partition(" ")[2].strip()
    if not name:
        return await event.edit(_report(language))
    record = REGISTRY.records.get(name) or next(
        (r for r in REGISTRY.records.values() if r.name.lower() == name.lower()), None)
    if record is None:
        return await event.edit(text("health.plugin_missing", language, name=name[:50]))
    await event.edit(text(
        "health.plugin", language, name=record.name, status=record.status, ms=record.load_ms,
        commands=len(record.commands), errors=record.runtime_errors,
        error=(record.error or record.last_runtime_error)[:300]))


@client.Command(command="DBBackup", onlyadmins=True)
async def dbbackup(event):
    language = _lang(event)
    try:
        path = client.DB.backup()
        await event.edit(text("backup.created", language, name=path.name))
    except Exception as exc:
        client.LOGS.exception("Database backup failed")
        await event.edit(text("backup.failed", language, reason=type(exc).__name__))


@client.Command(command="DBBackups", onlyadmins=True)
async def dbbackups(event):
    language = _lang(event)
    names = client.DB.list_backups()
    if not names:
        return await event.edit(text("backup.empty", language))
    await event.edit(text("backup.list", language, items="\n".join(f"• `{n}`" for n in names[-20:])))


@client.Command(command="DBRestore ([\\w.\\-]+)", onlyadmins=True, custom=False, userid=False)
async def dbrestore(event):
    language = _lang(event)
    name = (event.text or "").partition(" ")[2].strip()
    if not name:
        return await event.edit(text("backup.usage", language, usage=f"{client.CMD}DBRestore <Name>"))
    try:
        rows = client.DB.restore(name)
        await event.edit(text("backup.restored", language, name=name, rows=rows))
    except Exception as exc:
        client.LOGS.exception("Database restore failed")
        await event.edit(text("backup.failed", language, reason=type(exc).__name__))
