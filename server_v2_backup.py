"""
Football Predictions Web Application Server - Enhanced Version
Supports week-by-week viewing, ESPN data, and analytics performance tracking.
"""

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from backend.config_loader import ConfigLoader
from backend.espn_data import ESPNDataFetcher
from backend.nfl_data import NFLDataFetcher
from analytics.simple_analysis import SimpleGreedyAnalysis
from analytics.comparative_analysis import ComparativeAnalysis
from analytics.line_quality_analysis import LineQualityAnalysis
import nfl_data_py as nfl
import logging
import pandas as pd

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
espn_data = ESPNDataFetcher(
    cache_dir=config.get("nfl_data.cache_dir", "./cache"),
    cache_hours=6
)

nfl_data = NFLDataFetcher(
    cache_dir=config.get("nfl_data.cache_dir", "./cache"),
    cache_hours=24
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


@app.route('/api/nfl/weeks')
def get_available_weeks():
    """Get list of available weeks."""
    season = config.get("nfl_data.current_season", 2024)
    current_week = espn_data.get_current_week(season)

    return jsonify({
        'success': True,
        'season': season,
        'current_week': current_week,
        'available_weeks': list(range(1, 19))  # Weeks 1-18
    })


@app.route('/api/nfl/matchups')
def get_nfl_matchups():
    """Get NFL matchups for a specific week with predictions."""
    try:
        season = config.get("nfl_data.current_season", 2024)
        week = request.args.get('week', type=int)

        # If no week specified, get current week
        if week is None:
            week = espn_data.get_current_week(season)

        logger.info(f"Fetching matchups for Season {season}, Week {week}")

        # Fetch games from ESPN
        games = espn_data.get_week_schedule(season, week)

        if not games:
            return jsonify({
                'success': False,
                'error': f'No games found for week {week}'
            }), 404

        # Load historical data for analytics
        try:
            schedule_df = nfl.import_schedules([season])
            team_stats = nfl_data.get_team_stats(season)
            team_records = nfl_data.get_team_records(season)

            # Load analytics data
            simple_analyzer.load_data(team_records, team_stats, schedule_df)
            comparative_analyzer.calculate_elo_ratings(schedule_df)

            try:
                pbp_df = nfl_data.get_play_by_play_data(season)
                comparative_analyzer.calculate_epa_stats(pbp_df)
                line_analyzer.calculate_line_stats(pbp_df)
            except Exception as e:
                logger.warning(f"Could not load play-by-play data: {e}")
                pbp_df = None

        except Exception as e:
            logger.error(f"Error loading analytics data: {e}")
            team_stats = {}
            team_records = {}

        # Generate predictions for each matchup
        matchups = []
        for game in games:
            home_team = game['home_team']['abbreviation']
            away_team = game['away_team']['abbreviation']

            # Get predictions
            simple_pred = simple_analyzer.predict_winner(home_team, away_team)
            comparative_pred = comparative_analyzer.predict_winner(home_team, away_team)
            line_pred = line_analyzer.predict_winner(home_team, away_team)

            matchup = {
                'game_id': game['game_id'],
                'week': week,
                'date': game['date'],
                'status': game['status'],
                'home_team': home_team,
                'away_team': away_team,
                'home_team_full': game['home_team']['display_name'],
                'away_team_full': game['away_team']['display_name'],
                'home_score': game['home_team']['score'],
                'away_score': game['away_team']['score'],
                'home_record': game['home_team']['record'],
                'away_record': game['away_team']['record'],
                'venue': game['venue']['name'],
                'betting': {
                    'spread': game['odds']['spread'],
                    'over_under': game['odds']['over_under'],
                    'details': game['odds']['details']
                },
                'analytics': {
                    'simple_greedy': simple_pred,
                    'comparative': comparative_pred,
                    'line_quality': line_pred
                },
                'consensus': _calculate_consensus([simple_pred, comparative_pred, line_pred]),
                # Actual result for completed games
                'actual_winner': _get_actual_winner(game) if game['status'] == 'post' else None
            }

            matchups.append(matchup)

        return jsonify({
            'success': True,
            'season': season,
            'week': week,
            'matchups': matchups,
            'analytics_info': _get_analytics_info()
        })

    except Exception as e:
        logger.error(f"Error fetching matchups: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/nfl/analytics/performance')
def get_analytics_performance():
    """Get performance metrics for all analytics across completed games."""
    try:
        season = config.get("nfl_data.current_season", 2024)

        # Get all completed games from all weeks
        all_games = []
        for week in range(1, 19):
            games = espn_data.get_week_schedule(season, week)
            completed_games = [g for g in games if g['status'] == 'post']
            all_games.extend(completed_games)

        if not all_games:
            return jsonify({
                'success': True,
                'total_games': 0,
                'analytics_performance': []
            })

        # Load analytics data
        schedule_df = nfl.import_schedules([season])
        team_stats = nfl_data.get_team_stats(season)
        team_records = nfl_data.get_team_records(season)
        simple_analyzer.load_data(team_records, team_stats, schedule_df)
        comparative_analyzer.calculate_elo_ratings(schedule_df)

        try:
            pbp_df = nfl_data.get_play_by_play_data(season)
            comparative_analyzer.calculate_epa_stats(pbp_df)
            line_analyzer.calculate_line_stats(pbp_df)
        except:
            pass

        # Evaluate each analytic
        performance = {
            'simple_greedy': {'correct': 0, 'total': 0, 'name': 'Simple Greedy Analysis'},
            'comparative': {'correct': 0, 'total': 0, 'name': 'Comparative Analysis (Elo + EPA)'},
            'line_quality': {'correct': 0, 'total': 0, 'name': 'Line Quality Analysis'}
        }

        for game in all_games:
            home_team = game['home_team']['abbreviation']
            away_team = game['away_team']['abbreviation']
            actual_winner = _get_actual_winner(game)

            if not actual_winner:
                continue

            # Get predictions
            simple_pred = simple_analyzer.predict_winner(home_team, away_team)
            comparative_pred = comparative_analyzer.predict_winner(home_team, away_team)
            line_pred = line_analyzer.predict_winner(home_team, away_team)

            # Check accuracy
            if simple_pred['predicted_winner'] == actual_winner:
                performance['simple_greedy']['correct'] += 1
            performance['simple_greedy']['total'] += 1

            if comparative_pred['predicted_winner'] == actual_winner:
                performance['comparative']['correct'] += 1
            performance['comparative']['total'] += 1

            if line_pred['predicted_winner'] == actual_winner:
                performance['line_quality']['correct'] += 1
            performance['line_quality']['total'] += 1

        # Calculate percentages
        results = []
        for key, data in performance.items():
            if data['total'] > 0:
                accuracy = (data['correct'] / data['total']) * 100
                results.append({
                    'analytic': data['name'],
                    'correct': data['correct'],
                    'total': data['total'],
                    'accuracy': round(accuracy, 1)
                })

        return jsonify({
            'success': True,
            'total_games': len(all_games),
            'analytics_performance': results
        })

    except Exception as e:
        logger.error(f"Error calculating performance: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/nfl/analytics/details/<analytic_name>')
def get_analytic_details(analytic_name):
    """Get detailed explanation of how an analytic works."""
    details = {
        'simple_greedy': {
            'name': 'Simple Greedy Analysis',
            'description': 'Fast predictions using basic counting statistics',
            'methodology': [
                '1. Win Percentage (60% weight): Team\'s win-loss record',
                '2. Point Differential (30% weight): Average scoring margin per game',
                '3. Yardage Differential (10% weight): Total yards gained vs allowed per game',
                '4. Composite Score: Weighted sum of all metrics',
                '5. Home Advantage: +3 points added to home team'
            ],
            'formula': 'Score = (Win% × 60) + (Point Diff / 35 × 30) + (Yards / 400 × 10) + Home Advantage',
            'strengths': ['Very fast computation', 'Easy to understand', 'Works early in season'],
            'weaknesses': ['Doesn\'t account for strength of schedule', 'Ignores opponent quality']
        },
        'comparative': {
            'name': 'Comparative Analysis (Elo + EPA)',
            'description': 'Strength-of-schedule adjusted predictions using Elo ratings and Expected Points Added',
            'methodology': [
                '1. Elo Ratings: Dynamic team strength that updates after each game',
                '2. Strength of Schedule: Automatically adjusts for opponent quality',
                '3. Expected Points Added (EPA): Measures offensive/defensive efficiency per play',
                '4. Combined Model: 70% Elo + 30% EPA weighted prediction',
                '5. Home Advantage: +65 Elo points for home team'
            ],
            'formula': 'Win Prob = 0.7 × Elo_Prob + 0.3 × EPA_Prob, where Elo_Prob = 1 / (1 + 10^((Opp_Elo - Team_Elo) / 400))',
            'strengths': ['Accounts for opponent quality', 'Self-adjusting ratings', 'Proven in sports analytics'],
            'weaknesses': ['Needs multiple games to stabilize', 'Requires historical data']
        },
        'line_quality': {
            'name': 'Line Quality Analysis',
            'description': 'Evaluates offensive and defensive line matchups using trenches statistics',
            'methodology': [
                '1. O-line Score: Sack rate (35%), yards/rush (25%), success rate (20%), EPA (20%)',
                '2. D-line Score: Sacks created (35%), run defense (25%), stop rate (20%), pressure EPA (20%)',
                '3. Matchup Analysis: Home O-line vs Away D-line, Away O-line vs Home D-line',
                '4. Net Advantage: Difference in matchup scores determines predicted winner',
                '5. Confidence: Based on magnitude of advantage'
            ],
            'formula': 'Winner = Team with positive (O-line Score - Opp D-line Score) net advantage',
            'strengths': ['Focuses on trenches (key to winning)', 'Matchup-specific', 'Uses advanced metrics'],
            'weaknesses': ['Requires play-by-play data', 'Complex calculation']
        }
    }

    analytic_key = analytic_name.lower().replace(' ', '_').replace('(', '').replace(')', '').replace('+', '')
    if 'comparative' in analytic_key or 'elo' in analytic_key:
        analytic_key = 'comparative'
    elif 'simple' in analytic_key or 'greedy' in analytic_key:
        analytic_key = 'simple_greedy'
    elif 'line' in analytic_key:
        analytic_key = 'line_quality'

    if analytic_key in details:
        return jsonify({
            'success': True,
            'details': details[analytic_key]
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Analytic not found'
        }), 404


def _get_actual_winner(game):
    """Determine actual winner from completed game."""
    home_score = game['home_team']['score']
    away_score = game['away_team']['score']

    if home_score is None or away_score is None:
        return None

    if home_score > away_score:
        return game['home_team']['abbreviation']
    elif away_score > home_score:
        return game['away_team']['abbreviation']
    else:
        return 'TIE'


def _calculate_consensus(predictions):
    """Calculate consensus prediction."""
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

    consensus_winner = max(votes.keys(), key=lambda k: votes[k]['count'])
    avg_confidence = votes[consensus_winner]['total_confidence'] / votes[consensus_winner]['count']
    agreement_factor = votes[consensus_winner]['count'] / len(predictions)
    adjusted_confidence = avg_confidence * (0.7 + 0.3 * agreement_factor)

    return {
        'predicted_winner': consensus_winner,
        'confidence': round(adjusted_confidence, 1),
        'agreement': f"{votes[consensus_winner]['count']}/{len(predictions)} analytics agree"
    }


def _get_analytics_info():
    """Get analytics metadata."""
    return {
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


if __name__ == '__main__':
    port = config.server_port
    host = config.server_host
    debug = config.get("server.debug", False)

    logger.info(f"Starting Football Predictions server on {host}:{port}")
    app.run(host=host, port=port, debug=debug)
