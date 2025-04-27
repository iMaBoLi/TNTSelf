from TNTSelf import client
import yt_dlp
from urllib.parse import quote_plus
from traceback import format_exc
import requests
import json
import asyncio
import time
import re
import os

def yt_info(link, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "ignore_no_formats_error": True,
            "geo_bypass": True,
            "no_check_certificates": True,
            "force_generic_extractor": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        result = ydl.extract_info(link, download=False)

        if result.get("entries"):
            type = "PlayList"
        elif result.get("is_live"):
            type = "Live"
        else:
            type = "Solo"
        result["type"] = type

        result["video_formats"] = {}
        result["audio_formats"] = {}

        for fmt in result.get("formats", []):
            filesize = fmt.get("filesize") or fmt.get("filesize_approx")
            if not filesize or not fmt.get("format_id") or not fmt.get("format_note"):
                continue
            has_audio = fmt.get("acodec") not in [None, "none", ""]
            has_video = fmt.get("vcodec") not in [None, "none", ""]
            quality = fmt.get("format_note").title()
            format_data = {
                "format_id": fmt["format_id"],
                "ext": fmt.get("ext"),
                "filesize": filesize,
                "height": fmt.get("height"),
                "width": fmt.get("width"),
                "tbr": fmt.get("tbr"),
                "has_video": has_video,
                "has_audio": has_audio,
            }
            if has_audio and not has_video:
                result["audio_formats"][quality] = format_data
            elif has_video:
                result["video_formats"][quality] = format_data
        result["video_formats"] = dict(sorted(result["video_formats"].items(), key=lambda x: (x[1]["tbr"], x[1]["height"]), reverse=True))
        result["audio_formats"] = dict(sorted(result["audio_formats"].items(), key=lambda x: x[1]["tbr"], reverse=True))
        return result, "Empty"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, "Cookie"
        return None, str(format_exc())

async def yt_download(videoid, formatid, outfile, COOKIES, event):
    
    starttime = time.time()
    loop = asyncio.get_running_loop()
    done_event = asyncio.Event()

    class ytdownLogger:
        def debug(self, msg):
            pass
        def warning(self, msg):
            pass
        def error(self, msg):
            print(msg)

    def progress_hook(d):
        if d["status"] == "finished":
            done_event.set()
            loop.call_soon_threadsafe(
                lambda: loop.create_task(
                    event.edit(
                        event.mergtext
                        )
                    )
                )
            return
        
        downloaded = d.get("downloaded_bytes", 0)
        total = d.get("total_bytes") or d.get("total_bytes_estimate", 1)
        if downloaded and total:
            filename = os.path.basename(outfile)
            loop.call_soon_threadsafe(
                lambda: loop.create_task(
                    client.create_progress(
                        event,
                        downloaded,
                        total,
                        starttime,
                        download=True,
                        filename=filename
                    )
                )
            )

    ydl_opts = {
        "cookiefile": COOKIES,
        "outtmpl": outfile,
        "format": f"{formatid}+bestaudio",
        "progress_hooks": [progress_hook],
        "logger": ytdownLogger(),
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": client.FFMPEG,
        "ffprobe_location": client.FFPROBE,
        "merge_output_format": "mp4",
        "postprocessors": [
            {
                "key": "FFmpegMerger",
            }
        ],
        "postprocessor_args": [
            "-movflags", "faststart"
        ],
        "noplaylist": True,
        "ignoreerrors": True,
        "retries": 3,
        "overwrites": True,
        "concurrent_fragment_downloads": 3,
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        await asyncio.to_thread(ydl.download, [videoid])

    await done_event.wait()

    if os.path.exists(outfile):
        return outfile
    return None

def yt_search(query, limit, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "extract_flat": "in_playlist",
            "default_search": "ytsearch",
            "noplaylist": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        search_url = f"ytsearch{limit}:{query}"
        result = ydl.extract_info(search_url, download=False)

        if not result or not result.get("entries"):
            return None, "NoResults"
            
        videos = [entry for entry in result["entries"] if entry.get("_type") != "playlist" and entry.get("ie_key") == "Youtube"]

        return videos, "Empty"

    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, "Cookie"
        return None, str(format_exc())

def search_youtube(query, max_results=50):
    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}&hl=en&gl=US"
    headers = {
        "User-Agent": client.UAGS(),
    }
    response = requests.get(search_url, headers=headers)
    if response.status_code != 200:
        return []
    match = re.search(r"var ytInitialData = ({.*?});</script>", response.text)
    if not match:
        return []
    data = json.loads(match.group(1))
    try:
        videos = []
        contents = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"]["sectionListRenderer"]["contents"]
        for section in contents:
            items = section.get("itemSectionRenderer", {}).get("contents", [])
            for item in items:
                video_data = item.get("videoRenderer")
                if not video_data:
                    continue
                video_id = video_data.get("videoId")
                title = video_data.get("title", {}).get("runs", [{}])[0].get("text", "")
                url = f"https://www.youtube.com/watch?v={video_id}"
                thumbnail = video_data.get("thumbnail", {}).get("thumbnails", [{}])[-1].get("url", "")
                channel = video_data.get("ownerText", {}).get("runs", [{}])[0].get("text", "")
                channel_url = "https://www.youtube.com" + video_data.get("ownerText", {}).get("runs", [{}])[0].get("navigationEndpoint", {}).get("commandMetadata", {}).get("webCommandMetadata", {}).get("url", "")
                views = video_data.get("viewCountText", {}).get("simpleText", "0")
                published = video_data.get("publishedTimeText", {}).get("simpleText", "0")
                length = video_data.get("lengthText", {}).get("simpleText", "0")
                videos.append({
                    "title": title,
                    "url": url,
                    "video_id": video_id,
                    "thumbnail": thumbnail,
                    "channel": channel,
                    "channel_url": channel_url,
                    "views": views,
                    "published": published,
                    "duration": length
                })

                if len(videos) >= max_results:
                    return videos
        return videos
    except:
        return []