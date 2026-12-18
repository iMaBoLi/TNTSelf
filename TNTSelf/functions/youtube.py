from TNTSelf import client
import yt_dlp
from urllib.parse import quote_plus
from traceback import format_exc
import requests
from TNTSelf.functions import httpclient
import json
import asyncio
import time
import re
import os


def yt_info(link, COOKIES=None):
    try:
        options = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "ignore_no_formats_error": True,
            "geo_bypass": True,
        }
        if COOKIES and os.path.isfile(COOKIES):
            options["cookiefile"] = COOKIES
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(link, download=False)
        if not result:
            return None, "NoResults"

        result["type"] = (
            "PlayList" if result.get("entries") else
            "Live" if result.get("is_live") else "Solo"
        )
        result["video_formats"] = {}
        result["audio_formats"] = {}

        for fmt in result.get("formats") or []:
            filesize = fmt.get("filesize") or fmt.get("filesize_approx")
            format_id = fmt.get("format_id")
            if not format_id:
                continue
            has_audio = fmt.get("acodec") not in (None, "none", "")
            has_video = fmt.get("vcodec") not in (None, "none", "")
            quality = str(fmt.get("format_note") or fmt.get("height") or fmt.get("ext") or format_id)
            data = {
                "format_id": format_id,
                "ext": fmt.get("ext"),
                "filesize": filesize or 0,
                "height": fmt.get("height") or 0,
                "width": fmt.get("width") or 0,
                "tbr": fmt.get("tbr") or 0,
                "has_video": has_video,
                "has_audio": has_audio,
            }
            if has_audio and not has_video:
                result["audio_formats"][quality] = data
            elif has_video:
                result["video_formats"][quality] = data

        result["video_formats"] = dict(sorted(
            result["video_formats"].items(),
            key=lambda item: (item[1]["tbr"], item[1]["height"]), reverse=True
        ))
        result["audio_formats"] = dict(sorted(
            result["audio_formats"].items(),
            key=lambda item: item[1]["tbr"], reverse=True
        ))
        return result, "Empty"
    except Exception as error:
        if "Sign in to confirm" in str(error):
            return None, "Cookie"
        return None, str(format_exc())


async def yt_download(videoid, formatid, outfile, COOKIES=None, event=None):
    started = time.time()
    loop = asyncio.get_running_loop()
    last_progress = 0.0

    def progress_hook(data):
        nonlocal last_progress
        try:
            if data.get("status") != "downloading" or event is None:
                return
            now = time.time()
            if now - last_progress < 2:
                return
            last_progress = now
            downloaded = data.get("downloaded_bytes", 0)
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            if total:
                asyncio.run_coroutine_threadsafe(
                    client.create_progress(
                        event, downloaded, total, started, download=True,
                        filename=os.path.basename(outfile)
                    ),
                    loop,
                )
        except Exception:
            client.LOGS.debug("YouTube progress update failed", exc_info=True)

    options = {
        "outtmpl": outfile,
        "format": f"{formatid}+bestaudio/best",
        "logger": client.LOGS,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "retries": 3,
        "fragment_retries": 3,
        "overwrites": True,
        "concurrent_fragment_downloads": 4,
        "progress_hooks": [progress_hook],
    }
    if COOKIES and os.path.isfile(COOKIES):
        options["cookiefile"] = COOKIES

    def download():
        with yt_dlp.YoutubeDL(options) as ydl:
            return ydl.download([videoid])

    await asyncio.to_thread(download)
    return outfile if os.path.isfile(outfile) else None


def yt_search(query, limit=10, COOKIES=None):
    try:
        options = {
            "quiet": True,
            "extract_flat": "in_playlist",
            "default_search": "ytsearch",
            "noplaylist": True,
        }
        if COOKIES and os.path.isfile(COOKIES):
            options["cookiefile"] = COOKIES
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(f"ytsearch{max(1, int(limit))}:{query}", download=False)
        entries = (result or {}).get("entries") or []
        videos = [
            entry for entry in entries
            if entry and entry.get("_type") != "playlist"
            and entry.get("id")
        ]
        return (videos, "Empty") if videos else (None, "NoResults")
    except Exception as error:
        if "Sign in to confirm" in str(error):
            return None, "Cookie"
        return None, str(format_exc())


def search_youtube(query, max_results=50):
    try:
        search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}&hl=en&gl=US"
        response = httpclient.get(
            search_url, headers={"User-Agent": client.UAGS()}, timeout=(10, 25)
        )
        response.raise_for_status()
        match = re.search(r"var ytInitialData = ({.*?});</script>", response.text, re.S)
        if not match:
            return []
        data = json.loads(match.group(1))
        sections = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"]["sectionListRenderer"]["contents"]
        videos = []
        for section in sections:
            for item in section.get("itemSectionRenderer", {}).get("contents", []):
                video = item.get("videoRenderer")
                if not video or not video.get("videoId"):
                    continue
                owner = (video.get("ownerText") or {}).get("runs") or [{}]
                thumbnails = (video.get("thumbnail") or {}).get("thumbnails") or [{}]
                endpoint = owner[0].get("navigationEndpoint", {}).get("commandMetadata", {}).get("webCommandMetadata", {}).get("url", "")
                videos.append({
                    "title": (video.get("title", {}).get("runs") or [{}])[0].get("text", ""),
                    "url": f"https://www.youtube.com/watch?v={video['videoId']}",
                    "video_id": video["videoId"],
                    "thumbnail": thumbnails[-1].get("url", ""),
                    "channel": owner[0].get("text", ""),
                    "channel_url": f"https://www.youtube.com{endpoint}" if endpoint.startswith("/") else endpoint,
                    "views": video.get("viewCountText", {}).get("simpleText", "0"),
                    "published": video.get("publishedTimeText", {}).get("simpleText", "0"),
                    "duration": video.get("lengthText", {}).get("simpleText", "0"),
                })
                if len(videos) >= max(1, int(max_results)):
                    return videos
        return videos
    except Exception:
        client.LOGS.debug("YouTube web search failed", exc_info=True)
        return []
