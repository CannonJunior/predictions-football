# Critical Temporal Data Fixes and Enhancements

## Problem Statement

Current analytics are using **end-of-season data** when making predictions for historical games. This is incorrect and inflates accuracy metrics. Analytics must ONLY use data available **at the time the game was played**.

## Example of the Problem

**Incorrect** (Current):
- Predicting Week 3 game using Elo ratings calculated through Week 18
- Using point differential that includes Week 4-18 games
- Result: Artificially high accuracy because we're "predicting" with future knowledge

**Correct** (Fixed):
- Predicting Week 3 game using Elo ratings calculated only through Week 2
- Using point differential from only Weeks 1-2
- Result: True predictive accuracy

---

## Solutions Implemented

### 1. Temporal Data Manager (`backend/temporal_data.py`)

Created `TemporalDataManager` class that provides point-in-time snapshots:

```python
# Get team stats BEFORE a specific week
stats = temporal_manager.get_team_stats_before_week(team="KC", week=5)
# Returns stats from weeks 1-4 only

# Get Elo ratings AT a specific week
elo_ratings = temporal_manager.calculate_elo_at_week(week=5)
# Returns Elo calculated through week 4

# Get recent form (momentum)
form = temporal_manager.get_recent_form(team="KC", week=5, last_n_games=3)
# Returns stats from last 3 games before week 5
```

### 2. New Analytics Created

#### Analytics #4: Pythagorean Expectation
- **File**: `analytics/pythagorean_analysis.py`
- **Formula**: Win% = PF^2.37 / (PF^2.37 + PA^2.37)
- **Uses**: Points scored/allowed up to game time
- **Strength**: Proven predictor of team quality

#### Analytics #5: Momentum Analysis
- **File**: `analytics/momentum_analysis.py`
- **Formula**: Momentum = 50 + (Recent Win% - 0.5) * 50 + (Avg Margin / 35) * 25
- **Uses**: Last 3 games before current game
- **Strength**: Captures hot/cold streaks

#### Analytics #6: Turnover Margin Analysis
- **File**: `analytics/turnover_analysis.py`
- **Formula**: Expected Points = Turnover Margin/Game * 4 points/turnover
- **Uses**: Turnovers forced/committed up to game time
- **Strength**: Turnovers are strong win predictors

---

## Server Changes Needed

### Current Issues in `server.py`:

1. **Line 96-105**: Loads ALL season data, not point-in-time
```python
# WRONG - uses end of season data
schedule_df = nfl.import_schedules([season])
team_stats = nfl_data.get_team_stats(season)  # All weeks
```

2. **Line 111-114**: Analytics see all future games
```python
# WRONG - Elo calculated through all games
comparative_analyzer.calculate_elo_ratings(schedule_df)
```

### Required Fixes:

```python
# RIGHT - Use temporal data
from backend.temporal_data import TemporalDataManager

temporal_mgr = TemporalDataManager(season)

for game in games:
    week = game['week']
    home_team = game['home_team']['abbreviation']
    away_team = game['away_team']['abbreviation']

    # Get data BEFORE this game
    home_stats = temporal_mgr.get_team_stats_before_week(home_team, week)
    away_stats = temporal_mgr.get_team_stats_before_week(away_team, week)

    # Get Elo AT this point in time
    elo_ratings = temporal_mgr.calculate_elo_at_week(week)

    # Get recent form
    home_form = temporal_mgr.get_recent_form(home_team, week)
    away_form = temporal_mgr.get_recent_form(away_team, week)

    # Get turnover stats
    home_to = temporal_mgr.get_turnover_stats_before_week(home_team, week)
    away_to = temporal_mgr.get_turnover_stats_before_week(away_team, week)

    # Now make predictions with point-in-time data
    simple_pred = simple_analyzer.predict_winner(
        home_team, away_team,
        home_stats, away_stats  # Data before this game only
    )
```

---

## Frontend Enhancements Needed

### 1. Analytics Selector

Add checkboxes to select which analytics to display:

```html
<div class="analytics-selector">
    <h3>Select Analytics to Display:</h3>
    <label><input type="checkbox" checked data-analytic="simple"> Simple Greedy</label>
    <label><input type="checkbox" checked data-analytic="comparative"> Comparative (Elo+EPA)</label>
    <label><input type="checkbox" data-analytic="line"> Line Quality</label>
    <label><input type="checkbox" data-analytic="pythagorean"> Pythagorean</label>
    <label><input type="checkbox" data-analytic="momentum"> Momentum</label>
    <label><input type="checkbox" data-analytic="turnover"> Turnover Margin</label>
</div>
```

### 2. Clickable Predictions with Calculation Details

