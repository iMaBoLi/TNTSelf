import requests
from typing import Dict, List, Optional

class FootballDataAPI:
    def __init__(self, api_key: str):
        self.base_url = "https://api.football-data.org/v4"
        self.headers = {'X-Auth-Token': api_key}
        self._cache = {
            'players': [],
            'teams': [],
            'competitions': []
        }
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        try:
            response = requests.get(endpoint, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {'error': str(e)}
    
    def _search_in_cache(self, cache_key: str, name: str) -> List[Dict]:
        if not self._cache[cache_key]:
            self._load_all_data(cache_key)
        return [item for item in self._cache[cache_key] 
                if name.lower() in item.get('name', '').lower()]
    
    def _load_all_data(self, data_type: str):
        if data_type == 'players':
            competitions = self.get_all_competitions()
            for comp in competitions:
                teams = self.get_competition_teams(comp['code'])['teams']
                for team in teams:
                    players = self.get_team_players(team['id']).get('players', [])
                    self._cache['players'].extend(players)
        
        elif data_type == 'teams':
            competitions = self.get_all_competitions()
            for comp in competitions:
                teams = self.get_competition_teams(comp['code'])['teams']
                self._cache['teams'].extend(teams)
        
        elif data_type == 'competitions':
            result = self._make_request(f"{self.base_url}/competitions")
            self._cache['competitions'] = result.get('competitions', [])
    
    def search_players(self, player_name: str) -> List[Dict]:
        return self._search_in_cache('players', player_name)
    
    def get_player_details(self, player_id: int) -> Dict:
        endpoint = f"{self.base_url}/players/{player_id}"
        return self._make_request(endpoint)
    
    def search_teams(self, team_name: str) -> List[Dict]:
        return self._search_in_cache('teams', team_name)
    
    def get_team_details(self, team_id: int) -> Dict:
        endpoint = f"{self.base_url}/teams/{team_id}"
        return self._make_request(endpoint)
    
    def get_team_players(self, team_id: int) -> Dict:
        endpoint = f"{self.base_url}/teams/{team_id}/players"
        return self._make_request(endpoint)
    
    def search_competitions(self, competition_name: str) -> List[Dict]:
        return self._search_in_cache('competitions', competition_name)
    
    def get_all_competitions(self) -> List[Dict]:
        if not self._cache['competitions']:
            self._load_all_data('competitions')
        return self._cache['competitions']
    
    def get_competition_details(self, competition_code: str) -> Dict:
        endpoint = f"{self.base_url}/competitions/{competition_code}"
        return self._make_request(endpoint)
    
    def get_competition_teams(self, competition_code: str) -> Dict:
        endpoint = f"{self.base_url}/competitions/{competition_code}/teams"
        return self._make_request(endpoint)
            
foot = FootballDataAPI("961e1b29aa7d40fdbf4aac14a291ef3b")