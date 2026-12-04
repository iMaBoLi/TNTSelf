from TNTSelf import client
from TNTSelf.functions import *
from telethon import events, functions, types, Button
from pathlib import Path
import traceback
import requests
import asyncio
import pprint
import html
import sys
import io
import os
import time

PATH = getattr(client, "PATH", "") or ""


# ---------------- Helpers ----------------
def _size(num):
    try:
        return convert_bytes(num)
    except Exception:
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if num < 1024:
                return f"{num:.2f} {unit}"
            num /= 1024
        return f"{num:.2f} PB"


def _time(sec):
    try:
        return convert_time(sec)
    except Exception:
        sec = int(sec)
        d, r = divmod(sec, 86400)
        h, r = divmod(r, 3600)
        m, s = divmod(r, 60)
        return f"{d}d {h}h {m}m {s}s"


async def _edit(event, text, **kw):
    try:
        return await event.edit(text, **kw)
    except Exception:
        return await event.respond(text, **kw)


async def _send_text_file(event, name, content, caption, reply_to=None):
    path = os.path.join(PATH, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(str(content))
    try:
        await event.client.send_file(event.chat_id, path, caption=caption, reply_to=reply_to)
    finally:
        if os.path.exists(path):
            os.remove(path)


# ---------------- Logs ----------------
@client.Command(command="Logs", onlyadmins=True)
async def logs(event):
    await _edit(event, client.STRINGS["wait"])
    if os.path.exists("TNT.log"):
        with open("TNT.log", "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        await _send_text_file(event, "TNT.txt", text, "**The Console Logs File!**")
        await event.delete()
    else:
        await _edit(event, "**The Log File Is Not Available!**")


# ---------------- File ----------------
@client.Command(command="File (.*)", onlyadmins=True)
async def file(event):
    await _edit(event, client.STRINGS["wait"])
    name = event.pattern_match.group(1).strip()
    if os.path.isfile(name):
        kwargs = {}
        try:
            kwargs["progress_callback"] = event.progress(upload=True)
        except Exception:
            pass
        await event.client.send_file(
            event.chat_id, name, caption=f"**File:** ( `{name}` )", **kwargs
        )
        await event.delete()
    else:
        await _edit(event, f"**The File** ( `{name}` ) **Is Not Available!**")


# ---------------- Run ----------------
def _local(out):
    if hasattr(out, "stringify"):
        print(out.stringify())
    else:
        print(pprint.pformat(out))


async def runner(code, event):
    chat = await event.get_chat()
    reply = await event.get_reply_message()
    body = "".join(f"\n    {line}" for line in code.split("\n"))
    src = "async def coderun(event, local, chat, reply, chat_id):" + body
    scope = dict(globals())
    exec(src, scope)
    return await scope["coderun"](event, _local, chat, reply, getattr(chat, "id", event.chat_id))


@client.Command(command=r"Run(?:\s|$)([\s\S]*)", onlyadmins=True)
async def runcodes(event):
    cmd = (event.pattern_match.group(1) or "").strip()
    if not cmd:
        return await _edit(event, "**What Should I Run ?**")
    reply = await event.reply("**Running ...**")
    old_stdout, old_stderr = sys.stdout, sys.stderr
    out_buf = sys.stdout = io.StringIO()
    err_buf = sys.stderr = io.StringIO()
    exerr = None
    try:
        await runner(cmd, event)
    except BaseException:
        exerr = traceback.format_exc()
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr
    result = out_buf.getvalue()
    error = exerr or err_buf.getvalue()

    if not result and not error:
        return await reply.edit("**Results:**\n\n`Success!`")

    if result:
        if len(result) < 3000:
            await reply.edit(f"**Results:**\n\n`{result}`")
        else:
            await _send_text_file(event, "Result.txt", result, "**Code Results!**", reply_to=event.id)
            await reply.delete()
            reply = None
    if error:
        if len(error) < 3000:
            if reply:
                await reply.edit(f"**Errors:**\n\n`{error}`")
            else:
                await event.reply(f"**Errors:**\n\n`{error}`")
        else:
            await _send_text_file(event, "Error.txt", error, "**Code Errors!**", reply_to=event.id)
            if reply:
                await reply.delete()


# ---------------- Ls ----------------
@client.Command(command="Ls ?(.*)?", onlyadmins=True)
async def ls(event):
    await _edit(event, client.STRINGS["wait"])
    arg = (event.pattern_match.group(1) or "").strip()
    path = arg or os.getcwd()
    if not os.path.exists(path):
        return await _edit(event, f"**The File With The Name** ( `{arg}` ) **Is Not Found!**")
    if os.path.isdir(path):
        output = f"**Folders And Files In** ( `{path}` ):\n\n" if arg else "**Folders And Files In Current Directory:**\n\n"
        files, folders = "", ""
        try:
            items = sorted(os.listdir(path))
        except PermissionError:
            return await _edit(event, "**Permission Denied!**")
        for item in items:
            if item == "__pycache__":
                continue
            full = os.path.join(path, item)
            if os.path.isfile(full):
                try:
                    files += f"   `{item}` - `{_size(os.path.getsize(full))}`\n"
                except OSError:
                    files += f"   `{item}`\n"
            else:
                folders += f"🗂 `{item}`\n"
        output += (folders + files) if (files or folders) else "**Empty Path!**"
    else:
        output = "**The Details Of File:**\n\n"
        output += f"    **Location:** `{path}`\n"
        output += f"    **Size:** `{_size(os.path.getsize(path))}`\n"
        output += f"    **Updated:** `{_time(time.time() - os.path.getmtime(path))}` ago\n"
    if len(output) < 4000:
        await _edit(event, output)
    else:
        output = output.replace("*", "").replace("`", "")
        await _send_text_file(event, "FileList.txt", output, "**Results In File!**")
        await event.delete()


# ---------------- Speed Test (Cloudflare) ----------------
CF = "https://speed.cloudflare.com"
HDR = {"User-Agent": "Mozilla/5.0"}


def _speedtest():
    s = requests.Session()
    s.headers.update(HDR)
    # ping
    pings = []
    for _ in range(5):
        t = time.perf_counter()
        s.get(f"{CF}/__down?bytes=0", timeout=10)
        pings.append((time.perf_counter() - t) * 1000)
    ping = min(pings)
    # download (25MB)
    t = time.perf_counter()
    total = 0
    with s.get(f"{CF}/__down?bytes=25000000", stream=True, timeout=60) as r:
        for chunk in r.iter_content(65536):
            total += len(chunk)
    dl = total * 8 / (time.perf_counter() - t) / 1_000_000
    # upload (10MB)
    data = os.urandom(10_000_000)
    t = time.perf_counter()
    s.post(f"{CF}/__up", data=data, timeout=60)
    ul = len(data) * 8 / (time.perf_counter() - t) / 1_000_000
    return ping, dl, ul


@client.Command(command="STest", onlyadmins=True)
async def sptest(event):
    await _edit(event, client.STRINGS["wait"])
    try:
        ping, dl, ul = await asyncio.get_running_loop().run_in_executor(None, _speedtest)
    except Exception as e:
        return await _edit(event, f"**Speed Test Failed!**\n\n`{e}`")
    await _edit(
        event,
        f"**• Ping:** ( `{ping:.2f} ms` )\n"
        f"**• Download:** ( `{dl:.2f} Mbps` )\n"
        f"**• Upload:** ( `{ul:.2f} Mbps` )",
    )


# ---------------- Extra commands ----------------
@client.Command(command="Ping", onlyadmins=True)
async def ping_cmd(event):
    start = time.perf_counter()
    await _edit(event, "**Pinging ...**")
    ms = (time.perf_counter() - start) * 1000
    await _edit(event, f"**Pong!** ( `{ms:.2f} ms` )")


@client.Command(command=r"Cat (.*)", onlyadmins=True)
async def cat(event):
    name = event.pattern_match.group(1).strip()
    if not os.path.isfile(name):
        return await _edit(event, f"**The File** ( `{name}` ) **Is Not Available!**")
    with open(name, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    if len(content) < 3500:
        await _edit(event, f"**{name}:**\n\n`{content}`" if content else "**Empty File!**")
    else:
        await _send_text_file(event, os.path.basename(name) + ".txt", content, f"**File:** ( `{name}` )")
        await event.delete()


@client.Command(command=r"Sh(?:\s|$)([\s\S]*)", onlyadmins=True)
async def shell(event):
    cmd = (event.pattern_match.group(1) or "").strip()
    if not cmd:
        return await _edit(event, "**What Should I Run ?**")
    await _edit(event, client.STRINGS["wait"])
    try:
        proc = await asyncio.create_subprocess_shell(
            cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=120)
        text = out.decode(errors="ignore").strip() or "Success!"
    except asyncio.TimeoutError:
        proc.kill()
        text = "Timeout (120s)!"
    except Exception as e:
        text = str(e)
    if len(text) < 3500:
        await _edit(event, f"**Output:**\n\n`{text}`")
    else:
        await _send_text_file(event, "Shell.txt", text, "**Shell Output!**")
        await event.delete()
