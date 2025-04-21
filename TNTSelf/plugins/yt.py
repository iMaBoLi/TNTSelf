import requests
import re
import json
from urllib.parse import quote_plus
from time import sleep

headers = {
    "User-Agent": "Mozilla/5.0"
}

def get_video_details(video_id):
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    resp = requests.get(video_url, headers=headers)
    if resp.status_code != 200:
        return {}

    # استخراج JSON شامل metadata ویدیو
    data = re.search(r"var ytInitialPlayerResponse = ({.*?});", resp.text)
    if not data:
        return {}

    try:
        json_data = json.loads(data.group(1))
        video_details = json_data.get("videoDetails", {})
        microformat = json_data.get("microformat", {}).get("playerMicroformatRenderer", {})

        return {
            "description": video_details.get("shortDescription", ""),
            "likes": json_data.get("videoDetails", {}).get("likes", "نامشخص"),  # در اکثر موارد likes مستقیم نیست
            "comments": "Unavailable (needs API or dynamic content)",  # چون کامنت‌ها با JS بارگذاری می‌شن
            "published": microformat.get("publishDate", "unknown"),
            "views": video_details.get("viewCount", "0")
        }
    except Exception as e:
        return {}

def search_youtube_advanced(query, max_results=3):
    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
    response = requests.get(search_url, headers=headers)

    if response.status_code != 200:
        print("خطا در دریافت نتایج")
        return []

    match = re.search(r"var ytInitialData = ({.*?});</script>", response.text)
    if not match:
        print("داده‌ای پیدا نشد.")
        return []

    data = json.loads(match.group(1))
    videos = []

    try:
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
                length = video_data.get("lengthText", {}).get("simpleText", "unknown")

                # جزئیات کامل از صفحه ویدیو
                extra = get_video_details(video_id)
                sleep(1)  # تاخییر برای جلوگیری از بلاک شدن توسط یوتیوب

                videos.append({
                    "title": title,
                    "url": url,
                    "video_id": video_id,
                    "thumbnail": thumbnail,
                    "channel": channel,
                    "channel_url": channel_url,
                    "duration": length,
                    "views": extra.get("views", "unknown"),
                    "published": extra.get("published", "unknown"),
                    "likes": extra.get("likes", "unknown"),
                    "comments": extra.get("comments", "unknown"),
                    "description": extra.get("description", "")
                })

                if len(videos) >= max_results:
                    return videos

        return videos

    except Exception as e:
        print("خطا در پردازش:", e)
        return []