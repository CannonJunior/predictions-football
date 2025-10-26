"""
ESPN API data fetching module.
Provides comprehensive NFL schedule, scores, and game data.
"""

import requests
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
from datetime import datetime, timedelta


class ESPNDataFetcher:
    """Fetches NFL data from ESPN's public API."""

    def __init__(self, cache_dir: str = "./cache", cache_hours: int = 6):
        """
        Initialize ESPN data fetcher.

        Args:
            cache_dir: Directory for caching data
            cache_hours: Hours before cache expires
        """
        self.base_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_hours = cache_hours

    def _is_cache_valid(self, cache_file: Path) -> bool:
        """Check if cache file is still valid."""
        if not cache_file.exists():
            return False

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

    def get_week_schedule(self, season: int = 2024, week: int = 1, season_type: int = 2) -> List[Dict[str, Any]]:
        """
        Get NFL schedule for a specific week.

        Args:
            season: NFL season year
            week: Week number (1-18 for regular season)
            season_type: 1=preseason, 2=regular season, 3=postseason

        Returns:
            List of games with details
        """
        cache_file = self.cache_dir / f"espn_schedule_{season}_type{season_type}_week{week}.json"

        # Try cache first
        cached_data = self._read_cache(cache_file)
        if cached_data is not None:
            return cached_data

        # Fetch from ESPN API
        # Reason: ESPN API uses dates parameter, we need to get scoreboard for the week
        url = f"{self.base_url}/scoreboard"
        params = {
            'seasontype': season_type,
            'week': week,
            'dates': season
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            games = []
            for event in data.get('events', []):
                competition = event.get('competitions', [{}])[0]
                competitors = competition.get('competitors', [])

                # Extract home and away teams
                home_team = None
                away_team = None
                for comp in competitors:
                    if comp.get('homeAway') == 'home':
                        home_team = comp
                    else:
                        away_team = comp

                if not home_team or not away_team:
                    continue

                # Extract odds if available
                odds_data = competition.get('odds', [{}])[0] if competition.get('odds') else {}

                game = {
                    'game_id': event.get('id', ''),
                    'season': season,
                    'season_type': season_type,
                    'week': week,
                    'date': event.get('date', ''),
                    'name': event.get('name', ''),
                    'short_name': event.get('shortName', ''),
                    'status': event.get('status', {}).get('type', {}).get('state', 'scheduled'),
                    'home_team': {
                        'id': home_team.get('id', ''),
                        'abbreviation': home_team.get('team', {}).get('abbreviation', ''),
                        'display_name': home_team.get('team', {}).get('displayName', ''),
                        'logo': home_team.get('team', {}).get('logo', ''),
                        'score': int(home_team.get('score', 0)) if home_team.get('score') else None,
                        'record': home_team.get('records', [{}])[0].get('summary', '') if home_team.get('records') else ''
                    },
                    'away_team': {
                        'id': away_team.get('id', ''),
                        'abbreviation': away_team.get('team', {}).get('abbreviation', ''),
                        'display_name': away_team.get('team', {}).get('displayName', ''),
                        'logo': away_team.get('team', {}).get('logo', ''),
                        'score': int(away_team.get('score', 0)) if away_team.get('score') else None,
                        'record': away_team.get('records', [{}])[0].get('summary', '') if away_team.get('records') else ''
                    },
                    'venue': {
                        'name': competition.get('venue', {}).get('fullName', ''),
                        'city': competition.get('venue', {}).get('address', {}).get('city', '')
                    },
                    'broadcast': competition.get('broadcasts', [{}])[0].get('names', []) if competition.get('broadcasts') else [],
                    'odds': {
                        'spread': float(odds_data.get('spread', 0)) if odds_data.get('spread') else None,
                        'over_under': float(odds_data.get('overUnder', 0)) if odds_data.get('overUnder') else None,
                        'details': odds_data.get('details', ''),
                        'over_odds': odds_data.get('overOdds', 0),
                        'under_odds': odds_data.get('underOdds', 0)
                    }
                }

                games.append(game)

            # Cache the results
            self._write_cache(cache_file, games)

            return games

        except requests.RequestException as e:
            print(f"Error fetching ESPN data: {e}")
            return []

    def get_all_weeks(self, season: int = 2024, season_type: int = 2, max_week: int = 18) -> Dict[int, List[Dict]]:
        """
        Get schedule for all weeks in the season.

        Args:
            season: NFL season year
            season_type: 2=regular season
            max_week: Maximum week number to fetch

        Returns:
            Dictionary mapping week number to list of games
        """
        all_weeks = {}
        for week in range(1, max_week + 1):
            games = self.get_week_schedule(season, week, season_type)
            if games:  # Only include weeks with games
                all_weeks[week] = games

        return all_weeks

    def get_current_week(self, season: int = 2024) -> int:
        """
        Determine the current NFL week based on game states.

        Args:
            season: NFL season year

        Returns:
            Current week number
        """
        # Check weeks sequentially to find the current one
        for week in range(1, 19):
            games = self.get_week_schedule(season, week)
            if not games:
                continue

            # If any game is in progress or scheduled (not completed), this is current week
            for game in games:
                status = game.get('status', 'scheduled')
                if status in ['in', 'scheduled']:
                    return week

        # Default to week 1 if can't determine
        return 1
