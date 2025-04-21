import re
import requests
import json

headers = {
    "User-Agent": "Mozilla/5.0"
}

def get_video_info(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}&hl=en&gl=US"
    r = requests.get(url, headers=headers)
    if r.status_code != 200:
        return {"error": "Could not fetch video page"}

    # استخراج ytInitialPlayerResponse
    match = re.search(r'var ytInitialPlayerResponse = ({.*?});', r.text)
    if not match:
        return {"error": "Could not find player data"}
    player_data = json.loads(match.group(1))

    # استخراج ytInitialData (برای اطلاعات کامنت و لایک و کپشن)
    match_data = re.search(r'var ytInitialData = ({.*?});</script>', r.text)
    if not match_data:
        return {"error": "Could not find initial data"}
    data = json.loads(match_data.group(1))

    video_details = player_data.get("videoDetails", {})
    microformat = player_data.get("microformat", {}).get("playerMicroformatRenderer", {})

    # استخراج اطلاعات
    title = video_details.get("title")
    channel = video_details.get("author")
    channel_url = f"https://www.youtube.com/channel/{video_details.get('channelId')}"
    views = video_details.get("viewCount")
    published = microformat.get("publishDate")
    description = video_details.get("shortDescription")
    thumbnail = video_details.get("thumbnail", {}).get("thumbnails", [{}])[-1].get("url", "")
    duration = int(video_details.get("lengthSeconds", 0))

    # استخراج لایک‌ها (تقریبی از initialData)
    try:
        video_secondary = data['contents']['twoColumnWatchNextResults']['results']['results']['contents']
        for item in video_secondary:
            if 'videoPrimaryInfoRenderer' in item:
                primary = item['videoPrimaryInfoRenderer']
                buttons = primary.get('videoActions', {}).get('menuRenderer', {}).get('topLevelButtons', [])
                like_label = buttons[0]['toggleButtonRenderer']['defaultText']['accessibility']['accessibilityData']['label']
                likes = re.search(r'([\d,\.]+)', like_label).group(1).replace(',', '')
                break
            else:
                likes = "unknown"
    except:
        likes = "unknown"

    # استخراج تعداد کامنت
    try:
        comment_count = data['contents']['twoColumnWatchNextResults']['results']['results']['contents']
        for item in comment_count:
            if 'itemSectionRenderer' in item:
                comment_section = item['itemSectionRenderer']
                comment_count_text = comment_section.get('header', {}).get('commentsHeaderRenderer', {}).get('countText', {}).get('simpleText')
                break
            else:
                comment_count_text = "unknown"
    except:
        comment_count_text = "unknown"

    return {
        "title": title,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "video_id": video_id,
        "channel": channel,
        "channel_url": channel_url,
        "views": f"{views} views" if views else "unknown",
        "published_date": published,
        "duration_seconds": duration,
        "thumbnail": thumbnail,
        "likes": likes,
        "comments": comment_count_text,
        "description": description
    }

# تست با یه آیدی ویدیو واقعی
