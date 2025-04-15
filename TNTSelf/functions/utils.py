from traceback import format_exc
import importlib.util
from multiprocessing import Pool, cpu_count
import asyncio
import shlex
import math
import random
import os
import sys

def import_module_from_path(path):
    try:
        name = os.path.splitext(os.path.basename(path))[0]
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None:
            return (name, "spec is None")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return None
    except Exception:
        return (os.path.basename(path), format_exc())

def load_plugins(files, workers=None):
    notplugs = {}
    workers = workers or cpu_count()
    with Pool(workers) as pool:
        results = pool.map(import_module_from_path, files)
    for result in results:
        if result:
            filename, error = result
            notplugs[filename] = error
    return notplugs

def shuffle(list, count=5):
    for i in range(count):
        random.shuffle(list)
    return list

async def runcmd(cmd):
    args = shlex.split(cmd)
    process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    stdout, stderr = await process.communicate()
    return stdout.decode("utf-8", "replace").strip(), stderr.decode("utf-8", "replace").strip()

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

def convert_time(seconds, strings=True):
    if int(seconds) == 0: return "0"
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    if strings:
        result = (
            ((str(days) + "d:") if days else "")
            + ((str(hours) + "h:") if hours else "")
            + ((str(minutes) + "m:") if minutes else "")
            + ((str(seconds) + "s") if seconds else "")
        )
    else:
        result = (
            ((str(days) + ":") if days else "")
            + ((str(hours) + ":") if hours else "")
            + ((str(minutes) + ":") if minutes else "")
            + (str(seconds) if seconds else "")
        )
    if result.endswith(":"):
        return result[:-1]
    return result
