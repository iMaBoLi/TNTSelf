"""Extra admin console pages: plugins (added / not added / failed), latest updates,
expiring subscriptions and a health check. Routes use ``AD2:<page>:<args>``."""
from __future__ import annotations
import asyncio

import os
import re
import subprocess
import time
from pathlib import Path

from pyrogram import errors

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.registry import REGISTRY
from TNTSelf.migrated import MIGRATED_PLUGINS
from .Menus import convert_expire
from .common import all_users, audit, banned_users
from TNTSelf.functions.strings import themed

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIRS = (ROOT / "TNTSelf" / "plugins", ROOT / "TNTSelf" / "plugins" / "games",
               ROOT / "TNTSelf" / "plugins" / "llm")
PAGE = 10


def _btn(label, route):
    return Button.inline(label, data=f"AD2:{route}")


def _home():
    return [Button.inline("🏠 Main Menu", data="AD:home")]


async def _show(event, text, buttons=None):
    text = themed(text)
    try:
        await event.edit(text if len(text) <= 4000 else text[:3980] + "\n…", buttons=buttons)
    except errors.MessageNotModified:
        pass


def _pages(items, page):
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = min(max(0, page), pages - 1)
    return items[page * PAGE:(page + 1) * PAGE], page, pages


def _pager(prefix, page, pages):
    if pages <= 1:
        return []
    row = []
    if page > 0:
        row.append(_btn("⬅️ Prev", f"{prefix}:{page - 1}"))
    row.append(Button.inline(f"{page + 1}/{pages}", data="BotEmpty:page"))
    if page < pages - 1:
        row.append(_btn("Next ➡️", f"{prefix}:{page + 1}"))
    return [row]


def all_plugin_files() -> dict[str, Path]:
    found = {}
    for folder in PLUGIN_DIRS:
        if folder.is_dir():
            for path in sorted(folder.glob("*.py")):
                if not path.name.startswith("_"):
                    found[path.stem] = path
    return found


def added_names() -> list[str]:
    files = all_plugin_files()
    return sorted(name for name in MIGRATED_PLUGINS if name in files)


def not_added_names() -> list[str]:
    return sorted(name for name in all_plugin_files() if name not in set(MIGRATED_PLUGINS))


def _icon(name):
    record = REGISTRY.records.get(name)
    if record is None:
        return "⚪️"
    return {"loaded": "🟢", "failed": "🔴"}.get(record.status, "⚪️") + ("⚠️" if record.runtime_errors else "")


# ------------------------------------------------------------------ plugins
async def p_pl(event):
    files = all_plugin_files()
    added, missing = added_names(), not_added_names()
    failed = [r for r in REGISTRY.records.values() if r.status == "failed"]
    erroring = [r for r in REGISTRY.records.values() if r.runtime_errors]
    text = (
        "**֍ Plugins**\n\n"
        f"📁 Plugin Files: `{len(files)}`\n"
        f"✅ Added (Loaded At Startup): `{len(added)}`\n"
        f"➕ Not Added: `{len(missing)}`\n"
        f"❌ Failed To Load: `{len(failed)}`\n"
        f"⚠️ With Runtime Errors: `{len(erroring)}`"
    )
    await _show(event, text, [
        [_btn("✅ Added Plugins", "pa:0"), _btn("➕ Not Added Plugins", "pn:0")],
        [_btn("❌ Failed Plugins", "pf:0"), _btn("⚠️ Runtime Errors", "pe:0")],
        [_btn("🆕 Latest Updates", "up"), _btn("♻️ Reload Plugins", "rl")],
        _home(),
    ])


async def _plugin_list(event, title, names, prefix, page, empty):
    chunk, page, pages = _pages(names, int(page))
    buttons = [[_btn(f"{_icon(n)} {n}", f"pd:{n}:{prefix}")] for n in chunk]
    buttons += _pager(prefix, page, pages)
    buttons.append([_btn("🔌 Plugins", "pl"), *_home()])
    await _show(event, f"{title} — `{len(names)}`\n" + ("" if names else f"\n{empty}") +
                ("\n🟢 Loaded · 🔴 Failed · ⚠️ Runtime Errors · ⚪️ No Record" if names else ""), buttons)


async def p_pa(event, page="0"):
    await _plugin_list(event, "**֍ Added Plugins**", added_names(), "pa", page, "None.")


