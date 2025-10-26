"""
Analytics #4: Pythagorean Expectation Analysis
Uses the Pythagorean formula to predict wins based on points scored/allowed.
Formula: Expected Win% = PF^2.37 / (PF^2.37 + PA^2.37)
"""

from typing import Dict, Any


class PythagoreanAnalysis:
    """Pythagorean expectation-based predictions."""

    def __init__(self):
        """Initialize Pythagorean analyzer."""
        self.exponent = 2.37  # NFL-optimized exponent

    def predict_winner(self, home_team: str, away_team: str,
                      home_stats: Dict, away_stats: Dict) -> Dict[str, Any]:
        """
        Predict winner using Pythagorean expectation.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation
            home_stats: Home team stats (before this game)
            away_stats: Away team stats (before this game)

        Returns:
            Prediction with winner, confidence, and details
        """
        # Calculate Pythagorean win percentages
        home_pyth = self._calculate_pythagorean_pct(
            home_stats['points_for'],
            home_stats['points_against']
        )

        away_pyth = self._calculate_pythagorean_pct(
            away_stats['points_for'],
            away_stats['points_against']
        )

        # Add home field advantage (roughly 3 points = ~10% win probability boost)
        home_pyth_adjusted = min(0.95, home_pyth + 0.10)

        # Determine winner
        if home_pyth_adjusted > away_pyth:
            predicted_winner = home_team
            confidence = home_pyth_adjusted * 100
        else:
            predicted_winner = away_team
            confidence = away_pyth * 100

        # Calculate expected scores based on averages
        home_expected_score = home_stats['points_per_game']
        away_expected_score = away_stats['points_per_game']

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'pythagorean_pct': round(home_pyth * 100, 1),
                'pythagorean_pct_adjusted': round(home_pyth_adjusted * 100, 1),
                'points_for': home_stats['points_for'],
                'points_against': home_stats['points_against'],
                'expected_score': round(home_expected_score, 1),
                'games_played': home_stats['games_played']
            },
            'away_team_stats': {
                'team': away_team,
                'pythagorean_pct': round(away_pyth * 100, 1),
                'points_for': away_stats['points_for'],
                'points_against': away_stats['points_against'],
                'expected_score': round(away_expected_score, 1),
                'games_played': away_stats['games_played']
            },
            'calculation_details': {
                'formula': f'Win% = PF^{self.exponent} / (PF^{self.exponent} + PA^{self.exponent})',
                'home_calculation': f'{home_stats["points_for"]}^{self.exponent} / ({home_stats["points_for"]}^{self.exponent} + {home_stats["points_against"]}^{self.exponent}) = {home_pyth:.3f}',
                'away_calculation': f'{away_stats["points_for"]}^{self.exponent} / ({away_stats["points_for"]}^{self.exponent} + {away_stats["points_against"]}^{self.exponent}) = {away_pyth:.3f}',
                'home_advantage_applied': '+10% to home team',
                'final_comparison': f'{home_team}: {home_pyth_adjusted:.1%} vs {away_team}: {away_pyth:.1%}'
            },
            'analysis_name': 'Pythagorean Expectation'
        }

    def _calculate_pythagorean_pct(self, points_for: float, points_against: float) -> float:
        """
        Calculate Pythagorean win percentage.

        Args:
            points_for: Total points scored
            points_against: Total points allowed

        Returns:
            Expected win percentage (0-1)
        """
        if points_for == 0 and points_against == 0:
            return 0.5

        pf_exp = points_for ** self.exponent
        pa_exp = points_against ** self.exponent

        return pf_exp / (pf_exp + pa_exp)

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Pythagorean Expectation"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return "Predicts winner using Pythagorean formula based on points scored and allowed"
