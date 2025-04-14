from TNTSelf import client
from youtubesearchpython import VideosSearch
from yt_dlp import YoutubeDL
from PIL import Image
import secrets
import re
import os

#COOKIES = "../tmp/youtube-cookies.txt"

MAIN = "yt-dlp -o '{outfile}' --write-thumbnail -f {format} --max-filesize {size} {link} --cookies {cookies}"
THUMB = "yt-dlp -o '{outfile}' --write-thumbnail --skip-download {link} --cookies {cookies}"

def yt_info(link, COOKIES):
    try:
        ydl_opts = {
            "cookiefile": COOKIES,
            "quiet": True,
            "skip_download": True,
        }
        info = YoutubeDL(ydl_opts).extract_info(link, download=False)
        type = "Solo"
        if info.get("playlist_count", None):
            type = "PlayList"
        elif info.get("is_live", False):
            type = "Live"
    except Exception as error:
        if "Sign in to confirm you’re not a bot" in str(error):
            return None, None, "Cookie Error"
        return None, None, error
    return info, type, None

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

async def yt_thumb(event, link, COOKIES):
    videoid = link[-11:]
    token = secrets.token_hex(nbytes=5)
    thumb = event.client.PATH + "youtube/" + f"{token} - {videoid}"
    cmd = THUMB.format(outfile=thumb, link=link, cookies=COOKIES)
    await client.functions.runcmd(cmd)
    thumb = convert_thumb(thumb)
    return thumb

def convert_thumb(file):
    thumb = file + ".jpg"
    try:
        img = Image.open(file + ".webp")
        img.save(thumb, format="jpeg")
        os.remove(file + ".webp")
    except:
        os.rename(file + ".webp", thumb)
    return thumb
    
def yt_search(query, limit=50):
    results = VideosSearch(query, limit=limit)
    return results.result()["result"]