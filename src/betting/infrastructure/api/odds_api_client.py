# PURPOSE: Client for The Odds API

from typing import List, Dict, Optional
import aiohttp
from rich.console import Console
from betting.domain.models.game import Game, BookmakerOdds
from betting.config.settings import settings
from betting.infrastructure.api.api_cache import ApiCache


class OddsAPIClient:
    """Client for The Odds API"""

    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.ODDS_API_KEY
        self.base_url = settings.ODDS_API_BASE_URL
        self.console = Console()
        self.cache = ApiCache()
    
    async def fetch_mlb_h2h_odds(self, bookmakers: List[str]) -> List:
        """
        Fetch mlb h2h odds from The Odds API
        
        Args:
            bookmakers: List of bookmaker keys to fetch odds from
        
        Returns:
            List of Game objects with odds
        """
        url = f"{self.base_url}/sports/baseball_mlb/odds/"
        
        params = {
            'apiKey': self.api_key,
            'regions': 'us',
            'markets': 'h2h',
            'oddsFormat': 'american',
            'bookmakers': ','.join(bookmakers)
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status == 401:
                        self.console.print("[red]Invalid API key. Check ODDS_API_KEY.[/red]")
                        return []
                    
                    if response.status != 200:
                        self.console.print(f"[red]API Error: {response.status}[/red]")
                        return []
                    
                    data = await response.json()
                    return self._parse_odds_response(data)
                    
            except Exception as e:
                self.console.print(f"[red]Error fetching odds: {str(e)}[/red]")
                return []

    async def fetch_nba_h2h_odds(self, bookmakers: List[str]) -> List:
        """
        Fetch nba h2h odds from The Odds API
        
        Args:
            bookmakers: List of bookmaker keys to fetch odds from
        
        Returns:
            List of Game objects with odds
        """
        url = f"{self.base_url}/sports/basketball_nba/odds/"
        
        params = {
            'apiKey': self.api_key,
            'regions': 'us',
            'markets': 'h2h',
            'oddsFormat': 'american',
            'bookmakers': ','.join(bookmakers)
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status == 401:
                        self.console.print("[red]Invalid API key. Check ODDS_API_KEY.[/red]")
                        return []
                    
                    if response.status != 200:
                        self.console.print(f"[red]API Error: {response.status}[/red]")
                        return []
                    
                    data = await response.json()
                    return self._parse_odds_response(data)
                    
            except Exception as e:
                self.console.print(f"[red]Error fetching odds: {str(e)}[/red]")
                return []
    
    def _parse_odds_response(self, data: List[Dict]) -> List:
        """
        Parse The Odds API response into Game objects
        
        Args:
            data: Raw JSON response from API
        
        Returns:
            List of Game objects
        """
        games = []
        
        for event in data:
            game_id = event.get('id', '')
            bookmakers_data = {}
            
            for bookmaker in event.get('bookmakers', []):
                bookmaker_name = bookmaker['key']
                markets = bookmaker.get('markets', [])
                
                for market in markets:
                    if market['key'] == 'h2h':
                        outcomes = market['outcomes']
                        if len(outcomes) == 2:
                            # Find home and away odds
                            home_outcome = next((o for o in outcomes if o['name'] == event['home_team']), None)
                            away_outcome = next((o for o in outcomes if o['name'] == event['away_team']), None)
                            
                            if home_outcome and away_outcome:
                                from datetime import datetime
                                bookmakers_data[bookmaker_name] = BookmakerOdds(
                                    bookmaker=bookmaker_name,
                                    home_odds=home_outcome['price'],
                                    away_odds=away_outcome['price']
                                )
            
            if bookmakers_data:
                from datetime import datetime
                games.append(Game(
                    game_id=game_id,
                    sport_key=event['sport_key'],
                    commence_time=datetime.fromisoformat(event['commence_time'].replace('Z', '+00:00')),
                    home_team=event['home_team'],
                    away_team=event['away_team'],
                    bookmakers=bookmakers_data
                ))
        
        return games

    async def fetch_events(self, sport_key: str) -> List[Dict]:
        """
        Fetch events for a sport (FREE endpoint, no quota cost).

        Args:
            sport_key: Odds API sport key (e.g. 'baseball_mlb')

        Returns:
            List of event dicts
        """
        cached = self.cache.get(sport_key, "events")
        if cached is not None:
            return cached

        url = f"{self.base_url}/sports/{sport_key}/events"
        params = {"apiKey": self.api_key}

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status != 200:
                        self.console.print(f"[red]API Error fetching events: {response.status}[/red]")
                        return []
                    data = await response.json()
                    self.cache.put(data, sport_key, "events")
                    return data
            except Exception as e:
                self.console.print(f"[red]Error fetching events: {e}[/red]")
                return []

    async def fetch_game_odds(
        self, sport_key: str, markets: str, bookmakers: List[str]
    ) -> List[Dict]:
        """
        Fetch game-level odds (h2h, spreads, totals) for a sport.

        Args:
            sport_key: Odds API sport key
            markets: Comma-separated market keys (e.g. 'h2h,spreads,totals')
            bookmakers: List of bookmaker keys

        Returns:
            Raw list of event dicts with odds
        """
        cache_key = markets.replace(",", "_")
        cached = self.cache.get(sport_key, cache_key)
        if cached is not None:
            return cached

        url = f"{self.base_url}/sports/{sport_key}/odds/"
        params = {
            "apiKey": self.api_key,
            "regions": "us",
            "markets": markets,
            "oddsFormat": "american",
            "bookmakers": ",".join(bookmakers),
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status != 200:
                        self.console.print(f"[red]API Error fetching game odds: {response.status}[/red]")
                        return []
                    data = await response.json()
                    self.cache.put(data, sport_key, cache_key)
                    return data
            except Exception as e:
                self.console.print(f"[red]Error fetching game odds: {e}[/red]")
                return []

    async def fetch_event_odds(
        self,
        sport_key: str,
        event_id: str,
        markets: str,
        bookmakers: List[str],
    ) -> Optional[Dict]:
        """
        Fetch odds for a specific event (used for player props).

        Args:
            sport_key: Odds API sport key
            event_id: Event ID
            markets: Comma-separated market keys
            bookmakers: List of bookmaker keys

        Returns:
            Event dict with odds or None
        """
        cached = self.cache.get(sport_key, markets, event_id)
        if cached is not None:
            return cached

        url = f"{self.base_url}/sports/{sport_key}/events/{event_id}/odds"
        params = {
            "apiKey": self.api_key,
            "regions": "us",
            "markets": markets,
            "oddsFormat": "american",
            "bookmakers": ",".join(bookmakers),
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status != 200:
                        self.console.print(
                            f"[red]API Error fetching event odds ({event_id}): {response.status}[/red]"
                        )
                        return None
                    data = await response.json()
                    self.cache.put(data, sport_key, markets, event_id)
                    return data
            except Exception as e:
                self.console.print(f"[red]Error fetching event odds: {e}[/red]")
                return None
