"""
Football Predictions Server - Version 3.0
With temporal data management and 6 analytics engines
"""

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from backend.config_loader import ConfigLoader
from backend.espn_data import ESPNDataFetcher
from backend.temporal_data import TemporalDataManager
from analytics.simple_analysis import SimpleGreedyAnalysis
from analytics.comparative_analysis import ComparativeAnalysis
from analytics.line_quality_analysis import LineQualityAnalysis
from analytics.pythagorean_analysis import PythagoreanAnalysis
from analytics.momentum_analysis import MomentumAnalysis
from analytics.turnover_analysis import TurnoverAnalysis
import logging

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

# Initialize analytics
ANALYTICS = {
    'simple_greedy': {
        'analyzer': SimpleGreedyAnalysis(),
        'name': 'Simple Greedy Analysis',
        'description': 'Win %, point differential, yardage',
        'enabled_by_default': True
    },
    'comparative': {
        'analyzer': ComparativeAnalysis(
            k_factor=config.get("analytics.comparative_analysis.elo.k_factor", 20),
            initial_rating=config.get("analytics.comparative_analysis.elo.initial_rating", 1500),
            home_advantage=config.get("analytics.comparative_analysis.elo.home_advantage", 65)
        ),
        'name': 'Comparative (Elo+EPA)',
        'description': 'Strength-of-schedule adjusted with EPA',
        'enabled_by_default': True
    },
    'line_quality': {
        'analyzer': LineQualityAnalysis(),
        'name': 'Line Quality Analysis',
        'description': 'O-line vs D-line matchups',
        'enabled_by_default': False
    },
    'pythagorean': {
        'analyzer': PythagoreanAnalysis(),
        'name': 'Pythagorean Expectation',
        'description': 'Points scored vs allowed formula',
        'enabled_by_default': True
    },
    'momentum': {
        'analyzer': MomentumAnalysis(),
        'name': 'Momentum Analysis',
        'description': 'Recent form (last 3 games)',
        'enabled_by_default': True
    },
    'turnover': {
        'analyzer': TurnoverAnalysis(),
        'name': 'Turnover Margin',
        'description': 'Turnovers forced vs committed',
        'enabled_by_default': True
    }
}


@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


@app.route('/api/nfl/weeks')
def get_available_weeks():
    """Get list of available weeks."""
    # Get season from query parameter or use config default
    season = request.args.get('season', type=int)
    if not season:
        season = config.get("nfl_data.current_season", 2025)

    current_week = espn_data.get_current_week(season)

    return jsonify({
        'success': True,
        'season': season,
        'current_week': current_week,
        'available_weeks': list(range(1, 19))
    })


@app.route('/api/nfl/analytics/list')
def get_analytics_list():
    """Get list of all available analytics."""
    analytics_list = []
    for key, info in ANALYTICS.items():
        analytics_list.append({
            'id': key,
            'name': info['name'],
            'description': info['description'],
            'enabled_by_default': info['enabled_by_default']
        })

    return jsonify({
        'success': True,
        'analytics': analytics_list
    })


