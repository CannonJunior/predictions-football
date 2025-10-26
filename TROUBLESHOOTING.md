# Troubleshooting Guide

## Common Issues and Solutions

### ❌ 500 Internal Server Error - "HTTP Error 404: Not Found"

**Symptom**: Frontend shows error loading matchups, console shows 500 error

**Cause**: The `current_season` in `config.yaml` is set to a future/invalid season (e.g., 2025 when data only exists for 2024)

**Solution**:
```yaml
# Edit config.yaml
nfl_data:
  current_season: 2024  # Change from 2025 to 2024
```

Then restart the server:
```bash
./start.sh
```

**Why this happens**: The nfl-data-py library doesn't have data for future seasons. The current NFL season (as of Oct 2024) is 2024.

---

### ❌ Port 7474 Already in Use

**Symptom**: Server won't start, shows port in use error

**Solution 1 (Automatic)**:
```bash
./start.sh  # Automatically kills existing process
```

**Solution 2 (Manual)**:
```bash
# Find and kill process
lsof -ti:7474 | xargs kill -9

# Start server
uv run server.py
```

---

### ❌ No Betting Odds Showing

**Symptom**: Betting columns show "-" instead of spreads/totals

**Cause**: No Odds API key configured in `.env`

**Solution**:
```bash
# 1. Copy example env file
cp .env.example .env

# 2. Get free API key from https://the-odds-api.com/

# 3. Edit .env and add key
ODDS_API_KEY=your_actual_key_here

# 4. Restart server
./start.sh
```

**Note**: Application works without odds API, just won't show betting lines.

---

### ❌ No Data Loading / Empty Table

**Symptom**: Matchups table is empty, no error shown

**Possible Causes & Solutions**:

1. **Wrong Season Year**
   ```yaml
   # In config.yaml, make sure:
   nfl_data:
     current_season: 2024  # Current season
   ```

2. **No Games This Week**
   - Check if it's NFL offseason
   - The app fetches current/upcoming week only

3. **Network Issue**
   - Check internet connection
   - nfl-data-py requires internet to fetch data

4. **Cache Corruption**
   ```bash
   # Clear cache and restart
   rm -rf cache/*
   ./start.sh
   ```

---

### ❌ Static Files Not Loading (CSS/JS)

**Symptom**: Page loads but no styling, JavaScript not working

**Cause**: Static files directory structure incorrect

**Solution**: Verify directory structure:
```bash
frontend/
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
└── templates/
    └── index.html
```

If structure is wrong, Flask won't find the files.

---

### ❌ Analytics Not Calculating

**Symptom**: Predictions show as "-" or have low confidence

**Possible Causes**:

1. **No Play-by-Play Data** (for Analytics #2 and #3)
   - First fetch takes time (~1-2 minutes)
   - Check logs: `tail -f logs/app.log`
   - EPA and line stats require play-by-play data

2. **Early in Season**
   - Not enough games played yet
   - Elo ratings need games to stabilize
   - Simple analysis will work earliest

3. **Team Not Found**
   - Check team abbreviation is correct
   - Use official NFL team codes (KC, BUF, etc.)

---

### ❌ D3.js Visualization Not Showing

**Symptom**: Chart area is blank

**Possible Causes**:

1. **No Matchup Data**
   - Visualizations only appear when matchups are loaded
   - Check if table has data first

2. **Browser Console Errors**
   - Open browser console (F12)
   - Check for JavaScript errors
   - D3.js CDN may be blocked

3. **Container Width Issue**
   ```javascript
   // Check in browser console:
   document.getElementById('confidence-chart').offsetWidth
   // Should be > 0
   ```

---

### ❌ Tests Failing

**Symptom**: `pytest` shows failures

**Common Solutions**:

1. **Missing Dependencies**
   ```bash
   uv sync  # Install all dependencies
   ```

2. **Working Directory Issue**
   ```bash
   # Run tests from project root
   cd /path/to/predictions-football
   uv run pytest tests/ -v
   ```

3. **Config File Missing**
   - Tests require `config.yaml` in project root
   - Make sure you're in the correct directory

---

### ❌ Server Crashes on Startup

**Symptom**: Server starts then immediately crashes

**Check Logs**:
```bash
# View error logs
cat logs/app.log

# Or check stderr from start script
./start.sh
```

**Common Causes**:

1. **Missing Dependencies**
   ```bash
   uv sync
   ```

2. **Invalid config.yaml**
   - Check YAML syntax (no tabs, proper indentation)
   - Use a YAML validator

3. **Permission Issues**
   ```bash
   # Make sure cache/logs directories are writable
   chmod 755 cache logs
   ```

---

### ❌ Slow Performance / Long Load Times

**Symptom**: Page takes forever to load

**Causes & Solutions**:

1. **First-Time Data Fetch**
   - Play-by-play data is large (~100MB)
   - First load takes 1-2 minutes
   - Subsequent loads use cache (much faster)

2. **Cache Disabled**
   ```python
   # In backend/nfl_data.py, caching is automatic
   # Check cache directory exists:
   ls -la cache/
   ```

3. **Too Many Seasons**
   ```yaml
   # In config.yaml, reduce:
   nfl_data:
     historical_seasons: 1  # Instead of 3
   ```

---

### ❌ NCAAF Tab Shows "Coming Soon"

**Symptom**: Clicking NCAAF tab shows placeholder message

**This is Expected**: NCAAF is planned for future implementation

**Current Status**: Only NFL is implemented

---

## Environment-Specific Issues

### Python Version Issues

**Error**: "Python version not supported"

**Solution**:
```bash
# Check Python version (need 3.12+)
python3 --version

# If too old, install Python 3.12
# Then reinitialize uv
uv sync
```

---

### uv Command Not Found

**Error**: `bash: uv: command not found`

**Solution**:
```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or use pip instead
pip install -r requirements.txt  # if you create one
```

---

## Getting Help

### Check Logs
```bash
# Application logs
cat logs/app.log

# Server output
# (visible in terminal when running ./start.sh)
```

### Verify Server Status
```bash
# Check if server is running
lsof -ti:7474

# Test API directly
curl http://127.0.0.1:7474/api/nfl/matchups
```

### Debug Mode
Server runs in debug mode by default:
- Shows detailed error messages
- Auto-reloads on code changes
- Debugger PIN shown in logs

---

## Quick Fixes Checklist

When something goes wrong, try these in order:

1. ✅ Check `config.yaml` - especially `current_season: 2024`
2. ✅ Restart server: `./start.sh`
3. ✅ Clear cache: `rm -rf cache/*`
4. ✅ Check internet connection
5. ✅ Reinstall dependencies: `uv sync`
6. ✅ Check logs: `cat logs/app.log`
7. ✅ Check browser console (F12)
8. ✅ Test API directly: `curl http://127.0.0.1:7474/api/nfl/matchups`

---

## Still Having Issues?

1. Check `README.md` for detailed documentation
2. Review `TASK.md` for known issues
3. Check browser console for frontend errors
4. Check server logs for backend errors
5. Verify all dependencies installed: `uv sync`

---

**Last Updated**: 2025-10-24
**Application Version**: 1.0.0
