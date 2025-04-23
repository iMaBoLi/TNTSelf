import requests
from bs4 import BeautifulSoup
import json

def tmarket_search(search_query):
    base_url = "https://www.transfermarkt.com"
    url = f"{base_url}/schnellsuche/ergebnis/schnellsuche?query={search_query}&type=player"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    players_data = []
    
    response = requests.get(url, headers=headers)

    soup = BeautifulSoup(response.text, "html.parser")
    players = soup.find_all("tr", class_=["odd", "even"])

    for player in players:
        player_info = {}
            
        name_element = player.find("td", class_="hauptlink")
        player_info["name"] = name_element.get_text(strip=True) if name_element else None
        
        img_element = player.find("img", class_="")
        player_info["profile_image"] = img_element["src"] if img_element and "src" in img_element.attrs else None
            
        age_element = player.find_all("td", class_="zentriert")[1]
        player_info["age"] = age_element.get_text(strip=True) if age_element else None

        nationality_element = player.find("img", class_="flaggenrahmen")
        player_info["nationality"] = nationality_element["title"] if nationality_element else None

        position_element = player.find("span", class_="position")
        if position_element:
            position_text = position_element.get_text(strip=True)
            player_info["position"] = position_text.replace(nationality_element["title"], "") if nationality_element else position_text
        else:
            player_info["position"] = None

        team_element = player.find("span", class_="club")
        player_info["current_team"] = team_element.get_text(strip=True) if team_element else None

        market_value_element = player.find("td", class_="rechts hauptlink")
        player_info["market_value"] = market_value_element.get_text(strip=True) if market_value_element else None
            
        players_data.append(player_info)
            
    return players_data