@app.route('/api/nfl/matchups')
def get_nfl_matchups():
    """Get NFL matchups with predictions using temporal data."""
    try:
        # Get season from query parameter or use config default
        season = request.args.get('season', type=int)
        if not season:
            season = config.get("nfl_data.current_season", 2025)

        week = request.args.get('week', type=int)
        selected_analytics = request.args.get('analytics', '').split(',') if request.args.get('analytics') else None

        # Default to enabled analytics if none specified
        if not selected_analytics or selected_analytics == ['']:
            selected_analytics = [k for k, v in ANALYTICS.items() if v['enabled_by_default']]

        if week is None:
            week = espn_data.get_current_week(season)

        logger.info(f"Fetching matchups for Season {season}, Week {week} with analytics: {selected_analytics}")

        # Fetch games from ESPN
        games = espn_data.get_week_schedule(season, week)

        if not games:
            return jsonify({
                'success': False,
                'error': f'No games found for week {week}'
            }), 404

        # Initialize temporal data manager
        temporal_mgr = TemporalDataManager(season)

        # Generate predictions for each matchup
        matchups = []
        for game in games:
            home_team = game['home_team']['abbreviation']
            away_team = game['away_team']['abbreviation']

            # Get temporal data (only before this game)
            home_stats = temporal_mgr.get_team_stats_before_week(home_team, week)
            away_stats = temporal_mgr.get_team_stats_before_week(away_team, week)
            home_form = temporal_mgr.get_recent_form(home_team, week)
            away_form = temporal_mgr.get_recent_form(away_team, week)
            home_to = temporal_mgr.get_turnover_stats_before_week(home_team, week)
            away_to = temporal_mgr.get_turnover_stats_before_week(away_team, week)
            elo_ratings = temporal_mgr.calculate_elo_at_week(week)

            # Generate predictions for selected analytics
            analytics_predictions = {}

            for analytic_key in selected_analytics:
                if analytic_key not in ANALYTICS:
                    continue

                analyzer = ANALYTICS[analytic_key]['analyzer']

                try:
                    if analytic_key == 'simple_greedy':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'comparative':
                        # Use temporal Elo
                        pred = analyzer.predict_winner_with_elo(
                            home_team, away_team,
                            elo_ratings.get(home_team, 1500),
                            elo_ratings.get(away_team, 1500),
                            home_stats, away_stats
                        )
                    elif analytic_key == 'line_quality':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'pythagorean':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'momentum':
                        pred = analyzer.predict_winner(home_team, away_team, home_form, away_form, home_stats, away_stats)
                    elif analytic_key == 'turnover':
                        pred = analyzer.predict_winner(home_team, away_team, home_to, away_to, home_stats, away_stats)
                    else:
                        continue

                    analytics_predictions[analytic_key] = pred
                except Exception as e:
                    logger.error(f"Error in {analytic_key} prediction: {e}")
                    continue

            # Calculate consensus if multiple analytics
            consensus = _calculate_consensus(list(analytics_predictions.values())) if len(analytics_predictions) > 1 else None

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
                'analytics': analytics_predictions,
                'consensus': consensus,
                'actual_winner': _get_actual_winner(game) if game['status'] == 'post' else None
            }

            matchups.append(matchup)

        return jsonify({
            'success': True,
            'season': season,
            'week': week,
            'matchups': matchups,
            'analytics_used': [ANALYTICS[k]['name'] for k in selected_analytics if k in ANALYTICS]
        })

    except Exception as e:
        logger.error(f"Error fetching matchups: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/nfl/analytics/performance')
def get_analytics_performance():
    """Get performance metrics using temporal data."""
    try:
        # Get season from query parameter or use config default
        season = request.args.get('season', type=int)
        if not season:
            season = config.get("nfl_data.current_season", 2025)

        selected_analytics = request.args.get('analytics', '').split(',') if request.args.get('analytics') else None

        if not selected_analytics or selected_analytics == ['']:
            selected_analytics = list(ANALYTICS.keys())

        # Initialize temporal manager
        temporal_mgr = TemporalDataManager(season)

        # Get all completed games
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

        # Evaluate each analytic with TEMPORAL data
        performance = {}
        for analytic_key in selected_analytics:
            if analytic_key not in ANALYTICS:
                continue

            performance[analytic_key] = {
                'correct': 0,
                'total': 0,
                'name': ANALYTICS[analytic_key]['name']
            }

        for game in all_games:
            week = game.get('week', 1)
            home_team = game['home_team']['abbreviation']
            away_team = game['away_team']['abbreviation']
            actual_winner = _get_actual_winner(game)

            if not actual_winner or actual_winner == 'TIE':
                continue

            # Get temporal data for THIS game
            home_stats = temporal_mgr.get_team_stats_before_week(home_team, week)
            away_stats = temporal_mgr.get_team_stats_before_week(away_team, week)
            home_form = temporal_mgr.get_recent_form(home_team, week)
            away_form = temporal_mgr.get_recent_form(away_team, week)
            home_to = temporal_mgr.get_turnover_stats_before_week(home_team, week)
            away_to = temporal_mgr.get_turnover_stats_before_week(away_team, week)
            elo_ratings = temporal_mgr.calculate_elo_at_week(week)

            # Test each analytic
            for analytic_key in selected_analytics:
                if analytic_key not in ANALYTICS:
                    continue

                analyzer = ANALYTICS[analytic_key]['analyzer']

                try:
                    if analytic_key == 'simple_greedy':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'comparative':
                        pred = analyzer.predict_winner_with_elo(
                            home_team, away_team,
                            elo_ratings.get(home_team, 1500),
                            elo_ratings.get(away_team, 1500),
                            home_stats, away_stats
                        )
                    elif analytic_key == 'line_quality':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'pythagorean':
                        pred = analyzer.predict_winner(home_team, away_team, home_stats, away_stats)
                    elif analytic_key == 'momentum':
                        pred = analyzer.predict_winner(home_team, away_team, home_form, away_form, home_stats, away_stats)
                    elif analytic_key == 'turnover':
                        pred = analyzer.predict_winner(home_team, away_team, home_to, away_to, home_stats, away_stats)
                    else:
                        continue

                    if pred['predicted_winner'] == actual_winner:
                        performance[analytic_key]['correct'] += 1
                    performance[analytic_key]['total'] += 1

                except Exception as e:
                    logger.error(f"Error evaluating {analytic_key} for week {week}: {e}")
                    continue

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
            'analytics_performance': results,
            'note': 'Using temporal data (point-in-time predictions)'
        })

    except Exception as e:
        logger.error(f"Error calculating performance: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/nfl/analytics/details/<analytic_key>')
def get_analytic_details(analytic_key):
    """Get detailed explanation of an analytic."""
    if analytic_key not in ANALYTICS:
        return jsonify({
            'success': False,
            'error': 'Analytic not found'
        }), 404

    # Detailed methodology for each analytic
    details = {
        'simple_greedy': {
            'name': 'Simple Greedy Analysis',
            'description': 'Fast predictions using basic counting statistics',
            'methodology': [
                '1. Calculate win percentage from games played',
                '2. Calculate point differential (points for - points against per game)',
                '3. Calculate yardage differential per game',
                '4. Weight: Win% (60%), Point Diff (30%), Yardage (10%)',
                '5. Add home field advantage (+3 points)'
            ],
            'formula': 'Score = (Win% × 60) + (Point Diff / 35 × 30) + (Yards / 400 × 10)',
            'strengths': ['Very fast', 'Easy to understand', 'Works early in season'],
            'weaknesses': ['Ignores opponent quality', 'No schedule adjustment']
        },
        'comparative': {
            'name': 'Comparative (Elo+EPA)',
            'description': 'Strength-of-schedule adjusted using Elo ratings',
            'methodology': [
                '1. Calculate Elo ratings through games before this week',
                '2. Elo adjusts for opponent strength automatically',
                '3. Add EPA (Expected Points Added) from play-by-play',
                '4. Combine: 70% Elo + 30% EPA',
                '5. Home advantage: +65 Elo points'
            ],
            'formula': 'Win Prob = 0.7 × (1/(1+10^((Opp_Elo-Team_Elo)/400))) + 0.3 × EPA_Prob',
            'strengths': ['Accounts for opponent quality', 'Self-correcting', 'Proven method'],
            'weaknesses': ['Needs several games to stabilize', 'Complex calculation']
        },
        'line_quality': {
            'name': 'Line Quality Analysis',
            'description': 'Focuses on offensive/defensive line matchups',
            'methodology': [
                '1. Calculate O-line score: sack rate, yards/rush, success rate',
                '2. Calculate D-line score: sacks, pressures, run defense',
                '3. Compare Home O-line vs Away D-line',
                '4. Compare Away O-line vs Home D-line',
                '5. Net advantage determines winner'
            ],
            'formula': 'Winner = Team with positive (O-line - Opp D-line) advantage',
            'strengths': ['Focuses on trenches', 'Matchup-specific', 'Advanced metrics'],
            'weaknesses': ['Requires play-by-play data', 'Less predictive alone']
        },
        'pythagorean': {
            'name': 'Pythagorean Expectation',
            'description': 'Uses points scored vs allowed formula',
            'methodology': [
                '1. Sum points scored (PF) and allowed (PA) before this game',
                '2. Apply Pythagorean formula with NFL exponent (2.37)',
                '3. Calculate expected win percentage',
                '4. Add home field advantage (+10% to home team)',
                '5. Compare percentages to determine winner'
            ],
            'formula': 'Win% = PF^2.37 / (PF^2.37 + PA^2.37)',
            'strengths': ['Proven predictor', 'Simple calculation', 'Accounts for scoring'],
            'weaknesses': ['Needs multiple games', 'Ignores recent trends']
        },
        'momentum': {
            'name': 'Momentum Analysis',
            'description': 'Recent form captures hot/cold streaks',
            'methodology': [
                '1. Examine last 3 games before this game',
                '2. Calculate recent win percentage',
                '3. Calculate average scoring margin',
                '4. Combine into momentum score (0-100)',
                '5. Add home advantage (+5 points)'
            ],
            'formula': 'Momentum = 50 + (Recent Win% - 0.5) × 50 + (Avg Margin / 35) × 25',
            'strengths': ['Captures streaks', 'Recent emphasis', 'Quick to respond'],
            'weaknesses': ['Small sample size', 'Overreacts to outliers']
        },
        'turnover': {
            'name': 'Turnover Margin',
            'description': 'Turnovers forced vs committed analysis',
            'methodology': [
                '1. Count turnovers forced (interceptions + fumbles recovered)',
                '2. Count turnovers committed (INTs thrown + fumbles lost)',
                '3. Calculate margin per game',
                '4. Convert to points (4 points per turnover)',
                '5. Add to point differential'
            ],
            'formula': 'Impact = Turnover Margin/Game × 4 points/turnover',
            'strengths': ['Strong predictor', 'Research-backed', 'Clear impact'],
            'weaknesses': ['Requires play-by-play', 'Volatility in turnovers']
        }
    }

    if analytic_key in details:
        return jsonify({
            'success': True,
            'details': details[analytic_key]
        })

    return jsonify({
        'success': False,
        'error': 'Details not available'
    }), 404


def _get_actual_winner(game):
    """Determine actual winner."""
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
    for pred in predictions:
        winner = pred['predicted_winner']
        confidence = pred['confidence']

        if winner not in votes:
            votes[winner] = {'count': 0, 'total_confidence': 0}

        votes[winner]['count'] += 1
        votes[winner]['total_confidence'] += confidence

    if not votes:
        return None

    consensus_winner = max(votes.keys(), key=lambda k: votes[k]['count'])
    avg_confidence = votes[consensus_winner]['total_confidence'] / votes[consensus_winner]['count']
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

    logger.info(f"Starting Football Predictions server v3.0 on {host}:{port}")
    logger.info(f"Available analytics: {len(ANALYTICS)}")
    app.run(host=host, port=port, debug=debug)
