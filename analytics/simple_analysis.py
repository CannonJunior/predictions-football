"""
Analytics #1: Simple Greedy Analysis
Uses basic counting statistics: win percentage, point differential, yardage differential.
"""

from typing import Dict, Any, Optional
import pandas as pd


class SimpleGreedyAnalysis:
    """
    Simple greedy analysis using win %, point differential, yardage differential.
    """

    def __init__(self):
        """Initialize simple greedy analyzer."""
        self.team_records = {}
        self.team_stats = {}
        self.schedule_df = None

    def load_data(self, team_records: Dict[str, Dict], team_stats: Dict[str, Dict], schedule_df: pd.DataFrame) -> None:
        """
        Load team data for analysis.

        Args:
            team_records: Dictionary of team win-loss records
            team_stats: Dictionary of team statistics
            schedule_df: DataFrame with game schedule and scores
        """
        self.team_records = team_records
        self.team_stats = team_stats
        self.schedule_df = schedule_df

    def _calculate_point_differential(self, team: str) -> float:
        """
        Calculate point differential for a team from schedule data.

        Args:
            team: Team abbreviation

        Returns:
            Average point differential per game
        """
        if self.schedule_df is None or self.schedule_df.empty:
            return 0.0

        # Get all games for this team
        home_games = self.schedule_df[self.schedule_df['home_team'] == team]
        away_games = self.schedule_df[self.schedule_df['away_team'] == team]

        total_differential = 0
        games_played = 0

        # Home games
        for _, game in home_games.iterrows():
            if pd.notna(game['home_score']) and pd.notna(game['away_score']):
                total_differential += (game['home_score'] - game['away_score'])
                games_played += 1

        # Away games
        for _, game in away_games.iterrows():
            if pd.notna(game['home_score']) and pd.notna(game['away_score']):
                total_differential += (game['away_score'] - game['home_score'])
                games_played += 1

        return total_differential / games_played if games_played > 0 else 0.0

    def _calculate_yardage_differential(self, team: str) -> float:
        """
        Calculate yardage differential for a team.

        Args:
            team: Team abbreviation

        Returns:
            Total yardage differential (offensive - defensive yardage allowed)
        """
        if team not in self.team_stats:
            return 0.0

        # Reason: We only have offensive stats from weekly data
        # Defensive stats would require opponent analysis or defensive specific data
        # For now, use total offensive yardage as a proxy
        stats = self.team_stats[team]
        total_yards = stats.get('total_yards', 0)

        # Normalize by games played
        games = stats.get('games_played', 1)
        return total_yards / games if games > 0 else 0.0

    def _build_team_score_from_stats(self, team: str, stats: Dict) -> Dict[str, Any]:
        """
        Build team score from pre-calculated temporal stats.

        Args:
            team: Team abbreviation
            stats: Pre-calculated team stats

        Returns:
            Dictionary with component scores and overall score
        """
        win_pct = stats.get('win_pct', 0.0)
        point_diff = stats.get('point_differential', 0.0)
        yards_per_game = stats.get('yards_per_game', 0.0)

        # Calculate composite score
        composite_score = (
            win_pct * 60 +                    # Win% contributes 0-60 points
            (point_diff / 35) * 30 +          # Point diff normalized to 0-30 points range
            (yards_per_game / 400) * 10       # Yardage normalized to 0-10 points range
        )

        return {
            'team': team,
            'win_percentage': win_pct,
            'point_differential': round(point_diff, 2),
            'yards_per_game': round(yards_per_game, 2),
            'composite_score': round(composite_score, 2)
        }

    def _calculate_team_score(self, team: str) -> Dict[str, Any]:
        """
        Calculate overall strength score for a team using simple metrics.

        Args:
            team: Team abbreviation

        Returns:
            Dictionary with component scores and overall score
        """
        # Get win percentage
        win_pct = 0.0
        if team in self.team_records:
            win_pct = self.team_records[team].get('win_pct', 0.0)

        # Get point differential
        point_diff = self._calculate_point_differential(team)

        # Get yardage differential (per game)
        yardage_diff = self._calculate_yardage_differential(team)

        # Calculate composite score
        # Reason: Weight win% highest, then point differential, then yardage
        # Win% is most predictive, followed by scoring margin
        composite_score = (
            win_pct * 60 +                    # Win% contributes 0-60 points
            (point_diff / 35) * 30 +          # Point diff normalized to 0-30 points range
            (yardage_diff / 400) * 10         # Yardage normalized to 0-10 points range
        )

        return {
            'team': team,
            'win_percentage': win_pct,
            'point_differential': round(point_diff, 2),
            'yards_per_game': round(yardage_diff, 2),
            'composite_score': round(composite_score, 2)
        }

    def predict_winner(self, home_team: str, away_team: str,
                      home_stats: Dict = None, away_stats: Dict = None,
                      home_advantage: float = 3.0) -> Dict[str, Any]:
        """
        Predict winner using simple greedy analysis.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation
            home_stats: Pre-calculated home team stats (temporal)
            away_stats: Pre-calculated away team stats (temporal)
            home_advantage: Points to add for home field advantage

        Returns:
            Prediction with winner, confidence, and reasoning
        """
        # Use provided stats or calculate from loaded data
        if home_stats:
            home_score = self._build_team_score_from_stats(home_team, home_stats)
        else:
            home_score = self._calculate_team_score(home_team)

        if away_stats:
            away_score = self._build_team_score_from_stats(away_team, away_stats)
        else:
            away_score = self._calculate_team_score(away_team)

        # Add home field advantage to home team composite score
        home_score['composite_score'] += home_advantage

        # Determine winner
        if home_score['composite_score'] > away_score['composite_score']:
            predicted_winner = home_team
            score_diff = home_score['composite_score'] - away_score['composite_score']
        else:
            predicted_winner = away_team
            score_diff = away_score['composite_score'] - home_score['composite_score']

        # Calculate confidence (0-100%)
        # Reason: Larger score difference = higher confidence, but cap at 95%
        confidence = min(95, 50 + (score_diff / 100 * 45))

        # Identify the best metric for this prediction
        best_metric = self._identify_best_metric(home_score, away_score)

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': home_score,
            'away_team_stats': away_score,
            'score_difference': round(score_diff, 2),
            'primary_factor': best_metric,
            'calculation_details': {
                'formula': 'Score = Win% × 60 + (Point Diff / 35) × 30 + (Yards/Game / 400) × 10',
                'home_calculation': f"Win%: {home_score['win_percentage']:.1%} × 60 = {home_score['win_percentage'] * 60:.1f}\n"
                                  f"Point Diff: {home_score['point_differential']:.1f} / 35 × 30 = {(home_score['point_differential'] / 35) * 30:.1f}\n"
                                  f"Yards: {home_score['yards_per_game']:.1f} / 400 × 10 = {(home_score['yards_per_game'] / 400) * 10:.1f}\n"
                                  f"Home Advantage: +{home_advantage:.1f}\n"
                                  f"Total: {home_score['composite_score']:.1f}",
                'away_calculation': f"Win%: {away_score['win_percentage']:.1%} × 60 = {away_score['win_percentage'] * 60:.1f}\n"
                                  f"Point Diff: {away_score['point_differential']:.1f} / 35 × 30 = {(away_score['point_differential'] / 35) * 30:.1f}\n"
                                  f"Yards: {away_score['yards_per_game']:.1f} / 400 × 10 = {(away_score['yards_per_game'] / 400) * 10:.1f}\n"
                                  f"Total: {away_score['composite_score']:.1f}",
                'final_comparison': f"{predicted_winner} wins with {score_diff:.1f} point advantage",
                'primary_factor': f"Most influential metric: {best_metric.replace('_', ' ').title()}",
                'weighting': 'Win% (60%), Point Differential (30%), Yardage (10%)',
                'home_field_advantage': f'+{home_advantage:.1f} points added to home team'
            },
            'analysis_name': 'Simple Greedy Analysis'
        }

    def _identify_best_metric(self, home_score: Dict, away_score: Dict) -> str:
        """
        Identify which metric most strongly favors the predicted winner.

        Args:
            home_score: Home team scores
            away_score: Away team scores

        Returns:
            Name of the most influential metric
        """
        metrics = {
            'win_percentage': abs(home_score['win_percentage'] - away_score['win_percentage']),
            'point_differential': abs(home_score['point_differential'] - away_score['point_differential']),
            'yards_per_game': abs(home_score['yards_per_game'] - away_score['yards_per_game'])
        }

        # Return metric with largest difference
        return max(metrics, key=metrics.get)

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Simple Greedy Analysis"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return "Predicts winner based on win percentage, point differential, and yardage differential"
