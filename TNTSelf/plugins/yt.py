import requests
import re
import json

def extract_video_info(video_url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # دریافت محتوای صفحه ویدیو
        response = requests.get(video_url, headers=headers)
        html_content = response.text
        
        # استخراج اطلاعات از JSON موجود در صفحه
        initial_data = {}
        pattern = re.compile(r'var ytInitialPlayerResponse = ({.*?});', re.DOTALL)
        match = pattern.search(html_content)
        if match:
            initial_data = json.loads(match.group(1))
        
        if not initial_data:
            pattern = re.compile(r'var ytInitialData = ({.*?});', re.DOTALL)
            match = pattern.search(html_content)
            if match:
                initial_data = json.loads(match.group(1))
        
        # استخراج اطلاعات پایه
        if initial_data:
            video_details = initial_data.get('videoDetails', {})
            microformat = initial_data.get('microformat', {}).get('playerMicroformatRenderer', {})
            
            # استخراج تعداد لایک‌ها
            like_count = 'N/A'
            for item in initial_data.get('contents', {}).get('twoColumnWatchNextResults', {}).get('results', {}).get('results', {}).get('contents', []):
                if 'videoPrimaryInfoRenderer' in item:
                    buttons = item['videoPrimaryInfoRenderer'].get('videoActions', {}).get('menuRenderer', {}).get('topLevelButtons', [])
                    for button in buttons:
                        if 'toggleButtonRenderer' in button:
                            like_count = button['toggleButtonRenderer'].get('defaultText', {}).get('simpleText', 'N/A')
                            break
            
            return {
                'title': video_details.get('title', 'N/A'),
                'channel': video_details.get('author', 'N/A'),
                'views': video_details.get('viewCount', 'N/A'),
                'likes': like_count,
                'description': video_details.get('shortDescription', 'N/A'),
                'duration': video_details.get('lengthSeconds', 'N/A'),
                'keywords': video_details.get('keywords', []),
                'is_live': video_details.get('isLiveContent', False),
                'upload_date': microformat.get('uploadDate', 'N/A'),
                'thumbnail': video_details.get('thumbnail', {}).get('thumbnails', [{}])[-1].get('url', 'N/A')
            }
        
        return {'error': 'Could not extract video data'}
    
    except Exception as e:
        return {'error': str(e)}

def search_youtube(query, max_results=5):
    try:
        search_url = f"https://www.youtube.com/results?search_query={query}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(search_url, headers=headers)
        html_content = response.text
        
        # استخراج لینک ویدیوها با روشی مطمئن‌تر
        video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html_content)
        unique_video_ids = list(dict.fromkeys(video_ids))[:max_results]
        
        results = []
        for video_id in unique_video_ids:
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            video_info = extract_video_info(video_url)
            if video_info and not video_info.get('error'):
                results.append(video_info)
        
        return results
    
    except Exception as e:
        return {'error': str(e)}

# تست با یک ویدیوی تصادفی