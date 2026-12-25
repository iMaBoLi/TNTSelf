"""Catalog of free, publicly listed TV streams (iptv-org) and source probing."""

import asyncio
import hashlib
import re
import time

import requests

API = "https://iptv-org.github.io/api/"
CACHE_TIME = 12 * 3600
SCHEMES = ("http://", "https://", "rtmp://", "rtsp://")
MAX_PROBES = 6

_CACHE = {"at": 0, "data": None}
_LOCK = asyncio.Lock()


def normalize(text):
    text = str(text or "").lower().replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"[\W_]+", "", text)


def token_of(channel_id):
    return hashlib.md5(channel_id.encode()).hexdigest()[:10]


def valid_url(url):
    return str(url or "").lower().startswith(SCHEMES)


def _fetch(name):
    response = requests.get(f"{API}{name}.json", timeout=60)
    response.raise_for_status()
    return response.json()


def _headers(stream):
    headers = {}
    for key, field in (("Referer", "referrer"), ("User-Agent", "user_agent")):
        value = str(stream.get(field) or "").strip()
        if value and "\r" not in value and "\n" not in value:
            headers[key] = value
    return headers


def _rank(stream):
    """Unrestricted sources first, then the highest resolution."""
    height = re.match(r"\d+", str(stream.get("quality") or ""))
    return bool(stream.get("labels") or stream.get("label")), -(int(height.group()) if height else 700)


def _build():
    """Blocking. Returns the compact catalog."""
    info = {channel["id"]: channel for channel in _fetch("channels")}
    blocked = {entry["channel"] for entry in _fetch("blocklist")}
    persian = {feed["channel"] for feed in _fetch("feeds") if "fas" in (feed.get("languages") or [])}
    grouped = {}
    for stream in _fetch("streams"):
        channel_id = stream.get("channel")
        if channel_id and channel_id not in blocked and valid_url(stream.get("url")):
            grouped.setdefault(channel_id, []).append(stream)
    channels = {}
    for channel_id, streams in grouped.items():
        channel = info.get(channel_id)
        if not channel or channel.get("is_nsfw"):
            continue
        names = [channel["name"], *(channel.get("alt_names") or [])]
        channels[token_of(channel_id)] = {
            "id": channel_id,
            "name": channel["name"],
            "keys": [key for key in map(normalize, names) if key],
            "country": channel.get("country") or "",
            "cats": channel.get("categories") or [],
            "fa": channel.get("country") == "IR" or channel_id in persian,
            "sources": [[stream["url"], _headers(stream)] for stream in sorted(streams, key=_rank)],
        }
    countries = {entry["code"]: f"{entry.get('flag', '')} {entry['name']}".strip() for entry in _fetch("countries")}
    categories = {entry["id"]: entry["name"] for entry in _fetch("categories")}
    ordered = dict(sorted(channels.items(), key=lambda pair: (not pair[1]["fa"], pair[1]["name"].lower())))
    return {"channels": ordered, "countries": countries, "categories": categories}


async def catalog(refresh=False):
    async with _LOCK:
        if refresh or not _CACHE["data"] or time.time() - _CACHE["at"] > CACHE_TIME:
            try:
                _CACHE["data"] = await asyncio.to_thread(_build)
                _CACHE["at"] = time.time()
            except Exception:
                # An old list is better than none.
                if refresh or not _CACHE["data"]:
                    raise
        return _CACHE["data"]


def search(channels, query):
    """Tokens matching a name: exact first, then prefix, then anywhere. Persian channels lead."""
    wanted = normalize(query)
    if not wanted:
        return []
    found = []
    for token, channel in channels.items():
        scores = [0 if key == wanted else 1 if key.startswith(wanted) else 2
                  for key in channel["keys"] if wanted in key]
        if scores:
            found.append((min(scores), not channel["fa"], channel["name"].lower(), token))
    return [entry[-1] for entry in sorted(found)]


async def probe(url, headers):
    """Stream kinds of a live source ("video", "audio"), empty when it does not answer."""
    command = ["ffprobe", "-v", "error", "-rw_timeout", "10000000"] if url.startswith("http") else ["ffprobe", "-v", "error"]
    if headers:
        command += ["-headers", "".join(f"{key}: {value}\r\n" for key, value in headers.items())]
    command += ["-show_entries", "stream=codec_type", "-of", "csv=p=0", url]
    process = await asyncio.create_subprocess_exec(
        *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        output, _ = await asyncio.wait_for(process.communicate(), 20)
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()
        return set()
    return set(output.decode(errors="ignore").split())


async def working_source(sources):
    """(url, headers, has_picture) of the first source that answers."""
    for url, headers in sources[:MAX_PROBES]:
        kinds = await probe(url, headers)
        if kinds:
            return url, headers or None, "video" in kinds
    raise ValueError("No Working Source Was Found For This Channel.")
