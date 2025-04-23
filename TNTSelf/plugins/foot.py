import requests
from bs4 import BeautifulSoup
import json

def scrape_transfermarkt_players(search_query):
    base_url = "https://www.transfermarkt.com"
    url = f"{base_url}/schnellsuche/ergebnis/schnellsuche?query={search_query}&type=player"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    players_data = {
        "search_query": search_query,
        "players": []
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        players = soup.find_all("tr", class_=["odd", "even"])
        
        if not players:
            return {"error": "No players found"}
        
        for player in players:
            player_info = {}
            
            # Name
            name_element = player.find("td", class_="hauptlink")
            player_info["name"] = name_element.get_text(strip=True) if name_element else None
            
            # Age - correctly extracted from the first column
            age_element = player.find("td", class_="zentriert").find("td")
            player_info["age"] = age_element.get_text(strip=True) if age_element else None
            
            # Nationality
            nationality_element = player.find("img", class_="flaggenrahmen")
            player_info["nationality"] = nationality_element["title"] if nationality_element else None
            
            # Position - correctly extracted from the second column
            position_element = player.find_all("td", class_="zentriert")[1]
            player_info["position"] = position_element.get_text(strip=True) if position_element else None
            
            # Current team - correctly extracted
            team_element = player.find("td", class_="vereinsname")
            player_info["current_team"] = team_element.get_text(strip=True) if team_element else None
            
            # Market value
            market_value_element = player.find("td", class_="rechts hauptlink")
            player_info["market_value"] = market_value_element.get_text(strip=True) if market_value_element else None
            
            players_data["players"].append(player_info)
            
        return players_data
    
    except requests.exceptions.RequestException as e:
        return {"error": f"Request failed: {str(e)}"}
    except Exception as e:
        return {"error": f"An error occurred: {str(e)}"}