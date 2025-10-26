"""
Analytics #3: Offensive/Defensive Line Quality Analysis
Assesses O-line and D-line quality using sacks, pressures, and blocking efficiency.
"""

from typing import Dict, Any, Optional
import pandas as pd
import numpy as np


class LineQualityAnalysis:
    """
    Analyzes offensive and defensive line quality.
    Uses play-by-play data to calculate sacks, pressures, and run blocking metrics.
    """

    def __init__(self):
        """Initialize line quality analyzer."""
        self.oline_stats = {}
        self.dline_stats = {}

    def calculate_line_stats(self, pbp_df: pd.DataFrame) -> tuple[Dict, Dict]:
        """
        Calculate offensive and defensive line statistics.

        Args:
            pbp_df: Play-by-play DataFrame

        Returns:
            Tuple of (offensive line stats, defensive line stats)
        """
        if pbp_df is None or pbp_df.empty:
            return {}, {}

        oline_stats = {}
        dline_stats = {}

        # Get all teams
        teams = set(pbp_df['posteam'].unique()) | set(pbp_df['defteam'].unique())
        teams.discard(None)

        for team in teams:
            # === OFFENSIVE LINE STATS ===
            # When team has possession
            offense_plays = pbp_df[pbp_df['posteam'] == team]

            # Pass plays only
            pass_plays = offense_plays[offense_plays['pass'] == 1]

            # Sacks allowed
            sacks_allowed = pass_plays['sack'].sum() if 'sack' in pass_plays.columns else 0

            # QB hits (if available)
            qb_hits = pass_plays['qb_hit'].sum() if 'qb_hit' in pass_plays.columns else 0

            # Pass attempts
            pass_attempts = len(pass_plays)

            # Sack rate
            sack_rate = (sacks_allowed / pass_attempts * 100) if pass_attempts > 0 else 0

            # Run blocking efficiency
            run_plays = offense_plays[offense_plays['rush'] == 1]
            yards_per_rush = run_plays['yards_gained'].mean() if 'yards_gained' in run_plays.columns and len(run_plays) > 0 else 0

            # Success rate on runs (gain 40% of yards on 1st down, 60% on 2nd, 100% on 3rd/4th)
            # Reason: Success rate is a better measure than raw yards
            run_success = 0
            for _, play in run_plays.iterrows():
                down = play.get('down', 1)
                yards_gained = play.get('yards_gained', 0)
                ydstogo = play.get('ydstogo', 10)

                if down == 1 and yards_gained >= ydstogo * 0.4:
                    run_success += 1
                elif down == 2 and yards_gained >= ydstogo * 0.6:
                    run_success += 1
                elif down >= 3 and yards_gained >= ydstogo:
                    run_success += 1

            run_success_rate = (run_success / len(run_plays) * 100) if len(run_plays) > 0 else 0

            # EPA on pass plays (reflects pass protection quality)
            pass_epa = pass_plays['epa'].mean() if 'epa' in pass_plays.columns and len(pass_plays) > 0 else 0

            oline_stats[team] = {
                'team': team,
                'sacks_allowed': int(sacks_allowed),
                'qb_hits_allowed': int(qb_hits),
                'pass_attempts': int(pass_attempts),
                'sack_rate': round(sack_rate, 2),
                'yards_per_rush': round(yards_per_rush, 2),
                'run_success_rate': round(run_success_rate, 1),
                'pass_block_epa': round(pass_epa, 3),
                'run_plays': len(run_plays)
            }

            # === DEFENSIVE LINE STATS ===
            # When team is on defense
            defense_plays = pbp_df[pbp_df['defteam'] == team]

            # Pass plays against
            pass_plays_def = defense_plays[defense_plays['pass'] == 1]

            # Sacks created
            sacks_created = pass_plays_def['sack'].sum() if 'sack' in pass_plays_def.columns else 0

            # QB hits created
            qb_hits_def = pass_plays_def['qb_hit'].sum() if 'qb_hit' in pass_plays_def.columns else 0

            # Pass attempts against
            pass_attempts_def = len(pass_plays_def)

            # Sack rate (defense)
            sack_rate_def = (sacks_created / pass_attempts_def * 100) if pass_attempts_def > 0 else 0

            # Run defense
            run_plays_def = defense_plays[defense_plays['rush'] == 1]
            yards_per_rush_def = run_plays_def['yards_gained'].mean() if 'yards_gained' in run_plays_def.columns and len(run_plays_def) > 0 else 0

            # Run stop rate (holding opponent to minimal gain)
            run_stops = 0
            for _, play in run_plays_def.iterrows():
                yards_gained = play.get('yards_gained', 0)
                # Stop = holding to 40% or less of needed yards on 1st, 60% on 2nd, prevent conversion on 3rd/4th
                down = play.get('down', 1)
                ydstogo = play.get('ydstogo', 10)

                if down == 1 and yards_gained < ydstogo * 0.4:
                    run_stops += 1
                elif down == 2 and yards_gained < ydstogo * 0.6:
                    run_stops += 1
                elif down >= 3 and yards_gained < ydstogo:
                    run_stops += 1

            run_stop_rate = (run_stops / len(run_plays_def) * 100) if len(run_plays_def) > 0 else 0

            # EPA allowed on pass plays (reflects pass rush quality)
            pass_epa_def = pass_plays_def['epa'].mean() if 'epa' in pass_plays_def.columns and len(pass_plays_def) > 0 else 0

            dline_stats[team] = {
                'team': team,
                'sacks_created': int(sacks_created),
                'qb_hits_created': int(qb_hits_def),
                'pass_attempts_against': int(pass_attempts_def),
                'sack_rate': round(sack_rate_def, 2),
                'yards_per_rush_allowed': round(yards_per_rush_def, 2),
                'run_stop_rate': round(run_stop_rate, 1),
                'pass_rush_epa': round(-pass_epa_def, 3),  # Negative EPA is good for defense
                'run_plays_against': len(run_plays_def)
            }

        self.oline_stats = oline_stats
        self.dline_stats = dline_stats

        return oline_stats, dline_stats

    def _calculate_oline_score(self, team: str) -> float:
        """
        Calculate composite offensive line score.

        Args:
            team: Team abbreviation

        Returns:
            O-line quality score (0-100)
        """
        if team not in self.oline_stats:
            return 50.0  # Neutral if no data

        stats = self.oline_stats[team]

        # Lower sack rate is better (normalize to 0-100 scale)
        # Average sack rate is around 6-7%, excellent is under 4%, poor is over 9%
        sack_score = max(0, 100 - (stats['sack_rate'] * 10))

        # Higher yards per rush is better
        # Average is around 4.0-4.5, excellent is over 5.0
        rush_score = min(100, stats['yards_per_rush'] * 20)

        # Higher run success rate is better
        success_score = stats['run_success_rate']

        # Higher pass block EPA is better
        # Normalize EPA (typical range -0.1 to 0.3)
        epa_score = min(100, max(0, (stats['pass_block_epa'] + 0.1) * 200))

        # Weighted composite
        # Reason: Pass blocking (sack rate, EPA) weighted higher in modern NFL
        composite = (
            sack_score * 0.35 +
            rush_score * 0.25 +
            success_score * 0.20 +
            epa_score * 0.20
        )

        return round(composite, 2)

    def _calculate_dline_score(self, team: str) -> float:
        """
        Calculate composite defensive line score.

        Args:
            team: Team abbreviation

        Returns:
            D-line quality score (0-100)
        """
        if team not in self.dline_stats:
            return 50.0  # Neutral if no data

        stats = self.dline_stats[team]

        # Higher sack rate is better for defense
        sack_score = min(100, stats['sack_rate'] * 10)

        # Lower yards per rush allowed is better
        # Average is around 4.0-4.5, excellent is under 3.5
        rush_defense_score = max(0, 100 - (stats['yards_per_rush_allowed'] * 20))

        # Higher run stop rate is better
        stop_score = stats['run_stop_rate']

        # Higher pass rush EPA is better (already negated for defense)
        epa_score = min(100, max(0, stats['pass_rush_epa'] * 200 + 50))

        # Weighted composite
        composite = (
            sack_score * 0.35 +
            rush_defense_score * 0.25 +
            stop_score * 0.20 +
            epa_score * 0.20
        )

        return round(composite, 2)

    def predict_winner(self, home_team: str, away_team: str) -> Dict[str, Any]:
        """
        Predict winner based on line quality matchup.

        Args:
            home_team: Home team abbreviation
            away_team: Away team abbreviation

        Returns:
            Prediction with winner, confidence, and line matchup analysis
        """
        # Get O-line and D-line scores
        home_oline = self._calculate_oline_score(home_team)
        home_dline = self._calculate_dline_score(home_team)
        away_oline = self._calculate_oline_score(away_team)
        away_dline = self._calculate_dline_score(away_team)

        # Matchup analysis: compare home O-line vs away D-line and vice versa
        # Reason: O-line quality matters most when facing opponent's D-line
        home_offense_advantage = home_oline - away_dline
        away_offense_advantage = away_oline - home_dline

        # Total advantage (positive favors home)
        total_advantage = home_offense_advantage - away_offense_advantage

        # Determine winner
        if total_advantage > 0:
            predicted_winner = home_team
            confidence = min(95, 50 + abs(total_advantage) / 2)
        else:
            predicted_winner = away_team
            confidence = min(95, 50 + abs(total_advantage) / 2)

        return {
            'predicted_winner': predicted_winner,
            'confidence': round(confidence, 1),
            'home_team_stats': {
                'team': home_team,
                'oline_score': home_oline,
                'dline_score': home_dline,
                'offense_matchup_advantage': round(home_offense_advantage, 2),
                'oline_details': self.oline_stats.get(home_team, {}),
                'dline_details': self.dline_stats.get(home_team, {})
            },
            'away_team_stats': {
                'team': away_team,
                'oline_score': away_oline,
                'dline_score': away_dline,
                'offense_matchup_advantage': round(away_offense_advantage, 2),
                'oline_details': self.oline_stats.get(away_team, {}),
                'dline_details': self.dline_stats.get(away_team, {})
            },
            'total_advantage': round(total_advantage, 2),
            'analysis_name': 'Line Quality Analysis'
        }

    def get_analytic_name(self) -> str:
        """Return the name of this analytic."""
        return "Line Quality Analysis"

    def get_analytic_description(self) -> str:
        """Return a description of this analytic."""
        return "Predicts winner based on offensive/defensive line quality using sacks, pressures, and blocking efficiency"
