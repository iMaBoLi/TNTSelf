import requests
from bs4 import BeautifulSoup

class IranianNewsScraper:
    def fetch_tasnim(self):
        url = 'https://www.tasnimnews.com/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news-item')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.tasnimnews.com' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_yjc(self):
        url = 'https://www.yjc.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news-title')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.yjc.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_khabaronline(self):
        url = 'https://www.khabaronline.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.list-item')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.khabaronline.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_mehrnews(self):
        url = 'https://www.mehrnews.com/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.mehrnews.com' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_irna(self):
        url = 'https://www.irna.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.irna.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_tabnak(self):
        url = 'https://www.tabnak.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.tabnak.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_shahrekhabar(self):
        url = 'https://www.shahrekhabar.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://www.shahrekhabar.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines

    def fetch_vista(self):
        url = 'https://vista.ir/'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        items = soup.select('div.news')
        headlines = []
        for item in items[:5]:
            a_tag = item.find('a')
            if a_tag:
                title = a_tag.get_text(strip=True)
                link = 'https://vista.ir' + a_tag['href']
                headlines.append({'title': title, 'link': link})
        return headlines