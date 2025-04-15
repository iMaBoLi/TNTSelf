from TNTSelf import client
import yt_dlp
from traceback import format_exc
import secrets
import re
import os

MAIN = "yt-dlp -o '{outfile}' --write-thumbnail -f {format} --max-filesize {size} {link} --cookies {cookies}"
THUMB = "yt-dlp -o '{outfile}' --write-thumbnail --skip-download {link} --cookies {cookies}"

def yt_info(link, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "extract_flat": "in_playlist",
            "default_search": "ytsearch",
            "noplaylist": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        info = ydl.extract_info(f"ytsearch:{link}", download=False)
        info = info["entries"][0]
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

async def yt_thumb(event, ytinfo):
    videoid = ytinfo["url"][-11:]
    token = secrets.token_hex(nbytes=5)
    thumbpath = event.client.PATH + "youtube/" + f"{token} - {videoid}.jpg"
    thumb = ytinfo["thumbnails"][-1]["url"]
    dthumb = await client.functions.download_file(thumb, thumbpath)
    return dthumb

def yt_search(query, COOKIES, limit=20):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "extract_flat": "in_playlist",
            "default_search": "ytsearch",
            "noplaylist": True,
        }
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        search_result = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
        results = []
        for result in search_result["entries"]:
            if result.get("duration", None):
                results.append(result)
        return results, "None"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, "Cookie Error"
        return None, format_exc()[:3000]