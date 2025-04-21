import requests
import re
import json

def extract_video_info(video_url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(video_url, headers=headers)
        html_content = response.text

        initial_data = {}
        pattern = re.compile(r'var ytInitialData = ({.*?});', re.DOTALL)
        match = pattern.search(html_content)
        if match:
            initial_data = json.loads(match.group(1))

        video_details = {}
        if initial_data:
            video_primary = initial_data.get('contents', {}).get('twoColumnWatchNextResults', {}).get('results', {}).get('results', {}).get('contents', [{}])[0].get('videoPrimaryInfoRenderer', {})
            video_secondary = initial_data.get('contents', {}).get('twoColumnWatchNextResults', {}).get('results', {}).get('results', {}).get('contents', [{}])[1].get('videoSecondaryInfoRenderer', {})

            title = initial_data.get('contents', {}).get('twoColumnWatchNextResults', {}).get('results', {}).get('results', {}).get('contents', [{}])[0].get('videoPrimaryInfoRenderer', {}).get('title', {}).get('runs', [{}])[0].get('text', '')
            channel_name = video_secondary.get('owner', {}).get('videoOwnerRenderer', {}).get('title', {}).get('runs', [{}])[0].get('text', '')
            channel_url = 'https://www.youtube.com' + video_secondary.get('owner', {}).get('videoOwnerRenderer', {}).get('navigationEndpoint', {}).get('commandMetadata', {}).get('webCommandMetadata', {}).get('url', '')
            description = ''.join([item.get('text', '') for item in video_secondary.get('description', {}).get('runs', [])])
            view_count = video_primary.get('viewCount', {}).get('videoViewCountRenderer', {}).get('viewCount', {}).get('simpleText', '')
            like_count = video_primary.get('videoActions', {}).get('menuRenderer', {}).get('topLevelButtons', [{}])[0].get('toggleButtonRenderer', {}).get('defaultText', {}).get('simpleText', '')
            publish_date = video_primary.get('dateText', {}).get('simpleText', '')

            video_details = {
                'title': title,
                'channel': {
                    'name': channel_name,
                    'url': channel_url
                },
                'views': view_count,
                'likes': like_count,
                'publish_date': publish_date,
                'description': description,
                'url': video_url
            }

        return video_details

    except Exception as e:
        return {'error': str(e)}

def search_youtube(query, max_results=5):
    try:
        search_url = f"https://www.youtube.com/results?search_query={query}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(search_url, headers=headers)
        html_content = response.text

        video_links = re.findall(r'watch\?v=([a-zA-Z0-9_-]{11})', html_content)
        unique_video_ids = list(dict.fromkeys(video_links))[:max_results]

        results = []
        for video_id in unique_video_ids:
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            video_info = extract_video_info(video_url)
            if video_info and not video_info.get('error'):
                results.append(video_info)

        return results

    except Exception as e:
        return {'error': str(e)}