Each prediction cell should show calculation on click:

```javascript
// When prediction is clicked
showCalculationModal(prediction) {
    const details = prediction.calculation_details;

    modal.innerHTML = `
        <h3>${prediction.analysis_name}</h3>
        <h4>Prediction: ${prediction.predicted_winner} (${prediction.confidence}%)</h4>

        <div class="calc-section">
            <h5>Formula:</h5>
            <pre>${details.formula}</pre>
        </div>

        <div class="calc-section">
            <h5>Home Team Calculation:</h5>
            <pre>${details.home_calculation}</pre>
        </div>

        <div class="calc-section">
            <h5>Away Team Calculation:</h5>
            <pre>${details.away_calculation}</pre>
        </div>

        <div class="calc-section">
            <h5>Final Comparison:</h5>
            <p>${details.final_comparison}</p>
        </div>
    `;
}
```

### 3. Dynamic Table Columns

Table should only show selected analytics:

```javascript
// Update table headers based on selection
updateTableColumns(selectedAnalytics) {
    const headerRow = document.querySelector('#matchups-table thead tr');

    // Clear analytics columns
    // Add only selected analytics
    selectedAnalytics.forEach(analytic => {
        const th = document.createElement('th');
        th.textContent = analytic.name;
        headerRow.appendChild(th);
    });
}
```

---

## API Endpoint Changes

### New Endpoint: GET /api/nfl/analytics/list

Returns all available analytics:

```json
{
    "success": true,
    "analytics": [
        {
            "id": "simple_greedy",
            "name": "Simple Greedy Analysis",
            "description": "Win %, point differential, yardage",
            "enabled_by_default": true
        },
        {
            "id": "comparative",
            "name": "Comparative (Elo+EPA)",
            "description": "Strength-of-schedule adjusted",
            "enabled_by_default": true
        },
        ...
    ]
}
```

### Modified: GET /api/nfl/matchups?week=N&analytics=id1,id2,id3

Accepts analytics parameter to specify which to calculate:

```
GET /api/nfl/matchups?week=9&analytics=simple_greedy,momentum,pythagorean
```

---

## Testing Strategy

### 1. Verify Temporal Accuracy

Pick a historical game and verify predictions only use prior data:

```python
# Test: Week 5 game between KC and MIN
# Should only use Weeks 1-4 data

week_5_game = get_game('KC', 'MIN', week=5)

# Verify team stats are from weeks 1-4 only
assert team_stats['games_played'] == 4

# Verify Elo uses only weeks 1-4
assert elo_rating_week_5 != elo_rating_week_18
```

### 2. Compare Accuracy Metrics

Before and after temporal fixes:

```
BEFORE (using future data):
- Simple: 73.9%
- Comparative: 70.2%
- Line: 46.7%

AFTER (using point-in-time data):
- Should be lower (more realistic)
- Expected: 55-65% range
```

### 3. Verify Calculation Details

Click on a prediction and verify:
- Formula shown
- Actual numbers used
- Step-by-step calculation
- Numbers match team's stats at that point in time

---

## Implementation Priority

1. **CRITICAL**: Fix temporal data in existing analytics (prevents wrong accuracy)
2. **HIGH**: Add 3 new analytics (provides more prediction options)
3. **HIGH**: Add analytics selector UI (allows customization)
4. **MEDIUM**: Make predictions clickable (shows transparency)
5. **LOW**: Performance optimizations

---

## Files to Modify

### Backend
- [x] `backend/temporal_data.py` - Created
- [x] `analytics/pythagorean_analysis.py` - Created
- [x] `analytics/momentum_analysis.py` - Created
- [x] `analytics/turnover_analysis.py` - Created
- [ ] `server.py` - Needs major refactor to use temporal data
- [ ] `analytics/simple_analysis.py` - Update to accept pre-calculated stats
- [ ] `analytics/comparative_analysis.py` - Update to use temporal Elo
- [ ] `analytics/line_quality_analysis.py` - Update to use temporal data

### Frontend
- [ ] `frontend/templates/index.html` - Add selector UI, make predictions clickable
- [ ] `frontend/static/js/app.js` - Add selection logic, click handlers
- [ ] `frontend/static/css/style.css` - Add styles for new components

---

## Next Steps

1. Update `server.py` to use `TemporalDataManager`
2. Modify existing analytics to accept temporal data
3. Add analytics selector to frontend
4. Make predictions clickable with calculation modals
5. Test with historical data
6. Verify accuracy metrics are realistic

---

**Status**: Framework created, server integration needed
**Estimated Work**: 2-3 hours for complete implementation
**Priority**: HIGH - Current metrics are misleading
