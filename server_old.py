"""
Football Predictions Web Application Server
Flask backend serving NFL and NCAAF predictions with multiple analytics.
"""

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from backend.config_loader import ConfigLoader
from backend.nfl_data import NFLDataFetcher
from backend.odds_data import OddsDataFetcher
from analytics.simple_analysis import SimpleGreedyAnalysis
from analytics.comparative_analysis import ComparativeAnalysis
from analytics.line_quality_analysis import LineQualityAnalysis
import nfl_data_py as nfl
import logging
from pathlib import Path

# Initialize Flask app
app = Flask(__name__,
            template_folder='frontend/templates',
            static_folder='frontend/static')
CORS(app)

# Load configuration
config = ConfigLoader()

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.get("logging.level", "INFO")),
    format=config.get("logging.format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
)
logger = logging.getLogger(__name__)

# Initialize data fetchers
nfl_data = NFLDataFetcher(
    cache_dir=config.get("nfl_data.cache_dir", "./cache"),
    cache_hours=config.get("nfl_data.cache_expiration_hours", 24)
)

odds_data = OddsDataFetcher(
    api_key=config.odds_api_key,
    cache_dir=config.get("nfl_data.cache_dir", "./cache"),
    cache_hours=1  # Odds change frequently
)

# Initialize analytics
simple_analyzer = SimpleGreedyAnalysis()
comparative_analyzer = ComparativeAnalysis(
    k_factor=config.get("analytics.comparative_analysis.elo.k_factor", 20),
    initial_rating=config.get("analytics.comparative_analysis.elo.initial_rating", 1500),
    home_advantage=config.get("analytics.comparative_analysis.elo.home_advantage", 65)
)
line_analyzer = LineQualityAnalysis()


@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


@app.route('/api/nfl/matchups')
def get_nfl_matchups():
    """Get current week's NFL matchups with predictions and betting lines."""
    try:
        season = config.get("nfl_data.current_season", 2025)

        # Fetch schedule, team stats, and records
        logger.info("Fetching NFL data...")
        schedule = nfl_data.get_current_week_schedule(season)
        team_stats = nfl_data.get_team_stats(season)
        team_records = nfl_data.get_team_records(season)

        # Fetch betting odds
        logger.info("Fetching betting odds...")
        odds_summary = odds_data.get_game_odds_summary()

        # Load data into simple analyzer
        schedule_df = nfl.import_schedules([season])
        simple_analyzer.load_data(team_records, team_stats, schedule_df)

        # Calculate Elo ratings and EPA stats for comparative analysis
        logger.info("Calculating Elo ratings and EPA stats...")
        comparative_analyzer.calculate_elo_ratings(schedule_df)

        try:
            pbp_df = nfl_data.get_play_by_play_data(season)
            comparative_analyzer.calculate_epa_stats(pbp_df)
            line_analyzer.calculate_line_stats(pbp_df)
        except Exception as e:
            logger.warning(f"Could not load play-by-play data: {e}")
            pbp_df = None

        # Generate predictions for each matchup
        matchups = []
        for game in schedule:
            home_team = game['home_team']
            away_team = game['away_team']

            # Get predictions from each analytic
            simple_pred = simple_analyzer.predict_winner(home_team, away_team)
            comparative_pred = comparative_analyzer.predict_winner(home_team, away_team)
            line_pred = line_analyzer.predict_winner(home_team, away_team)

            # Get betting odds for this game
            game_key = f"{away_team}_at_{home_team}"
            game_odds = odds_summary.get(game_key, {})

            matchup = {
                'game_id': game['game_id'],
                'week': game['week'],
                'gameday': game['gameday'],
                'gametime': game['gametime'],
                'home_team': home_team,
                'away_team': away_team,
                'location': game['location'],
                'betting': {
                    'favorite': game_odds.get('favorite'),
                    'spread': game_odds.get('spread'),
                    'over_under': game_odds.get('total'),
                    'moneyline_home': game_odds.get('moneyline_home'),
                    'moneyline_away': game_odds.get('moneyline_away')
                },
                'analytics': {
                    'simple_greedy': simple_pred,
                    'comparative': comparative_pred,
                    'line_quality': line_pred
                },
                'consensus': _calculate_consensus([simple_pred, comparative_pred, line_pred])
            }

            matchups.append(matchup)

        return jsonify({
            'success': True,
            'season': season,
            'week': schedule[0]['week'] if schedule else 0,
            'matchups': matchups,
            'analytics_info': {
                'analytics_1': {
                    'name': simple_analyzer.get_analytic_name(),
                    'description': simple_analyzer.get_analytic_description()
                },
                'analytics_2': {
                    'name': comparative_analyzer.get_analytic_name(),
                    'description': comparative_analyzer.get_analytic_description()
                },
                'analytics_3': {
                    'name': line_analyzer.get_analytic_name(),
                    'description': line_analyzer.get_analytic_description()
                }
            }
        })

    except Exception as e:
        logger.error(f"Error fetching matchups: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/nfl/team/<team_abbr>')
def get_team_details(team_abbr):
    """Get detailed statistics for a specific team."""
    try:
        season = config.get("nfl_data.current_season", 2025)

        team_stats = nfl_data.get_team_stats(season)
        team_records = nfl_data.get_team_records(season)

        if team_abbr not in team_stats:
            return jsonify({
                'success': False,
                'error': f'Team {team_abbr} not found'
            }), 404

        return jsonify({
            'success': True,
            'team': team_abbr,
            'stats': team_stats[team_abbr],
            'record': team_records.get(team_abbr, {}),
            'elo_rating': comparative_analyzer.elo_ratings.get(team_abbr),
            'epa_stats': comparative_analyzer.epa_stats.get(team_abbr, {}),
            'oline_stats': line_analyzer.oline_stats.get(team_abbr, {}),
            'dline_stats': line_analyzer.dline_stats.get(team_abbr, {})
        })

    except Exception as e:
        logger.error(f"Error fetching team details: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def _calculate_consensus(predictions):
    """
    Calculate consensus prediction from multiple analytics.

    Args:
        predictions: List of prediction dictionaries

    Returns:
        Consensus prediction with averaged confidence
    """
    # Count votes for each team
    votes = {}
    total_confidence = 0

    for pred in predictions:
        winner = pred['predicted_winner']
        confidence = pred['confidence']

        if winner not in votes:
            votes[winner] = {'count': 0, 'total_confidence': 0}

        votes[winner]['count'] += 1
        votes[winner]['total_confidence'] += confidence
        total_confidence += confidence

    # Find team with most votes
    consensus_winner = max(votes.keys(), key=lambda k: votes[k]['count'])

    # Calculate average confidence
    avg_confidence = votes[consensus_winner]['total_confidence'] / votes[consensus_winner]['count']

    # Adjust confidence based on agreement level
    agreement_factor = votes[consensus_winner]['count'] / len(predictions)
    adjusted_confidence = avg_confidence * (0.7 + 0.3 * agreement_factor)

    return {
        'predicted_winner': consensus_winner,
        'confidence': round(adjusted_confidence, 1),
        'agreement': f"{votes[consensus_winner]['count']}/{len(predictions)} analytics agree"
    }


if __name__ == '__main__':
    port = config.server_port
    host = config.server_host
    debug = config.get("server.debug", False)

    logger.info(f"Starting Football Predictions server on {host}:{port}")
    app.run(host=host, port=port, debug=debug)
