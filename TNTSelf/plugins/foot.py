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
            
            name_element = player.find("td", class_="hauptlink")
            player_info["name"] = name_element.get_text(strip=True) if name_element else None
            player_info["profile_url"] = base_url + name_element.find("a")["href"] if name_element and name_element.find("a") else None
            
            info_cells = player.find_all("td", class_="zentriert")
            player_info["age"] = info_cells[0].get_text(strip=True) if len(info_cells) > 0 else None
            nationality_element = player.find("img", class_="flaggenrahmen")
            player_info["nationality"] = nationality_element["title"] if nationality_element else None
            
            player_info["position"] = info_cells[1].get_text(strip=True) if len(info_cells) > 1 else None
            
            team_element = player.find("td", class_="vereinsname")
            player_info["current_team"] = team_element.get_text(strip=True) if team_element else None
            player_info["team_url"] = base_url + team_element.find("a")["href"] if team_element and team_element.find("a") else None
            
            market_value_element = player.find("td", class_="rechts hauptlink")
            player_info["market_value"] = market_value_element.get_text(strip=True) if market_value_element else None
            
            if player_info["profile_url"]:
                try:
                    player_response = requests.get(player_info["profile_url"], headers=headers)
                    player_soup = BeautifulSoup(player_response.text, "html.parser")
                    
                    personal_data = player_soup.find("div", class_="info-table")
                    if personal_data:
                        for row in personal_data.find_all("tr"):
                            key = row.find("th").get_text(strip=True).lower().replace(":", "")
                            value = row.find("td").get_text(strip=True)
                            player_info[key] = value
                    
                    performance_data = {}
                    performance_table = player_soup.find("table", class_="items")
                    if performance_table:
                        for row in performance_table.find_all("tr")[1:]:
                            cells = row.find_all("td")
                            if len(cells) > 2:
                                competition = cells[1].get_text(strip=True)
                                apps = cells[2].get_text(strip=True)
                                goals = cells[3].get_text(strip=True)
                                assists = cells[4].get_text(strip=True)
                                
                                performance_data[competition] = {
                                    "appearances": apps,
                                    "goals": goals,
                                    "assists": assists
                                }
                    
                    player_info["performance"] = performance_data
                    
                except Exception:
                    pass
            
            players_data["players"].append(player_info)
            
        return players_data
    
    except requests.exceptions.RequestException as e:
        return {"error": f"Request failed: {str(e)}"}
    except Exception as e:
        return {"error": f"An error occurred: {str(e)}"}