# Football Predictions Application

An interactive web application for predicting American football outcomes using multiple advanced analytics. Features separate analysis for NFL and NCAAF (college football) with real-time betting lines and sophisticated prediction models.

## Features

### 🏈 Multi-League Support
- **NFL**: Complete analysis of current week's matchups
- **NCAAF**: Coming soon!

### 📊 Three Advanced Analytics Engines

1. **Simple Greedy Analysis**
   - Win percentage comparison
   - Point differential analysis
   - Yardage differential metrics
   - Quick, straightforward predictions

2. **Comparative Analysis (Elo + EPA)**
   - Elo ratings that adjust for strength of schedule
   - Expected Points Added (EPA) from play-by-play data
   - Accounts for opponent quality
   - Historical performance weighting

3. **Line Quality Analysis**
   - Offensive line assessment (pass protection, run blocking)
   - Defensive line evaluation (sacks, pressures, run defense)
   - Matchup-specific predictions
   - Advanced blocking/pressure metrics

### 💰 Betting Integration
- Live betting lines and spreads
- Over/under totals
- Moneyline odds
- Powered by The Odds API

### 📈 Interactive Visualizations
- D3.js-powered confidence comparisons
- Interactive charts and graphs
- Sortable matchup tables
- Real-time data updates

## Installation

### Prerequisites
- Python 3.12 or higher
- `uv` package manager (recommended)

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd predictions-football
```

2. **Install dependencies**
```bash
uv sync
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

4. **Get API Keys** (Optional but recommended)
   - The Odds API: Get a free key at [https://the-odds-api.com/](https://the-odds-api.com/)
   - Add to `.env`: `ODDS_API_KEY=your_key_here`

## Usage

### Running the Server

**Recommended Method (using start.sh):**
```bash
./start.sh
```

The `start.sh` script will:
- Check if any process is using port 7474
- Kill that process if found
- Start the application

**Alternative Method:**
```bash
uv run server.py
```

The application will start on **port 7474** (configured in `config.yaml`).

Access the application at: **http://127.0.0.1:7474**

### Configuration

All settings are managed in `config.yaml`:

- **Server settings**: Port (7474), host, debug mode
- **API keys**: Odds API key
- **Data settings**: Cache expiration, seasons to load
- **Analytics settings**: Elo K-factor, home advantage, etc.

**IMPORTANT**: Never hardcode values! All configurable values are in `config.yaml`.

## Project Structure

```
predictions-football/
├── analytics/              # Analytics engines
│   ├── simple_analysis.py      # Analytics #1: Simple greedy
│   ├── comparative_analysis.py # Analytics #2: Elo + EPA
│   └── line_quality_analysis.py # Analytics #3: O-line/D-line
├── backend/                # Backend modules
│   ├── config_loader.py        # Configuration management
│   ├── nfl_data.py            # NFL data fetching
│   └── odds_data.py           # Betting odds fetching
├── frontend/               # Frontend files
│   ├── static/
│   │   ├── css/style.css      # Styling
│   │   └── js/app.js          # JavaScript + D3.js
│   └── templates/
│       └── index.html         # Main HTML page
├── tests/                  # Unit tests
├── cache/                  # Data cache directory
├── config.yaml            # Main configuration
├── server.py              # Flask application
├── .env.example           # Environment variables template
├── CLAUDE.md              # Project guidelines
├── TASK.md                # Task tracking
└── README.md              # This file
```

## Data Sources

### NFL Data
- **nfl-data-py**: Play-by-play, schedules, rosters, team stats (FREE)
- **Source**: nflfastR project, high-quality NFL data

### Betting Odds
- **The Odds API**: Spreads, totals, moneylines from major sportsbooks (FREE tier available)

### Analytics Methods
- **Elo Ratings**: Strength-of-schedule adjusted team rankings
- **EPA (Expected Points Added)**: Play-by-play efficiency metrics
- **Line Metrics**: Calculated from play-by-play sack, pressure, and blocking data

## API Endpoints

### GET /api/nfl/matchups
Returns current week's NFL matchups with predictions and betting lines.

**Response:**
```json
{
  "success": true,
  "season": 2025,
  "week": 5,
  "matchups": [...],
  "analytics_info": {...}
}
```

### GET /api/nfl/team/<team_abbr>
Returns detailed statistics for a specific team.

**Response:**
```json
{
  "success": true,
  "team": "KC",
  "stats": {...},
  "record": {...},
  "elo_rating": 1650,
  "epa_stats": {...},
  "oline_stats": {...},
  "dline_stats": {...}
}
```

## Development

### Running Tests
```bash
uv run pytest tests/
```

### Code Style Guidelines
- **No files over 500 lines**: Refactor into modules
- **No hardcoded values**: Use `config.yaml`
- **Always comment complex logic**: Use `# Reason:` comments
- **Unit tests required**: For all new features

### Port Configuration
**CRITICAL**: This application runs on **port 7474**. Never change without explicit permission.

## Analytics Details

### Analytics #1: Simple Greedy Analysis
Uses basic counting statistics to quickly assess team strength:
- Win percentage (weighted 60%)
- Point differential (weighted 30%)
- Yardage differential (weighted 10%)

### Analytics #2: Comparative Analysis
Combines Elo ratings and EPA for strength-of-schedule adjusted predictions:
- **Elo Ratings**: Iteratively updated based on game results and opponent quality
- **EPA**: Measures offensive and defensive efficiency per play
- **Combined Model**: 70% Elo, 30% EPA

### Analytics #3: Line Quality Analysis
Evaluates offensive and defensive line matchups:
- **O-line Metrics**: Sack rate, QB hits, yards per rush, success rate
- **D-line Metrics**: Sacks created, run stop rate, pressure rate
- **Matchup Analysis**: Compares each team's O-line vs opponent's D-line

## Future Enhancements

Planned additional analytics:
- **Coordinator Quality**: Assess play-calling effectiveness
- **Scheme Matching**: Offensive vs defensive scheme analysis
- **Pass Chart Analysis**: Geospatial QB passing vs defensive coverage
- **Weather Impact**: Incorporate weather conditions
- **Injury Adjustments**: Account for key player injuries
- **NCAAF Support**: Full college football predictions

## Scripts

### start.sh
Automated startup script that:
1. Checks for existing processes on port 7474
2. Kills any conflicting processes
3. Starts the Flask server

Usage:
```bash
./start.sh
```

## Troubleshooting

### Port already in use
- Use `./start.sh` which automatically handles this
- Or manually: `lsof -ti:7474 | xargs kill -9`

### No betting odds showing
- Check that you've set `ODDS_API_KEY` in your `.env` file
- Verify you haven't exceeded your API quota
- Application will work without odds, just won't display betting lines

### Cache issues
- Delete the `cache/` directory to force fresh data fetch
- Adjust `cache_expiration_hours` in `config.yaml`

### Performance issues
- Play-by-play data is large; first load may be slow
- Subsequent loads use cached data
- Consider reducing `historical_seasons` in config

## Contributing

1. Check `TASK.md` for current tasks
2. Create unit tests for new features
3. Update `TASK.md` when completing tasks
4. Follow code style in `CLAUDE.md`
5. Never commit `.env` or cache files

## License

MIT License - See LICENSE file for details

## Credits

- **Data**: nfl-data-py (nflfastR project)
- **Betting Odds**: The Odds API
- **Visualizations**: D3.js by Mike Bostock
- **Backend**: Flask, Pandas, NumPy
- **Analytics**: Elo rating system, EPA methodology

---

**Server Port**: 7474
**Last Updated**: 2025-10-24
