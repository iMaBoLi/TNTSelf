from TNTSelf import client
from TNTSelf.functions import *
from telethon import events, functions, types, Button
from datetime import datetime
from pathlib import Path
import speedtest
import traceback
import requests
import asyncio
import os
import sys
import io
import glob
import re
import json
import time

@client.Command(command="Logs", onlyadmins=True)
async def logs(event):
    await event.edit(client.STRINGS["wait"])
    if os.path.exists("TNT.log"):
        text = open("TNT.log", "r").read()
        open("TNT.txt", "w").write(str(text))
        await event.respond("**The Console Logs File!**", file="TNT.txt")
        await event.delete()
    else:
        await event.edit("**The Log File Is Not Available!**")
        
@client.Command(command="File (.*)", onlyadmins=True)
async def file(event):
    await event.edit(client.STRINGS["wait"])
    file = event.pattern_match.group(1)
    if os.path.exists(file):
        callback = event.progress(upload=True)
        await event.client.send_file(event.chat_id, file, caption=f"**File:** ( `{file}` )", progress_callback=callback)
        await event.delete()
    else:
        await event.edit(f"**The File** ( `{file}` ) **Is Not Available!**")

CODERUNNER = None

async def runner(code , event):
    chat = await event.get_chat()
    reply = await event.get_reply_message()
    local = lambda out: print(_format.yaml_format(out))
    code = "".join(f"\n    {line}" for line in code.split("\n"))
    dcode = "async def coderun(event , local, chat, reply, chat_id):" + code
    fcode = dcode + "\n\n" + "global CODERUNNER" + "\n" + "CODERUNNER = coderun"
    exec(fcode)
    global CODERUNNER
    return await CODERUNNER(event , local, chat, reply, chat.id)

@client.Command(command="Run(?:\\s|$)([\\s\\S]*)", onlyadmins=True)
async def runcodes(event):
    reply = await event.reply(f"**Running ...**")
    if event.text[4:]:
        cmd = "".join(event.text.split(maxsplit=1)[1:])
    else:
        return await reply.edit(f"**What Should I Run ?**")
    old_stderr = sys.stderr
    old_stdout = sys.stdout
    redirected_output = sys.stdout = io.StringIO()
    redirected_error = sys.stderr = io.StringIO()
    stdout, stderr, exerr = None, None, None
    try:
        await runner(cmd, event)
    except:
        exerr = traceback.format_exc()
    stdout = redirected_output.getvalue()
    stderr = redirected_error.getvalue()
    sys.stdout = old_stdout
    sys.stderr = old_stderr
    result = ""
    error = ""
    if exerr:
        error = exerr
    elif stderr:
        error = stderr
    elif stdout:
        result = stdout
    if result:
        if len(result) < 3000:
            await reply.edit(f"**Results:**\n\n`{result}`")
        else:
            file = event.client.PATH + "Result.txt"
            open(file, "w").write(str(result))
            await event.client.send_file(event.chat_id, file , caption="**Code Results!**", reply_to=event.id)
            os.remove(file)
            await reply.delete()
    elif not result and not error:
        result = "Success!"
        await reply.edit(f"**Results:**\n\n`{result}`")
    elif error:
        if len(error) < 3000:
            await reply.edit(f"**Errors:**\n\n`{error}`")
        else:
            file = event.client.PATH + "Error.txt"
            open(file, "w").write(str(error))
            await event.client.send_file(event.chat_id, file , caption="**Code Errors!**", reply_to=event.id)
            os.remove(file)
            await reply.delete()

@client.Command(command="Ls ?(.*)?", onlyadmins=True)
async def ls(event):
    await event.edit(client.STRINGS["wait"])
    input = "".join(event.text.split(maxsplit=1)[1:])
    path = input or os.getcwd()
    if not os.path.exists(path):
        return await event.edit(f"**The File With The Name** ( `{input}` ) **Is Not Finded!**")
    path = Path(input) if input else os.getcwd()
    if os.path.isdir(path):
        if input:
            output = f"**Folders And Files In** ( `{path}` ):\n\n"
        else:
            output = "**Folders And Files in Current Directory:**\n\n"
        lists = os.listdir(path)
        files = ""
        folders = ""
        for contents in sorted(lists):
            if str(contents) == "__pycache__": continue
            newpath = os.path.join(path, contents)
            if os.path.isfile(newpath):
                size = os.path.getsize(newpath)
                files += f"   `{contents}` - `{convert_bytes(size)}`\n"
            else:
                folders += f"🗂 `{contents}`\n"
        if files or folders:
            output = output + folders + files
        else:
            output = output + "**Empty Path!**"
    else:
        size = os.path.getsize(path)
        output = "**The Details Of File:**\n\n"
        uptime = client.functions.convert_time(time.time() - os.path.getmtime(path))
        output += f"    **Location:** `{path}`\n"
        output += f"    **Size:** `{client.functions.convert_bytes(size)}`\n"
        output += f"    **Update Time:** `{uptime}`\n"
    if len(output) < 4000:
        await event.edit(output) 
    else:
        output = output.replace("*", "").replace("`", "")
        open("FileList.txt", "w").write(output)
        await event.respond("**Results In File!**", file="FileList.txt")
        await event.delete()

@client.Command(command="STest", onlyadmins=True)
async def sptest(event):
    await event.edit(client.STRINGS["wait"])
    os.environ["SPEEDTEST_USER_AGENT"] = client.UAGS()
    s = speedtest.Speedtest()
    s.get_best_server()
    download = s.download()
    upload = s.upload()
    ping = s.results.ping
    caption = f"""
**• Ping:** ( `{ping:.2f} ms` )
**• Download:** ( `{download / 1_000_000:.2f} Mbps` )
**• Upload:** ( `{upload / 1_000_000:.2f} Mbps` )
"""
    simage = s.results.share()
    await event.client.send_file(event.chat_id, simage, caption=caption)
    await event.delete()


from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options

def checkkoyeb(email, password):
    user_agent = client.UAGS()

    options = Options()
    options.add_argument(f"user-agent={user_agent}")

    driver = webdriver.Chrome(options=options)
    driver.get("https://app.koyeb.com/auth/signin")

    time.sleep(1.5)

    email_input = driver.find_element(By.CSS_SELECTOR, 'input[type="email"]')
    email_input.send_keys(email)

    password_input = driver.find_element(By.CSS_SELECTOR, 'input[type="password"]')
    password_input.send_keys(password)

    submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
    submit_button.click()

    time.sleep(1.5)

    page_source = driver.page_source

    if "Incorrect email or password" in page_source or "Must be atleast 8 characters" in page_source:
        driver.close()
        return False, None
    else:
        file = f"GIT-{email}.png"
        driver.save_screenshot(file)
        driver.close()
        return True, file