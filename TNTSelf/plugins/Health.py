"""Health dashboard and database backup/restore (administrators only)."""
from TNTSelf import client
from TNTSelf.functions import convert_time
from TNTSelf.functions.registry import REGISTRY

__NAME__ = "Health"
__INFO__ = {
    "Help": "Bot health dashboard (plugin status, errors, duplicate commands) and database backup/restore. (Admins only)",
    "Commands": {
        "{CMD}Health": {"Help": "Show the health report. (Admins only)"},
        "{CMD}Health <Plugin>": {
            "Help": "Show status, load time and errors of one plugin. (Admins only)",
            "Input": {"<Plugin>": "Plugin file name, e.g. Ping."},
        },
        "{CMD}DBBackup": {"Help": "Create a database backup file. (Admins only)"},
        "{CMD}DBBackups": {"Help": "List database backups. (Admins only)"},
        "{CMD}DBRestore <Name>": {
            "Help": "Restore a database backup (never deletes existing keys). (Admins only)",
            "Input": {"<Name>": "Backup file name from DBBackups."},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})


STRINGS = {
    "backup.created": "✅ **Database backup created:** `{name}`",
    "backup.empty": "ℹ️ No backups exist yet.",
    "backup.failed": "❌ **Backup operation failed:** {reason}",
    "backup.list": "🗂 **Available backups:**\n{items}",
    "backup.restored": "✅ **Backup restored:** `{name}`\nRows applied: `{rows}`",
    "backup.usage": "⚠️ Usage: `{usage}`",
    "health.body": "🧩 Plugins: `{loaded}` loaded / `{failed}` failed\n⚠️ Duplicate commands: `{duplicates}`\n🐞 Runtime errors: `{runtime}`\n🗄 DB schema: `v{schema}`\n⏱ Uptime: `{uptime}`",
    "health.duplicates_header": "⚠️ **Duplicate commands:**",
    "health.failed_header": "❌ **Failed plugins:**",
    "health.noisy_header": "🐞 **Plugins with runtime errors:**",
    "health.plugin": "🧩 **{name}**\nStatus: `{status}`\nLoad time: `{ms} ms`\nCommands: `{commands}`\nRuntime errors: `{errors}`\n{error}",
    "health.plugin_missing": "❌ Plugin `{name}` was not found.",
    "health.title": "🩺 **Health Report**",
}


def _t(key, **values):
    return STRINGS[key].format(**values)


def _report():
    summary = REGISTRY.summary()
    lines = [_t("health.title"), "", _t("health.body", loaded=summary["loaded"], failed=summary["failed"],
        duplicates=summary["duplicates"], runtime=summary["runtime_errors"],
        schema=client.DB.schema_version(),
        uptime=convert_time(max(0, __import__("time").time() - client.START_TIME)))]
    failed = [r for r in REGISTRY.records.values() if r.status == "failed"]
    if failed:
        lines += ["", _t("health.failed_header")]
        lines += [f"• `{r.name}` — {r.error[:120]}" for r in failed[:15]]
    noisy = sorted((r for r in REGISTRY.records.values() if r.runtime_errors),
                   key=lambda r: -r.runtime_errors)
    if noisy:
        lines += ["", _t("health.noisy_header")]
        lines += [f"• `{r.name}` — {r.runtime_errors}" for r in noisy[:10]]
    if REGISTRY.duplicates:
        lines += ["", _t("health.duplicates_header")]
        lines += [f"• `{p}` — {a} / {b}" for p, a, b in REGISTRY.duplicates[:10]]
    return "\n".join(lines)


@client.Command(command="Health( .+)?", onlyadmins=True, custom=False)
async def health(event):
    name = (event.text or "").partition(" ")[2].strip()
    if not name:
        return await event.edit(_report())
    record = REGISTRY.records.get(name) or next(
        (r for r in REGISTRY.records.values() if r.name.lower() == name.lower()), None)
    if record is None:
        return await event.edit(_t("health.plugin_missing", name=name[:50]))
    await event.edit(_t("health.plugin", name=record.name, status=record.status, ms=record.load_ms,
        commands=len(record.commands), errors=record.runtime_errors,
        error=(record.error or record.last_runtime_error)[:300]))


@client.Command(command="DBBackup", onlyadmins=True)
async def dbbackup(event):
    try:
        path = client.DB.backup()
        await event.edit(_t("backup.created", name=path.name))
    except Exception as exc:
        client.LOGS.exception("Database backup failed")
        await event.edit(_t("backup.failed", reason=type(exc).__name__))


@client.Command(command="DBBackups", onlyadmins=True)
async def dbbackups(event):
    names = client.DB.list_backups()
    if not names:
        return await event.edit(_t("backup.empty"))
    await event.edit(_t("backup.list", items="\n".join(f"• `{n}`" for n in names[-20:])))


@client.Command(command="DBRestore ([\\w.\\-]+)", onlyadmins=True, custom=False, userid=False)
async def dbrestore(event):
    name = (event.text or "").partition(" ")[2].strip()
    if not name:
        return await event.edit(_t("backup.usage", usage=f"{client.CMD}DBRestore <Name>"))
    try:
        rows = client.DB.restore(name)
        await event.edit(_t("backup.restored", name=name, rows=rows))
    except Exception as exc:
        client.LOGS.exception("Database restore failed")
        await event.edit(_t("backup.failed", reason=type(exc).__name__))
