"""
Betting odds data fetching module using The Odds API.
Handles spreads, moneylines, and over/under totals.
"""

import requests
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
from datetime import datetime, timedelta


class OddsDataFetcher:
    """Fetches betting odds from The Odds API."""

    def __init__(self, api_key: str, cache_dir: str = "./cache", cache_hours: int = 1):
        """
        Initialize odds data fetcher.

        Args:
            api_key: The Odds API key
            cache_dir: Directory for caching data
            cache_hours: Hours before cache expires (shorter for odds data)
        """
        self.api_key = api_key
        self.base_url = "https://api.the-odds-api.com/v4"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_hours = cache_hours

    def _is_cache_valid(self, cache_file: Path) -> bool:
        """
        Check if cache file is still valid.

        Args:
            cache_file: Path to cache file

        Returns:
            True if cache is valid, False otherwise
        """
        if not cache_file.exists():
            return False

        # Check if cache is expired
        mtime = datetime.fromtimestamp(cache_file.stat().st_mtime)
        expiration = mtime + timedelta(hours=self.cache_hours)
        return datetime.now() < expiration

    def _read_cache(self, cache_file: Path) -> Optional[Any]:
        """Read data from cache file."""
        if self._is_cache_valid(cache_file):
            with open(cache_file, 'r') as f:
                return json.load(f)
        return None

    def _write_cache(self, cache_file: Path, data: Any) -> None:
        """Write data to cache file."""
        with open(cache_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)

    def get_nfl_odds(self, sport: str = "americanfootball_nfl") -> List[Dict[str, Any]]:
        """
        Fetch current NFL odds including spreads and totals.

        Args:
            sport: Sport identifier (default: NFL)

        Returns:
            List of games with odds data
        """
        cache_file = self.cache_dir / f"odds_{sport}_current.json"

        # Try to read from cache (short expiration for odds)
        cached_data = self._read_cache(cache_file)
        if cached_data is not None:
            return cached_data

        # If no API key, return empty (graceful degradation)
        if not self.api_key or self.api_key.startswith("${"):
            print("Warning: No Odds API key configured. Skipping odds fetch.")
            return []

        # Fetch from API
        # Reason: The Odds API provides multiple markets in one call
        url = f"{self.base_url}/sports/{sport}/odds"
        params = {
            'apiKey': self.api_key,
            'regions': 'us',
            'markets': 'h2h,spreads,totals',
            'oddsFormat': 'american'
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            # Process and structure the odds data
            games_odds = []
            for game in data:
                game_data = {
                    'id': game.get('id', ''),
                    'commence_time': game.get('commence_time', ''),
                    'home_team': game.get('home_team', ''),
                    'away_team': game.get('away_team', ''),
                    'bookmakers': []
                }

                # Extract odds from bookmakers
                for bookmaker in game.get('bookmakers', []):
                    bookmaker_data = {
                        'name': bookmaker.get('title', ''),
                        'markets': {}
                    }

                    for market in bookmaker.get('markets', []):
                        market_key = market.get('key', '')
                        outcomes = []

                        for outcome in market.get('outcomes', []):
                            outcome_data = {
                                'name': outcome.get('name', ''),
                                'price': outcome.get('price', 0),
                            }

                            # Add point/spread for spreads market
                            if 'point' in outcome:
                                outcome_data['point'] = outcome['point']

                            outcomes.append(outcome_data)

                        bookmaker_data['markets'][market_key] = outcomes

                    game_data['bookmakers'].append(bookmaker_data)

                games_odds.append(game_data)

            # Cache the results
            self._write_cache(cache_file, games_odds)

            return games_odds

        except requests.RequestException as e:
            print(f"Error fetching odds data: {e}")
            return []

    def get_game_odds_summary(self, sport: str = "americanfootball_nfl") -> Dict[str, Dict[str, Any]]:
        """
        Get summarized odds for all games (average across bookmakers).

        Args:
            sport: Sport identifier

        Returns:
            Dictionary mapping game to summarized odds
        """
        all_odds = self.get_nfl_odds(sport)

        if not all_odds:
            return {}

        summary = {}

        for game in all_odds:
            game_key = f"{game['away_team']}_at_{game['home_team']}"

            # Calculate consensus odds (average or most common)
            spreads = []
            totals = []
            moneylines_home = []
            moneylines_away = []

            for bookmaker in game['bookmakers']:
                markets = bookmaker['markets']

                # Extract spreads
                if 'spreads' in markets:
                    for outcome in markets['spreads']:
                        if 'point' in outcome:
                            if outcome['name'] == game['home_team']:
                                spreads.append(outcome['point'])

                # Extract totals
                if 'totals' in markets:
                    for outcome in markets['totals']:
                        if 'point' in outcome:
                            totals.append(outcome['point'])

                # Extract moneylines
                if 'h2h' in markets:
                    for outcome in markets['h2h']:
                        if outcome['name'] == game['home_team']:
                            moneylines_home.append(outcome['price'])
                        elif outcome['name'] == game['away_team']:
                            moneylines_away.append(outcome['price'])

            # Calculate averages
            # Reason: Averaging across bookmakers gives consensus odds
            summary[game_key] = {
                'home_team': game['home_team'],
                'away_team': game['away_team'],
                'commence_time': game['commence_time'],
                'spread': sum(spreads) / len(spreads) if spreads else None,
                'total': sum(totals) / len(totals) if totals else None,
                'favorite': game['home_team'] if (spreads and sum(spreads) / len(spreads) < 0) else game['away_team'] if spreads else None,
                'moneyline_home': sum(moneylines_home) / len(moneylines_home) if moneylines_home else None,
                'moneyline_away': sum(moneylines_away) / len(moneylines_away) if moneylines_away else None,
            }

        return summary
