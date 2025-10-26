"""
NFL data fetching module using nfl-data-py.
Handles schedules, team stats, and play-by-play data.
"""

import nfl_data_py as nfl
import pandas as pd
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
from datetime import datetime, timedelta


class NFLDataFetcher:
    """Fetches and caches NFL data from nfl-data-py."""

    def __init__(self, cache_dir: str = "./cache", cache_hours: int = 24):
        """
        Initialize NFL data fetcher.

        Args:
            cache_dir: Directory for caching data
            cache_hours: Hours before cache expires
        """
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

    def get_current_week_schedule(self, season: int = 2025) -> List[Dict[str, Any]]:
        """
        Get schedule for the current week.

        Args:
            season: NFL season year

        Returns:
            List of games with team info and game details
        """
        cache_file = self.cache_dir / f"schedule_{season}_current_week.json"

        # Try to read from cache
        cached_data = self._read_cache(cache_file)
        if cached_data is not None:
            return cached_data

        # Fetch fresh data
        # Reason: nfl-data-py provides schedules with game_id, home/away teams, week, etc.
        schedule_df = nfl.import_schedules([season])

        # Get current week (most recent week with games)
        current_date = datetime.now()
        schedule_df['gameday'] = pd.to_datetime(schedule_df['gameday'])

        # Find current or next week
        # Reason: Filter to games happening this week or next upcoming week
        upcoming_games = schedule_df[schedule_df['gameday'] >= current_date].sort_values('gameday')

        if len(upcoming_games) == 0:
            # No upcoming games, get most recent week
            current_week = schedule_df['week'].max()
        else:
            current_week = upcoming_games.iloc[0]['week']

        # Get all games for current week
        week_schedule = schedule_df[schedule_df['week'] == current_week]

        # Convert to list of dicts
        games = []
        for _, game in week_schedule.iterrows():
            games.append({
                'game_id': game.get('game_id', ''),
                'season': int(game.get('season', season)),
                'week': int(game.get('week', current_week)),
                'gameday': str(game.get('gameday', '')),
                'gametime': str(game.get('gametime', '')),
                'away_team': game.get('away_team', ''),
                'home_team': game.get('home_team', ''),
                'away_score': int(game.get('away_score', 0)) if pd.notna(game.get('away_score')) else None,
                'home_score': int(game.get('home_score', 0)) if pd.notna(game.get('home_score')) else None,
                'location': game.get('location', ''),
                'roof': game.get('roof', ''),
                'surface': game.get('surface', ''),
            })

        # Cache the results
        self._write_cache(cache_file, games)

        return games

    def get_team_stats(self, season: int = 2025) -> Dict[str, Dict[str, Any]]:
        """
        Get comprehensive team statistics.

        Args:
            season: NFL season year

        Returns:
            Dictionary mapping team abbreviation to stats
        """
        cache_file = self.cache_dir / f"team_stats_{season}.json"

        # Try to read from cache
        cached_data = self._read_cache(cache_file)
        if cached_data is not None:
            return cached_data

        # Fetch weekly data and aggregate
        weekly_df = nfl.import_weekly_data([season])

        # Group by team and aggregate statistics
        team_stats = {}

        for team in weekly_df['recent_team'].unique():
            if pd.isna(team):
                continue

            team_data = weekly_df[weekly_df['recent_team'] == team]

            # Calculate aggregate stats
            stats = {
                'team': team,
                'games_played': len(team_data),
                'passing_yards': float(team_data['passing_yards'].sum()),
                'rushing_yards': float(team_data['rushing_yards'].sum()),
                'total_yards': float(team_data['passing_yards'].sum() + team_data['rushing_yards'].sum()),
                'touchdowns': float(team_data['passing_tds'].sum() + team_data['rushing_tds'].sum()),
                'interceptions': float(team_data['interceptions'].sum()),
                'sacks_taken': float(team_data['sacks'].sum()) if 'sacks' in team_data.columns else 0,
                'completions': float(team_data['completions'].sum()),
                'attempts': float(team_data['attempts'].sum()),
                'completion_pct': float(team_data['completions'].sum() / team_data['attempts'].sum() * 100) if team_data['attempts'].sum() > 0 else 0,
            }

            team_stats[team] = stats

        # Cache the results
        self._write_cache(cache_file, team_stats)

        return team_stats

    def get_team_records(self, season: int = 2025) -> Dict[str, Dict[str, int]]:
        """
        Get win-loss records for all teams.

        Args:
            season: NFL season year

        Returns:
            Dictionary mapping team to wins/losses/ties
        """
        cache_file = self.cache_dir / f"team_records_{season}.json"

        # Try to read from cache
        cached_data = self._read_cache(cache_file)
        if cached_data is not None:
            return cached_data

        # Fetch schedule data
        schedule_df = nfl.import_schedules([season])

        # Calculate records
        records = {}

        # Get all teams
        all_teams = set(schedule_df['home_team'].unique()) | set(schedule_df['away_team'].unique())
        all_teams.discard(None)

        for team in all_teams:
            # Home games
            home_games = schedule_df[schedule_df['home_team'] == team]
            # Away games
            away_games = schedule_df[schedule_df['away_team'] == team]

            wins = 0
            losses = 0
            ties = 0

            # Count home wins/losses
            for _, game in home_games.iterrows():
                if pd.isna(game['home_score']) or pd.isna(game['away_score']):
                    continue  # Game not played yet
                if game['home_score'] > game['away_score']:
                    wins += 1
                elif game['home_score'] < game['away_score']:
                    losses += 1
                else:
                    ties += 1

            # Count away wins/losses
            for _, game in away_games.iterrows():
                if pd.isna(game['home_score']) or pd.isna(game['away_score']):
                    continue  # Game not played yet
                if game['away_score'] > game['home_score']:
                    wins += 1
                elif game['away_score'] < game['home_score']:
                    losses += 1
                else:
                    ties += 1

            records[team] = {
                'wins': wins,
                'losses': losses,
                'ties': ties,
                'win_pct': wins / (wins + losses) if (wins + losses) > 0 else 0.0
            }

        # Cache the results
        self._write_cache(cache_file, records)

        return records

    def get_play_by_play_data(self, season: int = 2025) -> pd.DataFrame:
        """
        Get play-by-play data for EPA and advanced metrics.

        Args:
            season: NFL season year

        Returns:
            DataFrame with play-by-play data including EPA
        """
        # Reason: Play-by-play data is large, so we cache it as parquet for efficiency
        cache_file = self.cache_dir / f"pbp_{season}.parquet"

        if cache_file.exists() and self._is_cache_valid(cache_file):
            return pd.read_parquet(cache_file)

        # Fetch play-by-play data (includes EPA by default)
        pbp_df = nfl.import_pbp_data([season], cache=True)

        # Save to cache
        pbp_df.to_parquet(cache_file)

        return pbp_df
