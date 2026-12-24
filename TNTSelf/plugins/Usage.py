"""Administrative diagnostics and server utility commands.

All commands in this module are restricted to configured administrators.
The Run and Sh commands execute code/commands on the host and must only be
used by trusted administrators.
"""
from __future__ import annotations

import asyncio
import contextlib
import html
import io
import os
import platform
import shutil
import tempfile
import time
import traceback
from pathlib import Path

import requests
from TNTSelf.functions import httpclient

from TNTSelf import client
from TNTSelf.functions import convert_bytes, convert_time

__NAME__ = "Usage"
__INFO__ = {
    "Help": "Administrator-only Diagnostics For Server Resources, Logs, Files, Network Speed And Trusted Maintenance Commands.",
    "Commands": {
        "{CMD}Usage": {"Help": "Show Server Uptime, Memory, Disk And System Information. (Admins Only)"},
        "{CMD}Logs": {"Help": "Export The Latest Application Log File. (Admins Only)"},
        "{CMD}File <Path>": {"Help": "Send A File From The Server. (Admins Only)", "Input": {"<Path>": "Path To The File."}},
        "{CMD}Run <Code>": {"Help": "Run An Asynchronous Python Snippet On The Host. (Admins Only; Trusted Operators Only)"},
        "{CMD}Ls <Path>": {"Help": "List A Directory Or Inspect A File. (Admins Only)", "Input": {"<Path>": "Optional Path."}},
        "{CMD}STest": {"Help": "Measure Server Network Latency, Download And Upload Speed. (Admins Only)"},
        "{CMD}Cat <Path>": {"Help": "Read A Text File From The Server. (Admins Only)", "Input": {"<Path>": "Path To The Text File."}},
        "{CMD}Sh <Command>": {"Help": "Run A Shell Command On The Host. (Admins Only; Trusted Operators Only)", "Input": {"<Command>": "Shell Command."}},
    },
}
client.HELP.update({__NAME__: __INFO__})

CLOUDFLARE_URL = "https://speed.cloudflare.com"
HTTP_HEADERS = {"User-Agent": "TNTSelf/1.12.0 (server diagnostics)"}


def _size(value: int | float) -> str:
    try:
        return convert_bytes(value)
    except Exception:
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024:
                return f"{amount:.2f} {unit}"
            amount /= 1024
        return f"{amount:.2f} PB"


def _duration(seconds: float) -> str:
    try:
        return convert_time(max(0, seconds))
    except Exception:
        seconds = max(0, int(seconds))
        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)
        return f"{days}d {hours}h {minutes}m {seconds}s"


def _uptime() -> str:
    started = getattr(client, "START_TIME", time.time())
    return _duration(time.time() - float(started))


async def _edit(event, text: str, **kwargs):
    try:
        return await event.edit(text, **kwargs)
    except Exception:
        return await event.respond(text, **kwargs)


