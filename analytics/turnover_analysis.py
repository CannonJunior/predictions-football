"""
Analytics #6: Turnover Margin Analysis
Turnovers are one of the strongest predictors of wins.
Analyzes turnover differential (turnovers forced - turnovers committed).
"""

from typing import Dict, Any


class TurnoverAnalysis:
    """Turnover margin-based predictions."""

    def __init__(self):
        """Initialize turnover analyzer."""
        # Research shows each turnover is worth approximately 4 points
        self.points_per_turnover = 4.0

    def predict_winner(self, home_team: str, away_team: str,
                      home_to_stats: Dict, away_to_stats: Dict,
                      home_overall: Dict, away_overall: Dict) -> Dict[str, Any]:
        """
        Predict winner based on turnover margin.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation
            home_to_stats: Home team turnover stats
            away_to_stats: Away team turnover stats
            home_overall: Home team overall stats
            away_overall: Away team overall stats

        Returns:
            Prediction with winner, confidence, and details
        """
        # Get turnover margins per game
        home_to_margin = home_to_stats['turnover_margin_per_game']
        away_to_margin = away_to_stats['turnover_margin_per_game']

        # Convert to expected point differential
        home_to_points = home_to_margin * self.points_per_turnover
        away_to_points = away_to_margin * self.points_per_turnover

        # Combine with overall point differential for context
        home_total_diff = home_overall['point_differential'] + home_to_points
        away_total_diff = away_overall['point_differential'] + away_to_points

        # Add home field advantage (3 points)
        home_advantage = 3.0
        home_total_diff += home_advantage

        # Determine winner
        if home_total_diff > away_total_diff:
            predicted_winner = home_team
            diff = home_total_diff - away_total_diff
        else:
            predicted_winner = away_team
            diff = away_total_diff - home_total_diff

        # Calculate confidence
        # Base 50% + differential impact
        confidence = 50 + (diff / 28 * 45)  # 28-point swing = 95% confidence
        confidence = min(95, max(51, confidence))

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'turnover_margin': home_to_stats['turnover_margin'],
                'turnover_margin_per_game': round(home_to_margin, 2),
                'turnovers_forced': home_to_stats['turnovers_forced'],
                'turnovers_committed': home_to_stats['turnovers_committed'],
                'expected_to_points': round(home_to_points, 1),
                'point_differential': round(home_overall['point_differential'], 1),
                'adjusted_differential': round(home_total_diff, 1),
                'games': home_to_stats['games']
            },
            'away_team_stats': {
                'team': away_team,
                'turnover_margin': away_to_stats['turnover_margin'],
                'turnover_margin_per_game': round(away_to_margin, 2),
                'turnovers_forced': away_to_stats['turnovers_forced'],
                'turnovers_committed': away_to_stats['turnovers_committed'],
                'expected_to_points': round(away_to_points, 1),
                'point_differential': round(away_overall['point_differential'], 1),
                'adjusted_differential': round(away_total_diff, 1),
                'games': away_to_stats['games']
            },
            'calculation_details': {
                'formula': 'Expected Points = Turnover Margin/Game * 4 points/turnover',
                'turnover_value': f'{self.points_per_turnover} points per turnover (research-based)',
                'home_calculation': f'TO Margin: {home_to_margin:.2f}/game * {self.points_per_turnover} = {home_to_points:.1f} pts',
                'away_calculation': f'TO Margin: {away_to_margin:.2f}/game * {self.points_per_turnover} = {away_to_points:.1f} pts',
                'home_total': f'Point Diff: {home_overall["point_differential"]:.1f} + TO Impact: {home_to_points:.1f} + Home: {home_advantage} = {home_total_diff:.1f}',
                'away_total': f'Point Diff: {away_overall["point_differential"]:.1f} + TO Impact: {away_to_points:.1f} = {away_total_diff:.1f}',
                'differential': f'{diff:.1f} points advantage',
                'key_insight': self._generate_insight(home_to_stats, away_to_stats)
            },
            'analysis_name': 'Turnover Margin Analysis'
        }

    def _generate_insight(self, home_to: Dict, away_to: Dict) -> str:
        """Generate key insight about turnover impact."""
        home_margin = home_to['turnover_margin']
        away_margin = away_to['turnover_margin']

        if home_margin > 5 and away_margin < -5:
            return "Major turnover advantage for home team"
        elif away_margin > 5 and home_margin < -5:
            return "Major turnover advantage for away team"
        elif abs(home_margin - away_margin) < 3:
            return "Turnover battle is close"
        elif home_margin > away_margin:
            return "Home team takes better care of the ball"
        else:
            return "Away team takes better care of the ball"

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Turnover Margin Analysis"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return "Predicts winner based on turnover differential (forced vs committed)"