async def p_pn(event, page="0"):
    await _plugin_list(event, "**֍ Not Added Plugins**\n_Files That Exist But Are Not In The Startup List "
                       "(migrated.py), So They Are Not loaded._", not_added_names(), "pn", page, "Every Plugin Is Added.")


async def p_pf(event, page="0"):
    names = sorted(r.name for r in REGISTRY.records.values() if r.status == "failed")
    await _plugin_list(event, "**֍ Failed Plugins**", names, "pf", page, "No Plugin Failed To Load.")


async def p_pe(event, page="0"):
    names = [r.name for r in sorted(REGISTRY.records.values(), key=lambda r: -r.runtime_errors) if r.runtime_errors]
    await _plugin_list(event, "**֍ Plugins With Runtime Errors**", names, "pe", page, "No Runtime Errors.")


async def p_pd(event, name, back="pa"):
    files = all_plugin_files()
    path = files.get(name)
    record = REGISTRY.records.get(name)
    lines = [f"**֍ {name}**\n"]
    lines.append("Status: " + ("✅ Added" if name in MIGRATED_PLUGINS else "➕ Not Added (Not Loaded)"))
    if path:
        stat = path.stat()
        lines.append(f"File: `{path.relative_to(ROOT)}` · `{stat.st_size / 1024:.1f} KB`")
        try:
            lines.append(f"Lines: `{sum(1 for _ in path.open(encoding='utf-8', errors='ignore'))}`")
        except OSError:
            pass
    if record:
        lines.append(f"Load: `{record.status}` · `{record.load_ms} ms`")
        lines.append(f"Commands Registered: `{len(record.commands)}`")
        if record.error:
            lines.append(f"\n❌ `{record.error[:300]}`")
        if record.runtime_errors:
            lines.append(f"\n**֍ Runtime Errors:** `{record.runtime_errors}`\n`{record.last_runtime_error[-300:]}`")
    help_name = next((k for k, v in client.HELP.items() if v is not None and k.replace(" ", "").lower() == name.lower()), None)
    if help_name:
        info = client.HELP[help_name]
        lines.append(f"\n📖 {info.get('Help', '')[:200]}")
        lines.append("Commands: " + ", ".join(f"`{c.replace('{CMD}', '')[:30]}`" for c in list(info.get('Commands', {}))[:8]))
    await _show(event, "\n".join(lines), [[_btn("⬅️ Back", f"{back}:0"), *_home()]])


async def p_rl(event):
    from .Reload import reload_plugins
    await event.answer("Reloading…")
    failures = await reload_plugins()
    audit(event.sender_id, "reload", len(failures))
    await _show(event, f"♻️ Reloaded. Failed Modules: `{len(failures)}`\n" + "\n".join(f"• `{k}`" for k in failures),
                [[_btn("🔌 Plugins", "pl"), *_home()]])


# ------------------------------------------------------------ latest updates
def _git_log(limit=12):
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "log", f"-{limit}", "--date=format:%Y-%m-%d", "--pretty=format:%ad|%h|%s"],
            capture_output=True, text=True, timeout=8, check=True,
        ).stdout
    except Exception:
        return []
    rows = []
    for line in out.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3 and not parts[2].lower().startswith("merge"):
            rows.append(tuple(parts))
    return rows


def _changelog(limit=12):
    path = ROOT / "CHANGELOG.md"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = re.match(r"^[-*]\s*(\d{4}-\d{2}-\d{2})\s*[:|-]?\s*(.+)$", line.strip())
        if match:
            rows.append((match.group(1), "", match.group(2)))
    return rows[:limit]


async def p_up(event):
    lines = [f"**֍ Latest Updates**\n\n**֍ Version:** `{client.__version__}`"]
    sha = os.environ.get("RAILWAY_GIT_COMMIT_SHA", "")[:7]
    message = (os.environ.get("RAILWAY_GIT_COMMIT_MESSAGE") or "").splitlines()
    if sha:
        lines.append(f"**֍ Deployed Commit:** `{sha}`" + (f" — {message[0][:90]}" if message else ""))
    rows = await asyncio.to_thread(_git_log) or await asyncio.to_thread(_changelog)
    lines.append("")
    if rows:
        for date, short, subject in rows:
            lines.append(f"`{date}` {('`' + short + '` ') if short else ''}{subject[:90]}")
    else:
        lines.append("No History Available Here (The Deployed Image Has No Git Data).")
    newest = sorted(((p.stat().st_mtime, n) for n, p in all_plugin_files().items()), reverse=True)[:5]
    if newest:
        lines.append("\n**֍ Recently Modified Plugin Files**")
        for mtime, name in newest:
            lines.append(f"• `{name}` — {time.strftime('%Y-%m-%d %H:%M', time.localtime(mtime))}")
    await _show(event, "\n".join(lines), [[_btn("🔄 Refresh", "up"), _btn("🔌 Plugins", "pl")], _home()])


