import os
import math
import random
import shlex
import asyncio
import importlib
from typing import List, Any, Tuple, Generator
from traceback import format_exc
from concurrent.futures import ThreadPoolExecutor

def load_plugins(files: List[str]) -> dict:
    notplugs = {}
    for file in files:
        try:
            module_path = file.replace("/", ".").replace(".py", "").replace("\\", ".")
            importlib.import_module(module_path)
        except Exception:
            notplugs[os.path.basename(file)] = format_exc()
    return notplugs

def shuffle(items: List[Any], count: int = 5) -> List[Any]:
    for _ in range(count):
        random.shuffle(items)
    return items

async def runcmd(cmd: str) -> Tuple[str, str]:
    args = shlex.split(cmd)
    process = await asyncio.create_subprocess_exec(
        *args, 
        stdout=asyncio.subprocess.PIPE, 
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()
    return stdout.decode("utf-8", "replace").strip(), stderr.decode("utf-8", "replace").strip()

async def run_background(func: callable, *args, **kwargs) -> Any:
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor() as executor:
        return await loop.run_in_executor(executor, lambda: func(*args, **kwargs))

def chunks(elements: List[Any], size: int) -> Generator[List[Any], None, None]:
    n = max(1, size)
    for i in range(0, len(elements), n):
        yield elements[i : i + n]

def chunker(elements: List[Any], sizes: List[int]) -> List[List[Any]]:
    newlist = []
    idx = 0
    while elements:
        current_size = sizes[idx % len(sizes)]
        chunk = elements[:current_size]
        newlist.append(chunk)
        for _ in range(len(chunk)):
            elements.pop(0)
        idx += 1
    return newlist

def reversث(mylist: List[Any]) -> List[Any]:
    result = []
    for element in mylist:
        if isinstance(element, list):
            result.append(list(reversed(element)))
        else:
            result.append(element)
    return result

def convert_bytes(size_bytes: int) -> str:
    if size_bytes == 0:
        return "0B"
    units = ("B", "KB", "MB", "GB", "TB")
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s}{units[i]}"

def convert_time(seconds: float, strings: bool = True, ms: bool = False) -> str:
    if ms:
        seconds = int(seconds) / 1000
    
    total_seconds = int(seconds)
    if total_seconds == 0:
        return "0"

    minutes, s = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    years, days = divmod(days, 365)

    if strings:
        parts = []
        if years: parts.append(f"{years}y:")
        if days: parts.append(f"{days}d:")
        if hours: parts.append(f"{hours}h:")
        if minutes: parts.append(f"{minutes}m:")
        parts.append(f"{s}s")
        result = "".join(parts)
    else:
        parts = []
        if years: parts.append(f"{years}:")
        if days: parts.append(f"{days}:")
        if hours: parts.append(f"{hours}:")
        if minutes: parts.append(f"{minutes}:")
        parts.append(str(s))
        result = "".join(parts)

    return result.rstrip(":") if result.endswith(":") else result