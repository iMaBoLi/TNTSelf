from TNTSelf import client
import requests
import re
import json
from urllib.parse import quote_plus
from time import sleep

def search_youtube(query, max_results=20):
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