# --------------------------------------------------------- expiring + health
async def p_ex(event, hours="72"):
    hours = int(hours) if str(hours).isdigit() else 72
    limit = hours * 60
    rows = []
    for uid, data in all_users():
        minutes = int(data.get("Expires", 0) or 0)
        if 0 < minutes <= limit:
            rows.append((minutes, uid))
    rows.sort()
    lines = [f"**֍ Expiring Within {hours}h** — `{len(rows)}` User(s)\n"]
    buttons = []
    for minutes, uid in rows[:15]:
        lines.append(f"• `{uid}` — {convert_expire(minutes)}")
        buttons.append([Button.inline(f"👤 {uid} · {convert_expire(minutes)}", data=f"AD:ud:{uid}")])
    if not rows:
        lines.append("Nobody Is About To Expire.")
    buttons.append([_btn("24h", "ex:24"), _btn("72h", "ex:72"), _btn("7d", "ex:168")])
    buttons.append(_home())
    await _show(event, "\n".join(lines), buttons)


async def p_hc(event):
    checks = []
    started = time.perf_counter()
    try:
        await client.bot.get_me()
        checks.append(f"✅ Bot API · `{(time.perf_counter() - started) * 1000:.0f} ms`")
    except Exception as exc:
        checks.append(f"❌ Bot API · {type(exc).__name__}")
    started = time.perf_counter()
    try:
        client.DB.get_key("BOT_SETTINGS")
        checks.append(f"✅ Database · `{(time.perf_counter() - started) * 1000:.1f} ms`")
    except Exception as exc:
        checks.append(f"❌ Database · {type(exc).__name__}")
    users = all_users()
    should_run = [uid for uid, d in users if d.get("Runned")]
    down = [uid for uid in should_run if not (client.clients.get(uid) and client.clients[uid].is_connected)]
    checks.append(f"{'✅' if not down else '⚠️'} Selfs: `{len(should_run) - len(down)}/{len(should_run)}` Connected")
    if down:
        checks.append("   Offline: " + ", ".join(f"`{u}`" for u in down[:10]))
    failed = [r.name for r in REGISTRY.records.values() if r.status == "failed"]
    checks.append(f"{'✅' if not failed else '❌'} Plugins Failed: `{len(failed)}`" + (f" ({', '.join(failed[:5])})" if failed else ""))
    checks.append(f"{'✅' if not REGISTRY.duplicates else '⚠️'} Duplicate Commands: `{len(REGISTRY.duplicates)}`")
    errors_total = sum(r.runtime_errors for r in REGISTRY.records.values())
    checks.append(f"{'✅' if not errors_total else '⚠️'} Runtime Errors: `{errors_total}`")
    checks.append(f"**֍ Banned Users:** `{len(banned_users())}`")
    try:
        import psutil
        checks.append(f"**֍ RAM:** `{psutil.virtual_memory().percent}%` · CPU `{psutil.cpu_percent(interval=None)}%`")
    except Exception:
        pass
    await _show(event, "**֍ Health Check**\n\n" + "\n".join(checks), [[_btn("🔄 Again", "hc")], _home()])


ROUTES = {
    "pl": p_pl, "pa": p_pa, "pn": p_pn, "pf": p_pf, "pe": p_pe, "pd": p_pd, "rl": p_rl,
    "up": p_up, "ex": p_ex, "hc": p_hc,
}
PERMS = {"pl": "system", "pa": "system", "pn": "system", "pf": "system", "pe": "system", "pd": "system", "rl": "system"}


@client.Callback(data=r"AD2:(.+)", onlysubs=False, onlyadmins=True)
async def admin_plus_router(event):
    from .common import has_perm
    parts = event.data_match.group(1).split(":")
    handler = ROUTES.get(parts[0])
    if handler is None:
        return await event.answer("Unknown Action.", show_alert=True)
    if not has_perm(event.sender_id, PERMS.get(parts[0])):
        return await event.answer("⛔ You Do Not Have Access To This Section.", show_alert=True)
    await handler(event, *parts[1:])
