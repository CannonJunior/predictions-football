"""
Unit tests for Simple Greedy Analysis
"""

import pytest
import pandas as pd
from analytics.simple_analysis import SimpleGreedyAnalysis


class TestSimpleGreedyAnalysis:
    """Test suite for simple greedy analysis."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = SimpleGreedyAnalysis()

        # Create sample data
        self.team_records = {
            'KC': {'wins': 5, 'losses': 0, 'ties': 0, 'win_pct': 1.0},
            'BUF': {'wins': 3, 'losses': 2, 'ties': 0, 'win_pct': 0.6}
        }

        self.team_stats = {
            'KC': {'total_yards': 2000, 'games_played': 5},
            'BUF': {'total_yards': 1500, 'games_played': 5}
        }

        # Create sample schedule DataFrame
        self.schedule_df = pd.DataFrame([
            {'home_team': 'KC', 'away_team': 'BUF', 'home_score': 24, 'away_score': 20},
            {'home_team': 'BUF', 'away_team': 'KC', 'home_score': 17, 'away_score': 27}
        ])

        self.analyzer.load_data(self.team_records, self.team_stats, self.schedule_df)

    def test_predict_winner_better_record(self):
        """Test prediction when one team has clearly better record."""
        prediction = self.analyzer.predict_winner('KC', 'BUF')

        assert prediction['predicted_winner'] == 'KC'
        assert prediction['confidence'] > 50
        assert 'home_score' in prediction
        assert 'away_score' in prediction

    def test_predict_winner_returns_dict(self):
        """Test that prediction returns proper dictionary structure."""
        prediction = self.analyzer.predict_winner('KC', 'BUF')

        assert isinstance(prediction, dict)
        assert 'predicted_winner' in prediction
        assert 'confidence' in prediction
        assert 'analysis_name' in prediction

    def test_get_analytic_name(self):
        """Test that analytic name is returned correctly."""
        name = self.analyzer.get_analytic_name()
        assert isinstance(name, str)
        assert len(name) > 0

    def test_get_analytic_description(self):
        """Test that analytic description is returned correctly."""
        desc = self.analyzer.get_analytic_description()
        assert isinstance(desc, str)
        assert len(desc) > 0

    def test_confidence_within_bounds(self):
        """Test that confidence is between 0 and 100."""
        prediction = self.analyzer.predict_winner('KC', 'BUF')
        confidence = prediction['confidence']

        assert 0 <= confidence <= 100

    def test_empty_data_handling(self):
        """Test handling of empty/missing data."""
        analyzer = SimpleGreedyAnalysis()
        prediction = analyzer.predict_winner('TEAM1', 'TEAM2')

        # Should still return a prediction with defaults
        assert 'predicted_winner' in prediction
        assert 'confidence' in prediction