async def _send_text_file(event, filename: str, content: str, caption: str, reply_to=None):
    fd, path = tempfile.mkstemp(prefix=f"{Path(filename).stem}_", suffix=Path(filename).suffix or ".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="replace") as stream:
            stream.write(str(content))
        await event.client.send_file(
            event.chat_id,
            path,
            caption=caption,
            reply_to=reply_to,
        )
    finally:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass


async def _show_output(event, title: str, output: str, limit: int = 3500):
    output = output.strip() or "No Output."
    if len(output) <= limit:
        return await _edit(
            event,
            f"<b>{html.escape(title)}</b>\n\n<pre>{html.escape(output)}</pre>",
            parse_mode="html",
        )
    await _send_text_file(event, f"{title}.txt", output, f"📄 **{title}**")
    try:
        await event.delete()
    except Exception:
        pass


def _memory_info() -> tuple[str, str]:
    try:
        values = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as stream:
            for line in stream:
                key, raw = line.split(":", 1)
                values[key] = int(raw.strip().split()[0]) * 1024
        total = values["MemTotal"]
        available = values.get("MemAvailable", values.get("MemFree", 0))
        used = max(0, total - available)
        return _size(used), _size(total)
    except (OSError, KeyError, ValueError):
        return "Unavailable", "Unavailable"


def _server_usage() -> str:
    memory_used, memory_total = _memory_info()
    disk = shutil.disk_usage(os.getcwd())
    load = "Unavailable"
    try:
        load = " / ".join(f"{item:.2f}" for item in os.getloadavg())
    except (AttributeError, OSError):
        pass
    return (
        "🖥 **SERVER OVERVIEW**\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰\n"
        f"⏱ **Uptime:**  `{_uptime()}`\n"
        f"💻 **Platform:**  `{platform.system()} {platform.release()}`\n"
        f"🐍 **Python:**  `{platform.python_version()}`\n"
        f"🧠 **Memory:**  `{memory_used} / {memory_total}`\n"
        f"💾 **Disk Used:**  `{_size(disk.used)} / {_size(disk.total)}`\n"
        f"📊 **Load Average:**  `{load}`\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰"
    )


@client.Command(command="Usage", onlyadmins=True)
async def usage(event):
    await _edit(event, _server_usage())


@client.Command(command="Logs", onlyadmins=True)
async def logs(event):
    await _edit(event, client.STRINGS["wait"])
    log_path = Path("TNT.log")
    if not log_path.is_file():
        return await _edit(event, "⚠️ **The Application Log File Is Not Available.**")
    try:
        content = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return await _edit(event, f"❌ **Could Not Read The Log File:** `{exc}`")
    await _send_text_file(event, "TNT.log.txt", content, "📄 **Application Logs**")
    try:
        await event.delete()
    except Exception:
        pass


@client.Command(command=r"File (.+)", onlyadmins=True)
async def send_file(event):
    await _edit(event, client.STRINGS["wait"])
    name = event.pattern_match.group(1).strip()
    path = Path(name).expanduser()
    if not path.is_file():
        return await _edit(event, f"⚠️ **File Not Found:** `{name}`")
    try:
        upload_options = {}
        try:
            upload_options["progress_callback"] = event.progress(upload=True)
        except Exception:
            pass
        await event.client.send_file(
            event.chat_id,
            str(path),
            caption=f"📎 **File:** `{html.escape(str(path))}`",
            **upload_options,
        )
        await event.delete()
    except Exception as exc:
        await _edit(event, f"❌ **File Upload Failed:** `{html.escape(str(exc))}`", parse_mode="html")


async def _run_python(code: str, event):
    body = "\n".join(f"    {line}" for line in code.splitlines())
    source = "async def __tnt_admin_run(event):\n" + (body or "    pass")
    namespace = dict(globals())
    exec(compile(source, "<TNTSelf-admin-run>", "exec"), namespace)
    await namespace["__tnt_admin_run"](event)


@client.Command(command=r"Run(?:\s|$)([\s\S]*)", onlyadmins=True)
async def run_code(event):
    code = (event.pattern_match.group(1) or "").strip()
    if not code:
        return await _edit(event, "✏️ **Provide Python Code To Run.**")
    message = await _edit(event, "⏳ **Executing Python Code...**")
    stdout, stderr = io.StringIO(), io.StringIO()
    error = ""
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            await asyncio.wait_for(_run_python(code, event), timeout=60)
    except asyncio.TimeoutError:
        error = "Execution Timed Out After 60 Seconds."
    except Exception:
        error = traceback.format_exc()
    output = stdout.getvalue().strip()
    details = "\n".join(part for part in (output, stderr.getvalue().strip(), error) if part)
    if not details:
        details = "Execution Completed Successfully."
    await _show_output(message, "Python Execution", details)


@client.Command(command=r"Ls ?(.*)?", onlyadmins=True)
async def list_path(event):
    await _edit(event, client.STRINGS["wait"])
    argument = (event.pattern_match.group(1) or "").strip()
    path = Path(argument or os.getcwd()).expanduser()
    if not path.exists():
        return await _edit(event, f"⚠️ **Path Not Found:** `{argument}`")
    try:
        if path.is_dir():
            rows = [f"📂 **Directory:** `{path}`", ""]
            for item in sorted(path.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.lower())):
                try:
                    if item.name == "__pycache__":
                        continue
                    if item.is_dir():
                        rows.append(f"📁 `{item.name}/`")
                    else:
                        rows.append(f"📄 `{item.name}`  ·  `{_size(item.stat().st_size)}`")
                except OSError:
                    rows.append(f"▫️ `{item.name}`")
            output = "\n".join(rows) if len(rows) > 2 else f"📂 **Directory Is Empty:** `{path}`"
        else:
            stat = path.stat()
            output = (
                "📄 **FILE DETAILS**\n"
                "⊱┈──────╌ ❈ ╌──────┈⊰\n"
                f"📍 **Path:**  `{path}`\n"
                f"💾 **Size:**  `{_size(stat.st_size)}`\n"
                f"🕒 **Modified:**  `{_duration(time.time() - stat.st_mtime)} ago`"
            )
    except PermissionError:
        return await _edit(event, "⛔ **Permission Denied While Accessing This Path.**")
    await _show_output(event, "Directory Listing", output, limit=3800)


