from TNTSelf import client
import yt_dlp
from traceback import format_exc
import requests
import json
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

def get_video_details(video_id):
    try:
        url = "https://www.youtube.com/youtubei/v1/player?key=AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8"
        payload = {
            "context": {
                "client": {
                    "hl": "en",
                    "gl": "US",
                    "clientName": "WEB",
                    "clientVersion": "2.20210721.00.00"
                }
            },
            "videoId": video_id
        }
        response = requests.post(url, json=payload)
        data = response.json()
        video_details = data.get('videoDetails', {})
        microformat = data.get('microformat', {}).get('playerMicroformatRenderer', {})
        return {
            'description': video_details.get('shortDescription', ''),
            'likes': data.get('likeCount', ''),
            'comment_count': data.get('commentCount', ''),
            'category': video_details.get('category', ''),
            'keywords': video_details.get('keywords', []),
            'is_live': video_details.get('isLiveContent', False),
            'upload_date': microformat.get('uploadDate', ''),
            'tags': microformat.get('tags', [])
        }
    except:
        return {}

def search_youtube(query, max_results=20):
    try:
        search_url = "https://www.youtube.com/youtubei/v1/search"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        }
        payload = {
            "context": {
                "client": {
                    "hl": "en",
                    "gl": "US",
                    "clientName": "WEB",
                    "clientVersion": "2.20210721.00.00"
                }
            },
            "query": query,
            "params": "EgIQAQ%3D%3D"
        }
        response = requests.post(search_url, headers=headers, json=payload)
        data = response.json()
        videos = []
        contents = data.get('contents', {}).get('twoColumnSearchResultsRenderer', {}).get('primaryContents', {}).get('sectionListRenderer', {}).get('contents', [{}])
        
        for section in contents:
            items = section.get('itemSectionRenderer', {}).get('contents', [])
            for item in items:
                if 'videoRenderer' in item and len(videos) < max_results:
                    video = item['videoRenderer']
                    video_id = video.get('videoId', '')
                    title = video.get('title', {}).get('runs', [{}])[0].get('text', '')
                    channel = video.get('ownerText', {}).get('runs', [{}])[0].get('text', '')
                    view_count = video.get('viewCountText', {}).get('simpleText', '')
                    published_time = video.get('publishedTimeText', {}).get('simpleText', '')
                    duration = video.get('lengthText', {}).get('simpleText', '')
                    thumbnails = video.get('thumbnail', {}).get('thumbnails', [])
                    thumbnail_url = thumbnails[-1]['url'] if thumbnails else ''
                    details = get_video_details(video_id)
                    
                    videos.append({
                        'video_id': video_id,
                        'title': title,
                        'url': f'https://www.youtube.com/watch?v={video_id}',
                        'channel': {
                            'name': channel,
                            'url': f'https://www.youtube.com/channel/{video.get("channelId", "")}'
                        },
                        'views': view_count,
                        'duration': duration,
                        'published': published_time,
                        'thumbnail': thumbnail_url,
                        'stats': {
                            'likes': details.get('likes', ''),
                            'comment_count': details.get('comment_count', '')
                        },
                        'details': {
                            'description': details.get('description', ''),
                            'category': details.get('category', ''),
                            'tags': details.get('tags', []),
                            'is_live': details.get('is_live', False),
                            'upload_date': details.get('upload_date', '')
                        }
                    })
        return videos
    except Exception as e:
        return {'error': str(e)}