"""
Temporal Data Manager - Ensures analytics only use data available at game time.
Critical for accurate historical backtesting.
"""

import pandas as pd
import nfl_data_py as nfl
from typing import Dict, List, Tuple
from datetime import datetime


class TemporalDataManager:
    """
    Manages point-in-time data snapshots for accurate predictions.
    Ensures analytics only see data that was available when the game was played.
    """

    def __init__(self, season: int = 2024):
        """
        Initialize temporal data manager.

        Args:
            season: NFL season year
        """
        self.season = season
        self.schedule_df = None
        self.pbp_df = None
        self._load_data()

    def _load_data(self):
        """Load complete season data."""
        self.schedule_df = nfl.import_schedules([self.season])
        try:
            self.pbp_df = nfl.import_pbp_data([self.season], cache=True)
        except:
            self.pbp_df = None

    def get_team_stats_before_week(self, team: str, week: int) -> Dict:
        """
        Get team statistics calculated ONLY from games before the specified week.

        Args:
            team: Team abbreviation
            week: Week number

        Returns:
            Dictionary of team statistics before this week
        """
        # Filter to games before this week
        team_games = self.schedule_df[
            ((self.schedule_df['home_team'] == team) |
             (self.schedule_df['away_team'] == team)) &
            (self.schedule_df['week'] < week) &
            (self.schedule_df['home_score'].notna())  # Only completed games
        ].copy()

        if len(team_games) == 0:
            return self._default_stats()

        # Calculate statistics
        points_for = 0
        points_against = 0
        wins = 0
        losses = 0
        ties = 0

        for _, game in team_games.iterrows():
            is_home = game['home_team'] == team

            if is_home:
                team_score = game['home_score']
                opp_score = game['away_score']
            else:
                team_score = game['away_score']
                opp_score = game['home_score']

            points_for += team_score
            points_against += opp_score

            if team_score > opp_score:
                wins += 1
            elif team_score < opp_score:
                losses += 1
            else:
                ties += 1

        games_played = len(team_games)

        return {
            'games_played': games_played,
            'wins': wins,
            'losses': losses,
            'ties': ties,
            'win_pct': wins / games_played if games_played > 0 else 0,
            'points_for': points_for,
            'points_against': points_against,
            'points_per_game': points_for / games_played if games_played > 0 else 0,
            'points_against_per_game': points_against / games_played if games_played > 0 else 0,
            'point_differential': (points_for - points_against) / games_played if games_played > 0 else 0,
            'pythagorean_wins': self._calculate_pythagorean_wins(points_for, points_against, games_played)
        }

    def get_recent_form(self, team: str, week: int, last_n_games: int = 3) -> Dict:
        """
        Get team's recent form (momentum) before the specified week.

        Args:
            team: Team abbreviation
            week: Week number
            last_n_games: Number of recent games to consider

        Returns:
            Recent form statistics
        """
        team_games = self.schedule_df[
            ((self.schedule_df['home_team'] == team) |
             (self.schedule_df['away_team'] == team)) &
            (self.schedule_df['week'] < week) &
            (self.schedule_df['home_score'].notna())
        ].sort_values('week', ascending=False).head(last_n_games)

        if len(team_games) == 0:
            return {'recent_wins': 0, 'recent_games': 0, 'recent_win_pct': 0.5, 'momentum_score': 50}

        recent_wins = 0
        total_margin = 0

        for _, game in team_games.iterrows():
            is_home = game['home_team'] == team

            if is_home:
                team_score = game['home_score']
                opp_score = game['away_score']
            else:
                team_score = game['away_score']
                opp_score = game['home_score']

            if team_score > opp_score:
                recent_wins += 1

            total_margin += (team_score - opp_score)

        recent_games = len(team_games)
        recent_win_pct = recent_wins / recent_games if recent_games > 0 else 0.5
        avg_margin = total_margin / recent_games if recent_games > 0 else 0

        # Momentum score: 0-100, with 50 as neutral
        momentum_score = 50 + (recent_win_pct - 0.5) * 50 + (avg_margin / 35 * 25)
        momentum_score = max(0, min(100, momentum_score))

        return {
            'recent_wins': recent_wins,
            'recent_games': recent_games,
            'recent_win_pct': recent_win_pct,
            'avg_recent_margin': avg_margin,
            'momentum_score': momentum_score
        }

    def get_turnover_stats_before_week(self, team: str, week: int) -> Dict:
        """
        Get turnover statistics before specified week from play-by-play data.

        Args:
            team: Team abbreviation
            week: Week number

        Returns:
            Turnover statistics
        """
        if self.pbp_df is None or self.pbp_df.empty:
            return {
                'turnovers_forced': 0,
                'turnovers_committed': 0,
                'turnover_margin': 0,
                'turnover_margin_per_game': 0.0,
                'games': 0
            }

        # Filter play-by-play data to before this week
        team_pbp = self.pbp_df[
            ((self.pbp_df['posteam'] == team) | (self.pbp_df['defteam'] == team)) &
            (self.pbp_df['week'] < week)
        ]

        if len(team_pbp) == 0:
            return {
                'turnovers_forced': 0,
                'turnovers_committed': 0,
                'turnover_margin': 0,
                'turnover_margin_per_game': 0.0,
                'games': 0
            }

        # Turnovers committed (when team has ball)
        offense_plays = team_pbp[team_pbp['posteam'] == team]
        turnovers_committed = offense_plays['interception'].sum() + offense_plays['fumble_lost'].sum()

        # Turnovers forced (when team is on defense)
        defense_plays = team_pbp[team_pbp['defteam'] == team]
        turnovers_forced = defense_plays['interception'].sum() + defense_plays['fumble_lost'].sum()

        # Games played (unique week numbers)
        games = len(team_pbp['week'].unique())

        return {
            'turnovers_forced': int(turnovers_forced),
            'turnovers_committed': int(turnovers_committed),
            'turnover_margin': int(turnovers_forced - turnovers_committed),
            'turnover_margin_per_game': (turnovers_forced - turnovers_committed) / games if games > 0 else 0,
            'games': games
        }

    def calculate_elo_at_week(self, week: int, k_factor: float = 20,
                             initial_rating: float = 1500, home_advantage: float = 65) -> Dict[str, float]:
        """
        Calculate Elo ratings for all teams at a specific week.
        Only uses games before this week.

        Args:
            week: Week number
            k_factor: Elo K-factor
            initial_rating: Starting Elo rating
            home_advantage: Home field advantage in Elo points

        Returns:
            Dictionary mapping team to Elo rating at that point in time
        """
        # Get all teams
        teams = set(self.schedule_df['home_team'].unique()) | set(self.schedule_df['away_team'].unique())
        teams.discard(None)

        # Initialize Elo ratings
        elo_ratings = {team: initial_rating for team in teams}

        # Process games in order up to but not including this week
        games_before = self.schedule_df[
            (self.schedule_df['week'] < week) &
            (self.schedule_df['home_score'].notna())
        ].sort_values(['week', 'gameday'])

        for _, game in games_before.iterrows():
            home_team = game['home_team']
            away_team = game['away_team']
            home_score = game['home_score']
            away_score = game['away_score']

            # Current ratings
            home_rating = elo_ratings[home_team]
            away_rating = elo_ratings[away_team]

            # Expected scores
            home_expected = 1 / (1 + 10 ** ((away_rating - (home_rating + home_advantage)) / 400))
            away_expected = 1 - home_expected

            # Actual results
            if home_score > away_score:
                home_actual, away_actual = 1.0, 0.0
            elif away_score > home_score:
                home_actual, away_actual = 0.0, 1.0
            else:
                home_actual, away_actual = 0.5, 0.5

            # Update ratings
            elo_ratings[home_team] = home_rating + k_factor * (home_actual - home_expected)
            elo_ratings[away_team] = away_rating + k_factor * (away_actual - away_expected)

        return elo_ratings

    def _calculate_pythagorean_wins(self, points_for: float, points_against: float, games: int) -> float:
        """
        Calculate Pythagorean expected wins.

        Formula: wins = games * (PF^2.37 / (PF^2.37 + PA^2.37))
        """
        if points_for == 0 and points_against == 0:
            return games * 0.5

        exponent = 2.37
        expected_win_pct = (points_for ** exponent) / (points_for ** exponent + points_against ** exponent)
        return expected_win_pct * games

    def _default_stats(self) -> Dict:
        """Return default statistics for teams with no prior games."""
        return {
            'games_played': 0,
            'wins': 0,
            'losses': 0,
            'ties': 0,
            'win_pct': 0.5,
            'points_for': 0,
            'points_against': 0,
            'points_per_game': 21,  # League average
            'points_against_per_game': 21,
            'point_differential': 0,
            'pythagorean_wins': 0
        }