def _speed_test() -> tuple[float, float, float]:
    with httpclient.new_session() as session:
        session.headers.update(HTTP_HEADERS)
        samples = []
        for _ in range(4):
            started = time.perf_counter()
            response = session.get(f"{CLOUDFLARE_URL}/__down?bytes=0", timeout=(10, 15))
            response.raise_for_status()
            samples.append((time.perf_counter() - started) * 1000)
        ping = min(samples)

        started = time.perf_counter()
        downloaded = 0
        with session.get(
            f"{CLOUDFLARE_URL}/__down?bytes=20000000",
            stream=True,
            timeout=(10, 60),
        ) as response:
            response.raise_for_status()
            for chunk in response.iter_content(64 * 1024):
                downloaded += len(chunk)
        download = downloaded * 8 / max(time.perf_counter() - started, 0.001) / 1_000_000

        upload_data = os.urandom(5_000_000)
        started = time.perf_counter()
        response = session.post(
            f"{CLOUDFLARE_URL}/__up",
            data=upload_data,
            timeout=(10, 60),
        )
        response.raise_for_status()
        upload = len(upload_data) * 8 / max(time.perf_counter() - started, 0.001) / 1_000_000
        return ping, download, upload


@client.Command(command="STest", onlyadmins=True)
async def speed_test(event):
    await _edit(event, "🌐 **Measuring Server Network Performance...**")
    try:
        ping, download, upload = await asyncio.to_thread(_speed_test)
    except Exception as exc:
        return await _edit(event, f"❌ **Speed Test Failed:** `{html.escape(str(exc))}`", parse_mode="html")
    await _edit(
        event,
        "🚀 **NETWORK PERFORMANCE**\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰\n"
        f"📡 **Latency:**  `{ping:.2f} ms`\n"
        f"⬇️ **Download:**  `{download:.2f} Mbps`\n"
        f"⬆️ **Upload:**  `{upload:.2f} Mbps`\n"
        "⊱┈──────╌ ❈ ╌──────┈⊰"
    )


@client.Command(command=r"Cat (.+)", onlyadmins=True)
async def read_file(event):
    name = event.pattern_match.group(1).strip()
    path = Path(name).expanduser()
    if not path.is_file():
        return await _edit(event, f"⚠️ **File Not Found:** `{name}`")
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return await _edit(event, f"❌ **Could Not Read File:** `{html.escape(str(exc))}`", parse_mode="html")
    await _show_output(event, str(path), content)


@client.Command(command=r"Sh(?:\s|$)([\s\S]*)", onlyadmins=True)
async def shell_command(event):
    command = (event.pattern_match.group(1) or "").strip()
    if not command:
        return await _edit(event, "✏️ **Provide A Shell Command To Execute.**")
    message = await _edit(event, "⏳ **Running Shell Command...**")
    process = None
    try:
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        output, _ = await asyncio.wait_for(process.communicate(), timeout=120)
        result = output.decode("utf-8", errors="replace").strip()
        if process.returncode:
            result = f"Exit Code: {process.returncode}\n\n{result}"
        await _show_output(message, "Shell Output", result or "Command Completed Successfully.")
    except asyncio.TimeoutError:
        if process and process.returncode is None:
            process.kill()
            await process.wait()
        await _edit(message, "⏱ **Command Timed Out After 120 Seconds.**")
    except Exception as exc:
        await _edit(message, f"❌ **Command Failed:** `{html.escape(str(exc))}`", parse_mode="html")
