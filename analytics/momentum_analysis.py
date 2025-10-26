"""
Analytics #5: Momentum Analysis
Focuses on recent performance (last 3 games) to capture team momentum.
Teams on hot streaks or cold streaks often continue their trend.
"""

from typing import Dict, Any


class MomentumAnalysis:
    """Momentum-based predictions using recent form."""

    def __init__(self, lookback_games: int = 3):
        """
        Initialize momentum analyzer.

        Args:
            lookback_games: Number of recent games to consider
        """
        self.lookback_games = lookback_games

    def predict_winner(self, home_team: str, away_team: str,
                      home_form: Dict, away_form: Dict,
                      home_stats: Dict, away_stats: Dict) -> Dict[str, Any]:
        """
        Predict winner based on recent momentum.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation
            home_form: Home team recent form
            away_form: Away team recent form
            home_stats: Home team overall stats
            away_stats: Away team overall stats

        Returns:
            Prediction with winner, confidence, and details
        """
        # Get momentum scores
        home_momentum = home_form['momentum_score']
        away_momentum = away_form['momentum_score']

        # Add home field advantage (approximately 5 points)
        home_momentum_adjusted = min(100, home_momentum + 5)

        # Determine winner
        if home_momentum_adjusted > away_momentum:
            predicted_winner = home_team
            momentum_diff = home_momentum_adjusted - away_momentum
        else:
            predicted_winner = away_team
            momentum_diff = away_momentum - home_momentum_adjusted

        # Calculate confidence (50% base + momentum difference)
        confidence = 50 + (momentum_diff / 2)
        confidence = min(95, max(51, confidence))

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'momentum_score': round(home_momentum, 1),
                'momentum_adjusted': round(home_momentum_adjusted, 1),
                'recent_record': f'{home_form["recent_wins"]}-{home_form["recent_games"] - home_form["recent_wins"]}',
                'recent_win_pct': round(home_form['recent_win_pct'] * 100, 1),
                'avg_recent_margin': round(home_form['avg_recent_margin'], 1),
                'recent_games_played': home_form['recent_games'],
                'season_win_pct': round(home_stats['win_pct'] * 100, 1)
            },
            'away_team_stats': {
                'team': away_team,
                'momentum_score': round(away_momentum, 1),
                'recent_record': f'{away_form["recent_wins"]}-{away_form["recent_games"] - away_form["recent_wins"]}',
                'recent_win_pct': round(away_form['recent_win_pct'] * 100, 1),
                'avg_recent_margin': round(away_form['avg_recent_margin'], 1),
                'recent_games_played': away_form['recent_games'],
                'season_win_pct': round(away_stats['win_pct'] * 100, 1)
            },
            'calculation_details': {
                'formula': 'Momentum = 50 + (Recent Win% - 0.5) * 50 + (Avg Margin / 35) * 25',
                'home_calculation': f'50 + ({home_form["recent_win_pct"]:.2f} - 0.5) * 50 + ({home_form["avg_recent_margin"]:.1f} / 35) * 25 = {home_momentum:.1f}',
                'away_calculation': f'50 + ({away_form["recent_win_pct"]:.2f} - 0.5) * 50 + ({away_form["avg_recent_margin"]:.1f} / 35) * 25 = {away_momentum:.1f}',
                'home_advantage_applied': '+5 points to home team momentum',
                'momentum_difference': f'{momentum_diff:.1f} points',
                'trend': self._describe_trend(home_form, away_form)
            },
            'analysis_name': 'Momentum Analysis'
        }

    def _describe_trend(self, home_form: Dict, away_form: Dict) -> str:
        """Describe the momentum trends."""
        home_hot = home_form['recent_win_pct'] >= 0.67
        away_hot = away_form['recent_win_pct'] >= 0.67
        home_cold = home_form['recent_win_pct'] <= 0.33
        away_cold = away_form['recent_win_pct'] <= 0.33

        if home_hot and not away_hot:
            return "Home team riding hot streak"
        elif away_hot and not home_hot:
            return "Away team riding hot streak"
        elif home_cold and not away_cold:
            return "Home team in slump"
        elif away_cold and not home_cold:
            return "Away team in slump"
        else:
            return "Both teams on similar recent trajectories"

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Momentum Analysis"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return f"Predicts winner based on recent form (last {self.lookback_games} games)"
