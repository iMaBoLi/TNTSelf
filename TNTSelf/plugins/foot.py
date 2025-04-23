import requests
from bs4 import BeautifulSoup
import json

def tmarket_search(search_query):
    url = f"https://footba11.co/search?q={search_query}&type=player"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    players_data = []
    
    response = requests.get(url, headers=headers)

    soup = BeautifulSoup(response.text, "html.parser")
    players = soup.find_all("a", class_="result-item flex-row")

    for player in players:
        
        pinfo = player.find("div", class_="info flex-item")
        
        player_info = {}
        
        player_info["profile_url"] = player["href"] if "href" in player.attrs else None
        if player_info["profile_url"]:
            profile_id = player_info["profile_url"].split("/")[-2]
            player_info["profile_id"] = profile_id
        else:
            player_info["profile_id"] = None
            
        name_element = player.find("strong", class_="name flex-content")
        player_info["name"] = name_element.get_text(strip=True) if name_element else None
        
        img_element = player.find("div", class_="logo flex-item")
        img_element = img_element.find("img", class_="lazy")
        player_info["profile_image"] = img_element["data-lazy"] if img_element and "data-lazy" in img_element.attrs else None

        nationality_element = player.find("div", class_="country flex-item")
        nationality_element = nationality_element.find("span", class_="")
        player_info["nationality"] = nationality_element.get_text(strip=True) if nationality_element else None

        position_element = player.find("div", class_="position flex-item")
        player_info["position"] = position_element.get_text(strip=True) if position_element else None

        team_element = player.find("span", class_="team")
        player_info["current_team"] = team_element.get_text(strip=True) if team_element else None

        age_element = player.find("div", class_="birth-date flex-item")
        player_info["age"] = age_element.get_text(strip=True) if age_element else None
            
        players_data.append(player_info)
            
    return players_data