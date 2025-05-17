from TNTSelf import client
import requests
from bs4 import BeautifulSoup

TASNIMSERVICES = {
    "All": "0",
    "Political": "1",
    "Sports": "3",
    "Social": "2",
    "Economic": "7",
    "Culture": "4",
    "Markets": "1407",
    "Media": "9",
    "Provinces": "6",
    "International": "8",
    "Space and astronomy": "1486",
}

KHONLINESERVICES = {
    "All": "0",
    "Political": "Politics",
    "Sports": "sport",
    "Social": "society",
    "Economic": "Economy",
    "Culture": "culture",
    "Provinces": "Provinces",
    "Media": "multimedia",
    "Religion": "religion",
    "International": "World",
    "Health": "health",
    "History": "history",
    "Ai News": "Ai-news",
}

WASHINGTONPOSTSERVICES = {
    "All": "0",
    "Politics": "politics",
    "World": "world",
    "Sports": "sports",
    "Business": "business",
    "Technology": "technology",
    "Entertainment": "entertainment",
}

NYTIMESSERVICES = {
    "All": "0",
    "Politics": "politics",
    "World": "world",
    "Sports": "sports",
    "Business": "business",
    "Technology": "technology",
    "Arts": "arts",
}

BBCSERVICES = {
    "All": "0",
    "News": "news",
    "Sport": "sport",
    "Business": "business",
    "Culture": "culture",
    "Technology": "technology",
}

YJCSERVICES = {
    "All": "0",
    "Political": "1",
    "Sports": "3",
    "Social": "2",
    "Economic": "7",
    "Culture": "4",
    "International": "8",
    "Provinces": "6",
}

def tasnim_news(serviceid):
    if serviceid != "0":
        url = f"https://www.tasnimnews.com/fa/service/{serviceid}"
    else:
        url = "https://www.tasnimnews.com/fa"
        
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article.list-item")

    news_list = []

    for article in articles:
        link_tag = article.find("a", href=True)
        title_tag = article.find("h2", class_="title")
        summary_tag = article.find("h4", class_="lead")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": f"https://www.tasnimnews.com{link_tag['href']}" if link_tag else "",
            "image": img_tag["src"] if img_tag else ""
        }

        news_list.append(news)

    return news_list

def khabaronline_news(service):
    if service != "0":
        url = f"https://www.khabaronline.ir/service/{service}"
    else:
        url = "https://www.khabaronline.ir/"
    
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    news_items = soup.find_all("li", class_="News")
    
    news_list = []
    
    for item in news_items:
        img_tag = item.find("img")
        image = img_tag["src"] if img_tag and "src" in img_tag.attrs else ""

        title_tag = item.find("h3").find("a") if item.find("h3") else None
        title = title_tag.get_text(strip=True) if title_tag else ""
        
        link_tag = title_tag if title_tag else item.find("a", href=True)
        link = f"https://www.khabaronline.ir{link_tag['href']}" if link_tag else ""
        
        time_tag = item.find("a", title=True)
        time = time_tag["title"] if time_tag and "title" in time_tag.attrs else ""
        
        summary_tag = item.find("h4")
        summary = summary_tag.get_text(strip=True) if summary_tag else ""
        
        news = {
            "title": title,
            "summary": summary,
            "time": time,
            "link": link,
            "image": image,
        }
        
        news_list.append(news)
        
    return news_list

def washingtonpost_news(service):
    if service != "0":
        url = f"https://www.washingtonpost.com/{service}/"
    else:
        url = "https://www.washingtonpost.com/"
    
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article")
    
    news_list = []
    
    for article in articles:
        title_tag = article.find("h2") or article.find("h3")
        link_tag = article.find("a", href=True)
        summary_tag = article.find("p")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": link_tag["href"] if link_tag else "",
            "image": img_tag["src"] if img_tag and "src" in img_tag.attrs else ""
        }
        
        news_list.append(news)
        
    return news_list

def nytimes_news(service):
    if service != "0":
        url = f"https://www.nytimes.com/section/{service}"
    else:
        url = "https://www.nytimes.com/"
    
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article")
    
    news_list = []
    
    for article in articles:
        title_tag = article.find("h2") or article.find("h3")
        link_tag = article.find("a", href=True)
        summary_tag = article.find("p")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": f"https://www.nytimes.com{link_tag['href']}" if link_tag and not link_tag["href"].startswith("http") else link_tag["href"] if link_tag else "",
            "image": img_tag["src"] if img_tag and "src" in img_tag.attrs else ""
        }
        
        news_list.append(news)
        
    return news_list

def bbc_news(service):
    if service != "0":
        url = f"https://www.bbc.com/{service}"
    else:
        url = "https://www.bbc.com/"
    
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article")
    
    news_list = []
    
    for article in articles:
        title_tag = article.find("h2") or article.find("h3")
        link_tag = article.find("a", href=True)
        summary_tag = article.find("p")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": link_tag["href"] if link_tag else "",
            "image": img_tag["src"] if img_tag and "src" in img_tag.attrs else ""
        }
        
        news_list.append(news)
        
    return news_list

def yjc_news(serviceid):
    if serviceid != "0":
        url = f"https://www.yjc.ir/fa/service/{serviceid}"
    else:
        url = "https://www.yjc.ir/fa"
    
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article.list-item")
    
    news_list = []
    
    for article in articles:
        link_tag = article.find("a", href=True)
        title_tag = article.find("h2", class_="title")
        summary_tag = article.find("h4", class_="lead")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": f"https://www.yjc.ir{link_tag['href']}" if link_tag else "",
            "image": img_tag["src"] if img_tag and "src" in img_tag.attrs else ""
        }
        
        news_list.append(news)
        
    return news_list

SITES = {
    "Tasnim": TASNIMSERVICES,
    "Khabar-Online": KHONLINESERVICES,
    "Washington-Post": WASHINGTONPOSTSERVICES,
    "NY-Times": NYTIMESSERVICES,
    "BBC": BBCSERVICES,
    "YJC": YJCSERVICES,
}

FUNCSITES = {
    "Tasnim": tasnim_news,
    "Khabar-Online": khabaronline_news,
    "Washington-Post": washingtonpost_news,
    "NY-Times": nytimes_news,
    "BBC": bbc_news,
    "YJC": yjc_news,
}