from TNTSelf import client
import yt_dlp
from traceback import format_exc
from urllib.parse import quote_plus
import requests
import json
import secrets
import re
import os

MAIN = "yt-dlp -o '{outfile}' --write-thumbnail -f {format} --max-filesize {size} {link} --cookies {cookies}"

def yt_info(link, COOKIES):
    DESIRED_FORMATS = {
        "144p": "160",
        "240p": "133",
        "360p": "134",
        "480p": "135",
        "720p": "136",
        "1080p": "137",
        "1440p": "400",
        "2160p": "401",
        "best_audio": "140"
    }
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "format": "(bestvideo[vcodec^=h264]/bestvideo)[height<=1080]+(bestaudio[acodec^=aac]/bestaudio)/best",
            "ignore_no_formats_error": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        info, _ = ydl.extract_info(link, download=False)
        info["download_formats"] = {}
        for fmt_name, fmt_id in DESIRED_FORMATS.items():
            for fmt in info.get("formats", []):
                if fmt.get("format_id") == fmt_id:
                    info["download_formats"][fmt_name] = fmt_id
                    break
        type = "Solo"
        if info.get("playlist_count", None):
            type = "PlayList"
        elif info.get("is_live", False):
            type = "Live"
        jsoninfo = json.dumps(info, indent=False, ensure_ascii=False)
        return jsoninfo, type, "None"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, None, "Cookie Error"
        return None, None, format_exc()[:3000]

async def yt_video(event, link, COOKIES):
    videoid = link[-11:]
    token = secrets.token_hex(nbytes=5)
    outfile = event.client.PATH + "youtube/" + f"{token} - {videoid}.mp4"
    cmd = MAIN.format(outfile=outfile, format="best", size=client.MAX_SIZE, link=link, cookies=COOKIES)
    await client.functions.runcmd(cmd)
    return outfile

async def yt_audio(event, link, COOKIES):
    videoid = link[-11:]
    token = secrets.token_hex(nbytes=5)
    outfile = event.client.PATH + "youtube/" + f"{token} - {videoid}.mp3"
    cmd = MAIN.format(outfile=outfile, format="bestaudio", size=client.MAX_SIZE, link=link, cookies=COOKIES)
    await client.functions.runcmd(cmd)
    return outfile

def yt_search(query, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "format": "(bestvideo[vcodec^=h264]/bestvideo)[height<=1080]+(bestaudio[acodec^=aac]/bestaudio)/best",
            "ignore_no_formats_error": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        info = ydl.extract_info(link, download=False)
        type = "Solo"
        if info.get("playlist_count", None):
            type = "PlayList"
        elif info.get("is_live", False):
            type = "Live"
        return info, type, "None"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, None, "Cookie Error"
        return None, None, format_exc()[:3000]

def search_youtube(query, max_results=20, quote=True):
    if quote:
        search_url = f"https://www.youtube.com/results?search_query={query}&hl=en&gl=US"
    else:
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
                views = video_data.get("viewCountText", {}).get("simpleText", "نامشخص")
                published = video_data.get("publishedTimeText", {}).get("simpleText", "نامشخص")
                length = video_data.get("lengthText", {}).get("simpleText", "نامشخص")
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