from TNTSelf import client
import yt_dlp
from urllib.parse import quote_plus
from traceback import format_exc
import requests
import json
import secrets
import re
import os

MAIN = "yt-dlp -o '{outfile}' --write-thumbnail -f {format} --max-filesize {size} {link} --cookies {cookies}"

def yt_info(link, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "ignore_no_formats_error": True,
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

        result["video_formats"] = []
        result["audio_formats"] = []

        for fmt in result.get("formats", []):
            filesize = fmt.get("filesize") or fmt.get("filesize_approx")
            if not filesize or not fmt.get("format_id") or fmt.get("ext") != "mp4":
                continue
            has_audio = fmt.get("acodec") != "none"
            has_video = fmt.get("vcodec") != "none"
            if not (has_audio or has_video):
                continue
            format_data = {
                "format_id": fmt["format_id"],
                "ext": fmt.get("ext"),
                "quality": fmt.get("format_note") or f"{fmt.get('height', '')}p",
                "filesize": filesize,
                "fps": fmt.get("fps"),
                "tbr": fmt.get("tbr"),
                "has_audio": has_audio,
                "has_video": has_video,
            }
            if has_video and has_audio:
                quality_key = format_data["quality"]
                existing = result["video_formats"].get(quality_key)
                if not existing or format_data["tbr"] > existing["tbr"]:
                    result["video_formats"][quality_key] = format_data
            elif has_audio and not has_video:
                result["audio_formats"].append(format_data)
        result["video_formats"] = dict(sorted(result["video_formats"].items(), key=lambda x: x[1]["tbr"], reverse=True))
        result["audio_formats"] = sorted(result["audio_formats"], key=lambda x: x.get("tbr", 0), reverse=True)
        return result, "Empty"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, "Cookie Error"
        return None, str(format_exc())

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