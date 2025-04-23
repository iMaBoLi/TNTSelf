import requests
from typing import Dict, Optional

class FootballDataAPI:
    def __init__(self, api_key: str):
        self.base_url = "https://api.football-data.org/v4"
        self.headers = {'X-Auth-Token': api_key}
    
    def search_players(self, player_name: str, competition_code: Optional[str] = None) -> Dict:
        endpoint = f"{self.base_url}/players"
        params = {'name': player_name}
        if competition_code:
            params['competition'] = competition_code
        return self._make_request(endpoint, params)
    
    def get_player_details(self, player_id: int) -> Dict:
        endpoint = f"{self.base_url}/players/{player_id}"
        return self._make_request(endpoint)
    
    def search_teams(self, team_name: str, competition_code: Optional[str] = None) -> Dict:
        endpoint = f"{self.base_url}/teams"
        params = {'name': team_name}
        if competition_code:
            params['competition'] = competition_code
        return self._make_request(endpoint, params)
    
    def get_team_details(self, team_id: int) -> Dict:
        endpoint = f"{self.base_url}/teams/{team_id}"
        return self._make_request(endpoint)
    
    def get_team_players(self, team_id: int) -> Dict:
        endpoint = f"{self.base_url}/teams/{team_id}/players"
        return self._make_request(endpoint)
    
    def get_team_matches(self, team_id: int, date_from: Optional[str] = None, 
                        date_to: Optional[str] = None) -> Dict:
        endpoint = f"{self.base_url}/teams/{team_id}/matches"
        params = {}
        if date_from:
            params['dateFrom'] = date_from
        if date_to:
            params['dateTo'] = date_to
        return self._make_request(endpoint, params)
    
    def search_competitions(self, competition_name: str) -> Dict:
        endpoint = f"{self.base_url}/competitions"
        params = {'name': competition_name}
        return self._make_request(endpoint, params)
    
    def get_competition_details(self, competition_code: str) -> Dict:
        endpoint = f"{self.base_url}/competitions/{competition_code}"
        return self._make_request(endpoint)
    
    def get_competition_teams(self, competition_code: str) -> Dict:
        endpoint = f"{self.base_url}/competitions/{competition_code}/teams"
        return self._make_request(endpoint)
    
    def get_competition_standings(self, competition_code: str) -> Dict:
        endpoint = f"{self.base_url}/competitions/{competition_code}/standings"
        return self._make_request(endpoint)
    
    def search_coaches(self, coach_name: str) -> Dict:
        endpoint = f"{self.base_url}/coaches"
        params = {'name': coach_name}
        return self._make_request(endpoint, params)
    
    def get_coach_details(self, coach_id: int) -> Dict:
        endpoint = f"{self.base_url}/coaches/{coach_id}"
        return self._make_request(endpoint)
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        try:
            response = requests.get(endpoint, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {'error': str(e)}
            
foot = FootballDataAPI("961e1b29aa7d40fdbf4aac14a291ef3b")