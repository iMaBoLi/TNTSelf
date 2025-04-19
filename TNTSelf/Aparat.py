import requests
import re
import json
from bs4 import BeautifulSoup

def get_aparat_video_info(video_url):
    response = requests.get(video_url)
    soup = BeautifulSoup(response.text, 'html.parser')

    script_tags = soup.find_all('script')

    player_data_script = None
    for script in script_tags:
        if script.string and 'window.__PLAYER_CONFIG__' in script.string:
            player_data_script = script.string
            break

    if not player_data_script:
        print("اطلاعات ویدیو یافت نشد (اسکریپت موردنظر موجود نیست).")
        return None

    try:
        match = re.search(r'window\.__PLAYER_CONFIG__\s*=\s*({.*?});\s*$', player_data_script, re.DOTALL)
        if not match:
            print("ساختار JSON یافت نشد.")
            return None

        data = json.loads(match.group(1))
        video = data['video']
        file_list = video.get('file_list', {})

        qualities = {quality: info['url'] for quality, info in file_list.items()}

        video_info = {
            "title": video.get('title'),
            "description": video.get('description'),
            "video_id": video.get('id'),
            "username": video.get('username'),
            "publish_date": video.get('publish_date'),
            "visit_count": video.get('visit_cnt'),
            "thumbnail": video.get('poster'),
            "qualities": qualities
        }

        return video_info
    except Exception as e:
        print("خطا در پردازش JSON:", e)
        return None