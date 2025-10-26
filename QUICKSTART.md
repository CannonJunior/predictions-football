# Football Predictions - Quick Start Guide

## 🚀 Get Started in 3 Steps

### 1. Install Dependencies
```bash
uv sync
```

### 2. Configure API Key (Optional)
```bash
cp .env.example .env
# Edit .env and add your Odds API key (optional)
# Get free key at: https://the-odds-api.com/
```

### 3. Start the Application
```bash
./start.sh
```

**That's it!** Open your browser to: **http://127.0.0.1:7474**

---

## 📖 What You'll See

### Main Page Features
- **League Tabs**: Switch between NFL and NCAAF (NFL active now)
- **Season/Week Info**: Current season and week being analyzed
- **Analytics Cards**: Overview of the 3 prediction engines
- **Matchup Table**: Complete game predictions with:
  - Betting lines (spread, over/under, favorite)
  - 3 different analytics predictions
  - Consensus prediction with confidence
- **Confidence Chart**: D3.js visualization comparing analytics

### The 3 Analytics Engines

**Analytics #1: Simple Greedy**
- Quick predictions using win %, point diff, yardage diff
- Best for: Fast, straightforward analysis

**Analytics #2: Comparative (Elo + EPA)**
- Adjusts for strength of schedule using Elo ratings
- Includes Expected Points Added (EPA) metrics
- Best for: Strength-adjusted predictions

**Analytics #3: Line Quality**
- Focuses on O-line vs D-line matchups
- Uses sacks, pressures, run blocking stats
- Best for: Trenches-focused predictions

---

## 🛠️ Common Commands

### Start the Server
```bash
./start.sh
```

### Run Tests
```bash
uv run pytest tests/ -v
```

### Check Server Status
```bash
curl http://127.0.0.1:7474/
```

### Stop the Server
```bash
# Find process on port 7474
lsof -ti:7474

# Kill it
lsof -ti:7474 | xargs kill -9

# Or just run ./start.sh again (it auto-kills)
```

---

## 📊 API Endpoints

### Get All Matchups
```bash
curl http://127.0.0.1:7474/api/nfl/matchups
```

### Get Team Details
```bash
curl http://127.0.0.1:7474/api/nfl/team/KC
```

---

## 🔧 Configuration

Edit `config.yaml` to customize:
- Server port (default: 7474)
- Elo K-factor, home advantage
- Cache expiration times
- Analytics weights
- Current season

**IMPORTANT**: Never hardcode values! Always use `config.yaml`.

---

## 📁 Project Structure

```
predictions-football/
├── start.sh              ← Start here!
├── server.py             ← Flask backend
├── config.yaml           ← All settings
├── analytics/            ← 3 prediction engines
├── backend/              ← Data fetchers
├── frontend/             ← HTML/CSS/JS
└── tests/                ← Unit tests
```

---

## 🆘 Troubleshooting

**Port already in use?**
→ Run `./start.sh` (auto-kills conflicting process)

**No betting odds showing?**
→ Add `ODDS_API_KEY` to `.env` (optional, works without it)

**Data not loading?**
→ Check internet connection (needs to fetch NFL data)

**Server won't start?**
→ Make sure dependencies are installed: `uv sync`

---

## 📚 More Info

- **Full Documentation**: See `README.md`
- **Task Tracking**: See `TASK.md`
- **Project Summary**: See `PROJECT_SUMMARY.md`

---

## ✨ Key Features

- ✅ 3 Advanced Analytics Engines
- ✅ Real-time Betting Lines
- ✅ D3.js Interactive Visualizations
- ✅ Responsive Design
- ✅ Automatic Data Caching
- ✅ Consensus Predictions
- ✅ NFL Current Week Analysis

---

**Made with**: Python, Flask, D3.js, nfl-data-py
**Port**: 7474
**Status**: ✅ Running
