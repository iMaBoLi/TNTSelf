from traceback import format_exc
import importlib
import asyncio
from concurrent.futures import ThreadPoolExecutor
import shlex
import math
import random
import os
import sys

def load_plugins(files):
    notplugs = {}
    for file in files:
        try:
            module = file.replace("/", ".").replace("//", ".").replace(r"\", ".").replace("\\", ".").replace(".py" , "")
            importlib.import_module(module)
        except:
            notplugs.update({os.path.basename(file): format_exc()})
    return notplugs

def shuffle(list, count=5):
    for i in range(count):
        r = random.random()
        random.shuffle(list, lambda: r)
    return list

async def runcmd(cmd):
    args = shlex.split(cmd)
    process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    stdout, stderr = await process.communicate()
    return stdout.decode("utf-8", "replace").strip(), stderr.decode("utf-8", "replace").strip()

async def run_background(func, *args, **kwargs):
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor() as executor:
        result = await loop.run_in_executor(executor, lambda: func(*args, **kwargs))
        return result

def chunks(elements, size):
    n = max(1, size)
    return (elements[i:i + n] for i in range(0, len(elements), n))

def chunker(elements, sizes):
    newlist = []
    tnum = 0
    number = sizes[tnum]
    while elements:
        newels = elements[:number]
        newlist += [newels]
        for elem in newels:
            elements.remove(elem)
        tnum = (tnum + 1) if tnum != (len(sizes) - 1) else 0
        number = sizes[tnum]
    return newlist

def reverse(mylist):
    result = []
    for element in mylist:
        if isinstance(element, list):
            result.append(list(reversed(element)))
        else:
            result.append(element)
    return result

def convert_bytes(size_bytes):
   if size_bytes == 0: return "0B"
   size_name = ("B", "KB", "MB", "GB", "TB")
   i = int(math.floor(math.log(size_bytes, 1024)))
   p = math.pow(1024, i)
   s = round(size_bytes / p, 2)
   return "%s%s" % (s, size_name[i])

def convert_time(seconds, strings=True, ms=False):
    if ms:
        seconds = int(seconds) / 1000
    if int(seconds) == 0: return "0"
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    years, days = divmod(days, 365)
    if strings:
        result = (
            ((str(years) + "y:") if years else "")
            + ((str(days) + "d:") if days else "")
            + ((str(hours) + "h:") if hours else "")
            + ((str(minutes) + "m:") if minutes else "")
            + ((str(seconds) + "s") if seconds else "")
        )
    else:
        result = (
            ((str(years) + ":") if years else "")
            + ((str(days) + ":") if days else "")
            + ((str(hours) + ":") if hours else "")
            + ((str(minutes) + ":") if minutes else "")
            + (str(seconds) if seconds else "")
        )
    if result.endswith(":"):
        return result[:-1]
    return result