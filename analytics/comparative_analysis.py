"""
Analytics #2: Comparative Statistics
Uses Elo ratings and EPA to control for opponent quality.
"""

from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np


class ComparativeAnalysis:
    """
    Comparative analysis using Elo ratings and EPA metrics.
    Accounts for strength of schedule and opponent quality.
    """

    def __init__(self, k_factor: float = 20, initial_rating: float = 1500, home_advantage: float = 65):
        """
        Initialize comparative analyzer.

        Args:
            k_factor: Elo K-factor (higher = more volatile ratings)
            initial_rating: Starting Elo rating for all teams
            home_advantage: Elo points for home field advantage
        """
        self.k_factor = k_factor
        self.initial_rating = initial_rating
        self.home_advantage = home_advantage
        self.elo_ratings = {}
        self.epa_stats = {}

    def _calculate_expected_score(self, rating_a: float, rating_b: float) -> float:
        """
        Calculate expected score for team A against team B using Elo formula.

        Args:
            rating_a: Elo rating of team A
            rating_b: Elo rating of team B

        Returns:
            Expected score (0-1) for team A
        """
        # Reason: Standard Elo expected score formula
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

    def _update_elo(self, rating: float, expected: float, actual: float) -> float:
        """
        Update Elo rating based on game result.

        Args:
            rating: Current Elo rating
            expected: Expected score (0-1)
            actual: Actual result (1 for win, 0 for loss, 0.5 for tie)

        Returns:
            Updated Elo rating
        """
        return rating + self.k_factor * (actual - expected)

    def calculate_elo_ratings(self, schedule_df: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate Elo ratings for all teams based on game results.

        Args:
            schedule_df: DataFrame with game schedule and scores

        Returns:
            Dictionary mapping team to current Elo rating
        """
        # Initialize all teams to starting rating
        teams = set(schedule_df['home_team'].unique()) | set(schedule_df['away_team'].unique())
        teams.discard(None)

        elo_ratings = {team: self.initial_rating for team in teams}

        # Sort games by date
        schedule_df = schedule_df.sort_values('gameday')

        # Process each game
        for _, game in schedule_df.iterrows():
            # Skip games that haven't been played
            if pd.isna(game['home_score']) or pd.isna(game['away_score']):
                continue

            home_team = game['home_team']
            away_team = game['away_team']
            home_score = game['home_score']
            away_score = game['away_score']

            # Get current ratings
            home_rating = elo_ratings[home_team]
            away_rating = elo_ratings[away_team]

            # Add home field advantage to home team's rating for calculation
            home_rating_adjusted = home_rating + self.home_advantage

            # Calculate expected scores
            home_expected = self._calculate_expected_score(home_rating_adjusted, away_rating)
            away_expected = 1 - home_expected

            # Determine actual result
            if home_score > away_score:
                home_actual = 1.0
                away_actual = 0.0
            elif away_score > home_score:
                home_actual = 0.0
                away_actual = 1.0
            else:
                home_actual = 0.5
                away_actual = 0.5

            # Update ratings (don't add home advantage to the update, only to calculation)
            elo_ratings[home_team] = self._update_elo(home_rating, home_expected, home_actual)
            elo_ratings[away_team] = self._update_elo(away_rating, away_expected, away_actual)

        self.elo_ratings = elo_ratings
        return elo_ratings

    def calculate_epa_stats(self, pbp_df: pd.DataFrame) -> Dict[str, Dict[str, float]]:
        """
        Calculate EPA statistics for all teams.

        Args:
            pbp_df: Play-by-play DataFrame with EPA data

        Returns:
            Dictionary mapping team to offensive/defensive EPA stats
        """
        if pbp_df is None or pbp_df.empty:
            return {}

        epa_stats = {}

        # Get all teams
        teams = set(pbp_df['posteam'].unique()) | set(pbp_df['defteam'].unique())
        teams.discard(None)

        for team in teams:
            # Offensive EPA: when team has possession
            offense_plays = pbp_df[pbp_df['posteam'] == team]

            # Defensive EPA: when team is on defense
            defense_plays = pbp_df[pbp_df['defteam'] == team]

            # Calculate EPA per play
            # Reason: EPA measures expected points added, positive is good for offense
            offensive_epa = offense_plays['epa'].mean() if 'epa' in offense_plays.columns and len(offense_plays) > 0 else 0.0
            defensive_epa = defense_plays['epa'].mean() if 'epa' in defense_plays.columns and len(defense_plays) > 0 else 0.0

            # For defense, negative EPA is good (opponent loses expected points)
            epa_stats[team] = {
                'offensive_epa': offensive_epa,
                'defensive_epa': -defensive_epa,  # Flip sign so positive is good
                'total_epa': offensive_epa - defensive_epa,
                'plays_offense': len(offense_plays),
                'plays_defense': len(defense_plays)
            }

        self.epa_stats = epa_stats
        return epa_stats

    def predict_winner_with_elo(self, home_team: str, away_team: str,
                               home_elo: float, away_elo: float,
                               home_stats: Dict = None, away_stats: Dict = None) -> Dict[str, Any]:
        """
        Predict winner using provided Elo ratings and EPA (temporal version).

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation
            home_elo: Home team Elo rating (temporal)
            away_elo: Away team Elo rating (temporal)
            home_stats: Home team stats (optional, for EPA)
            away_stats: Away team stats (optional, for EPA)

        Returns:
            Prediction with winner, confidence, and detailed stats
        """
        # Use provided Elo ratings (temporal)
        # For now, EPA is not used with temporal data (requires play-by-play)
        home_epa_total = 0.0
        away_epa_total = 0.0
        home_epa = {}
        away_epa = {}

        # Calculate Elo win probability
        home_elo_adjusted = home_elo + self.home_advantage
        elo_win_prob = self._calculate_expected_score(home_elo_adjusted, away_elo)

        # EPA-based prediction (currently 0 for temporal mode)
        epa_diff = home_epa_total - away_epa_total
        epa_win_prob = 1 / (1 + np.exp(-epa_diff * 2))

        # Combined win probability (Elo-only in temporal mode)
        elo_weight = 0.7
        epa_weight = 0.3
        combined_prob = (elo_weight * elo_win_prob) + (epa_weight * epa_win_prob)

        # Determine winner
        if combined_prob > 0.5:
            predicted_winner = home_team
            confidence = combined_prob * 100
        else:
            predicted_winner = away_team
            confidence = (1 - combined_prob) * 100

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'elo_rating': round(home_elo, 1),
                'elo_win_probability': round(elo_win_prob * 100, 1),
                'offensive_epa': 0.0,
                'defensive_epa': 0.0,
                'total_epa': 0.0
            },
            'away_team_stats': {
                'team': away_team,
                'elo_rating': round(away_elo, 1),
                'elo_win_probability': round((1 - elo_win_prob) * 100, 1),
                'offensive_epa': 0.0,
                'defensive_epa': 0.0,
                'total_epa': 0.0
            },
            'calculation_details': {
                'formula': 'Combined Win% = (Elo Win% × 0.7) + (EPA Win% × 0.3)',
                'home_calculation': f"Elo Rating: {home_elo:.1f} + Home Advantage: {self.home_advantage:.1f} = {home_elo_adjusted:.1f}\n"
                                  f"Elo Win Probability: {elo_win_prob * 100:.1f}%\n"
                                  f"EPA: Not available for temporal predictions\n"
                                  f"Combined (Elo-only): {combined_prob:.3f}",
                'away_calculation': f"Elo Rating: {away_elo:.1f}\n"
                                  f"Elo Win Probability: {(1 - elo_win_prob) * 100:.1f}%\n"
                                  f"EPA: Not available for temporal predictions\n"
                                  f"Combined (Elo-only): {1 - combined_prob:.3f}",
                'final_comparison': f"{predicted_winner} wins with {confidence:.1f}% confidence",
                'elo_component': f"Elo contributes 70% of prediction (K-factor: {self.k_factor})",
                'epa_component': "EPA not available for historical/temporal predictions",
                'home_field_advantage': f"+{self.home_advantage:.1f} Elo points for home team"
            },
            'analysis_name': 'Comparative Analysis (Elo + EPA)'
        }

    def predict_winner(self, home_team: str, away_team: str) -> Dict[str, Any]:
        """
        Predict winner using Elo and EPA.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation

        Returns:
            Prediction with winner, confidence, and detailed stats
        """
        # Get Elo ratings
        home_elo = self.elo_ratings.get(home_team, self.initial_rating)
        away_elo = self.elo_ratings.get(away_team, self.initial_rating)

        # Calculate Elo win probability
        home_elo_adjusted = home_elo + self.home_advantage
        elo_win_prob = self._calculate_expected_score(home_elo_adjusted, away_elo)

        # Get EPA stats
        home_epa = self.epa_stats.get(home_team, {})
        away_epa = self.epa_stats.get(away_team, {})

        # Calculate EPA-based prediction
        home_epa_total = home_epa.get('total_epa', 0.0)
        away_epa_total = away_epa.get('total_epa', 0.0)

        # Combine Elo and EPA for final prediction
        # Reason: Weight Elo more heavily as it directly accounts for wins/losses
        elo_weight = 0.7
        epa_weight = 0.3

        # Normalize EPA difference to probability scale
        epa_diff = home_epa_total - away_epa_total
        # Convert EPA diff to probability (sigmoid-like function)
        epa_win_prob = 1 / (1 + np.exp(-epa_diff * 2))  # Scale factor of 2 for sensitivity

        # Combined win probability
        combined_prob = (elo_weight * elo_win_prob) + (epa_weight * epa_win_prob)

        # Determine winner
        if combined_prob > 0.5:
            predicted_winner = home_team
            confidence = combined_prob * 100
        else:
            predicted_winner = away_team
            confidence = (1 - combined_prob) * 100

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'elo_rating': round(home_elo, 1),
                'elo_win_probability': round(elo_win_prob * 100, 1),
                'offensive_epa': round(home_epa.get('offensive_epa', 0.0), 3),
                'defensive_epa': round(home_epa.get('defensive_epa', 0.0), 3),
                'total_epa': round(home_epa_total, 3)
            },
            'away_team_stats': {
                'team': away_team,
                'elo_rating': round(away_elo, 1),
                'elo_win_probability': round((1 - elo_win_prob) * 100, 1),
                'offensive_epa': round(away_epa.get('offensive_epa', 0.0), 3),
                'defensive_epa': round(away_epa.get('defensive_epa', 0.0), 3),
                'total_epa': round(away_epa_total, 3)
            },
            'calculation_details': {
                'formula': 'Combined Win% = (Elo Win% × 0.7) + (EPA Win% × 0.3)',
                'home_calculation': f"Elo Rating: {home_elo:.1f} + Home Advantage: {self.home_advantage:.1f} = {home_elo_adjusted:.1f}\n"
                                  f"Elo Win Probability: {elo_win_prob * 100:.1f}%\n"
                                  f"EPA (Off: {home_epa.get('offensive_epa', 0.0):.3f}, Def: {home_epa.get('defensive_epa', 0.0):.3f})\n"
                                  f"Total EPA: {home_epa_total:.3f}\n"
                                  f"EPA Win Probability: {epa_win_prob * 100:.1f}%\n"
                                  f"Combined: ({elo_win_prob:.3f} × 0.7) + ({epa_win_prob:.3f} × 0.3) = {combined_prob:.3f}",
                'away_calculation': f"Elo Rating: {away_elo:.1f}\n"
                                  f"Elo Win Probability: {(1 - elo_win_prob) * 100:.1f}%\n"
                                  f"EPA (Off: {away_epa.get('offensive_epa', 0.0):.3f}, Def: {away_epa.get('defensive_epa', 0.0):.3f})\n"
                                  f"Total EPA: {away_epa_total:.3f}\n"
                                  f"EPA Win Probability: {(1 - epa_win_prob) * 100:.1f}%\n"
                                  f"Combined: ({1 - elo_win_prob:.3f} × 0.7) + ({1 - epa_win_prob:.3f} × 0.3) = {1 - combined_prob:.3f}",
                'final_comparison': f"{predicted_winner} wins with {confidence:.1f}% confidence",
                'elo_component': f"Elo contributes 70% of prediction (K-factor: {self.k_factor})",
                'epa_component': f"EPA contributes 30% of prediction (Expected Points Added per play)",
                'home_field_advantage': f"+{self.home_advantage:.1f} Elo points for home team"
            },
            'analysis_name': 'Comparative Analysis (Elo + EPA)'
        }

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Comparative Analysis (Elo + EPA)"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return "Predicts winner using Elo ratings (strength of schedule) and EPA (expected points added)"
