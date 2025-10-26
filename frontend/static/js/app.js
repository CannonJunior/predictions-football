/**
 * Football Predictions Frontend - Enhanced Version
 * Week selection, clickable analytics, performance tracking
 */

class FootballPredictionsApp {
    constructor() {
        this.currentSeason = 2025;  // Default to 2025
        this.currentWeek = null;
        this.availableWeeks = [];
        this.apiBase = '';
        this.availableAnalytics = [];
        this.selectedAnalytics = [];
        this.currentMatchupsData = null;
        this.init();
    }

    init() {
        this.loadAvailableAnalytics();
        this.populateSeasonSelector();
        this.loadAvailableWeeks();
        this.setupEventListeners();
        this.loadPerformanceData();
    }

    populateSeasonSelector() {
        const select = document.getElementById('season-select');
        select.innerHTML = '';

        // Add seasons from 2024 to 2025
        const seasons = [2024, 2025];
        seasons.forEach(season => {
            const option = document.createElement('option');
            option.value = season;
            option.textContent = `${season}-${season + 1}`;
            if (season === this.currentSeason) {
                option.selected = true;
            }
            select.appendChild(option);
        });
    }

    setupEventListeners() {
        // Season selector
        document.getElementById('season-select').addEventListener('change', (e) => {
            this.currentSeason = parseInt(e.target.value);
            this.loadAvailableWeeks();
        });

        // Week selector
        document.getElementById('week-select').addEventListener('change', (e) => {
            this.currentWeek = parseInt(e.target.value);
            this.loadWeekData(this.currentWeek);
        });

        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.loadWeekData(this.currentWeek);
            this.loadPerformanceData();
        });

        // Apply analytics selection button
        document.getElementById('apply-analytics-btn').addEventListener('click', () => {
            this.applyAnalyticsSelection();
        });

        // Modal close buttons
        document.querySelectorAll('.close').forEach(closeBtn => {
            closeBtn.addEventListener('click', () => {
                const modalId = closeBtn.dataset.modal;
                document.getElementById(modalId).classList.add('hidden');
            });
        });

        // Click outside modal to close
        window.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                e.target.classList.add('hidden');
            }
        });
    }

    async loadAvailableAnalytics() {
        try {
            const response = await fetch(`${this.apiBase}/api/nfl/analytics/list`);
            const data = await response.json();

            if (data.success) {
                this.availableAnalytics = data.analytics;
                // Set default selected analytics (those enabled by default)
                this.selectedAnalytics = data.analytics
                    .filter(a => a.enabled_by_default)
                    .map(a => a.id);

                this.displayAnalyticsList();
            }
        } catch (error) {
            console.error('Error loading analytics:', error);
        }
    }

    displayAnalyticsList() {
        const container = document.getElementById('analytics-list');
        container.innerHTML = '';

        this.availableAnalytics.forEach((analytic, index) => {
            const analyticDiv = document.createElement('div');
            analyticDiv.className = 'analytic-item';

            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.id = `analytic-${analytic.id}`;
            checkbox.value = analytic.id;
            checkbox.checked = this.selectedAnalytics.includes(analytic.id);

            const label = document.createElement('label');
            label.htmlFor = `analytic-${analytic.id}`;
            label.innerHTML = `
                <span class="analytic-number">${index + 1}</span>
                <span class="analytic-info">
                    <strong>${analytic.name}</strong>
                    <small>${analytic.description}</small>
                </span>
            `;

            // Make name clickable to show details
            label.querySelector('strong').style.cursor = 'pointer';
            label.querySelector('strong').style.textDecoration = 'underline';
            label.querySelector('strong').addEventListener('click', (e) => {
                e.preventDefault();
                this.showAnalyticDetails(analytic.id);
            });

            analyticDiv.appendChild(checkbox);
            analyticDiv.appendChild(label);
            container.appendChild(analyticDiv);
        });
    }

    applyAnalyticsSelection() {
        // Get selected analytics from checkboxes
        this.selectedAnalytics = [];
        document.querySelectorAll('#analytics-list input[type="checkbox"]:checked').forEach(cb => {
            this.selectedAnalytics.push(cb.value);
        });

        // Reload current week data with selected analytics
        if (this.currentWeek) {
            this.loadWeekData(this.currentWeek);
            this.loadPerformanceData();
        }
    }

    async loadAvailableWeeks() {
        try {
            const response = await fetch(`${this.apiBase}/api/nfl/weeks?season=${this.currentSeason}`);
            const data = await response.json();

            if (data.success) {
                this.availableWeeks = data.available_weeks;
                this.currentWeek = data.current_week;

                // Populate week selector
                const select = document.getElementById('week-select');
                select.innerHTML = '';

                data.available_weeks.forEach(week => {
                    const option = document.createElement('option');
                    option.value = week;
                    option.textContent = `Week ${week}`;
                    if (week === data.current_week) {
                        option.textContent += ' (Current)';
                        option.selected = true;
                    }
                    select.appendChild(option);
                });

                // Load current week data
                this.loadWeekData(this.currentWeek);
            }
        } catch (error) {
            console.error('Error loading weeks:', error);
            this.showError('Failed to load available weeks');
        }
    }

    async loadWeekData(week) {
        this.showLoading(true);
        this.hideError();

        try {
            // Build URL with selected analytics and season
            let url = `${this.apiBase}/api/nfl/matchups?season=${this.currentSeason}&week=${week}`;
            if (this.selectedAnalytics.length > 0) {
                url += `&analytics=${this.selectedAnalytics.join(',')}`;
            }

            const response = await fetch(url);
            const data = await response.json();

            if (data.success) {
                this.currentMatchupsData = data;
                this.displayMatchups(data);
            } else {
                this.showError(data.error || 'Failed to load matchups');
            }
        } catch (error) {
            console.error('Error loading matchups:', error);
            this.showError('Failed to connect to server');
        } finally {
            this.showLoading(false);
        }
    }

    async loadPerformanceData() {
        try {
            // Build URL with selected analytics and season
            let url = `${this.apiBase}/api/nfl/analytics/performance?season=${this.currentSeason}`;
            if (this.selectedAnalytics.length > 0) {
                url += `&analytics=${this.selectedAnalytics.join(',')}`;
            }

            const response = await fetch(url);
            const data = await response.json();

            if (data.success) {
                this.displayPerformance(data);
            }
        } catch (error) {
            console.error('Error loading performance data:', error);
        }
    }

    displayPerformance(data) {
        const container = document.getElementById('performance-cards');
        container.innerHTML = '';

        if (!data.analytics_performance || data.analytics_performance.length === 0) {
            container.innerHTML = '<div class="loading-text">No completed games yet this season</div>';
            return;
        }

        data.analytics_performance.forEach(perf => {
            const card = document.createElement('div');
            card.className = 'performance-card';

            const accuracyClass = perf.accuracy >= 60 ? 'good' : perf.accuracy >= 50 ? 'ok' : 'poor';

            card.innerHTML = `
                <div class="perf-name">${perf.analytic}</div>
                <div class="perf-accuracy ${accuracyClass}">${perf.accuracy}%</div>
                <div class="perf-record">${perf.correct} / ${perf.total} correct</div>
            `;

            container.appendChild(card);
        });

        // Add summary
        const summary = document.createElement('div');
        summary.className = 'performance-summary-text';
        summary.textContent = `Based on ${data.total_games} completed games`;
        container.appendChild(summary);
    }

    displayMatchups(data) {
        document.getElementById('matchups-title').textContent =
            `Week ${data.week} Matchups (${data.matchups.length} games)`;

        // Update table headers dynamically
        this.updateTableHeaders();

        const tbody = document.getElementById('matchups-body');
        tbody.innerHTML = '';

        data.matchups.forEach(matchup => {
            const row = this.createMatchupRow(matchup);
            tbody.appendChild(row);
        });
    }

    updateTableHeaders() {
        const headerRow = document.getElementById('table-header-row');

        // Remove existing analytics columns
        const existingAnalyticHeaders = headerRow.querySelectorAll('.analytic-header');
        existingAnalyticHeaders.forEach(h => h.remove());

        // Get consensus and result columns to insert before
        const consensusCol = headerRow.querySelector('.consensus-col');

        // Add selected analytics headers
        this.selectedAnalytics.forEach(analyticId => {
            const analytic = this.availableAnalytics.find(a => a.id === analyticId);
            if (analytic) {
                const th = document.createElement('th');
                th.className = 'analytic-header';
                th.textContent = analytic.name;
                headerRow.insertBefore(th, consensusCol);
            }
        });
    }

    createMatchupRow(matchup) {
        const row = document.createElement('tr');

        const gameDate = new Date(matchup.date);
        const dateStr = gameDate.toLocaleDateString('en-US', {
            month: 'short', day: 'numeric',
            hour: 'numeric', minute: '2-digit'
        });

        // Determine result display
        let resultDisplay = '-';
        if (matchup.status === 'post' && matchup.home_score !== null) {
            resultDisplay = `${matchup.away_team} ${matchup.away_score} - ${matchup.home_score} ${matchup.home_team}`;
            if (matchup.actual_winner) {
                resultDisplay += `<br><strong>Winner: ${matchup.actual_winner}</strong>`;
            }
        } else if (matchup.status === 'in') {
            resultDisplay = '⚡ LIVE';
        }

        // Create standard cells
        row.innerHTML = `
            <td>${dateStr}</td>
            <td>
                <strong>${matchup.away_team}</strong><br>
                <small>${matchup.away_record}</small>
            </td>
            <td>
                <strong>${matchup.home_team}</strong><br>
                <small>${matchup.home_record}</small>
            </td>
            <td>${this.formatSpread(matchup.betting.spread)}</td>
            <td>${this.formatOverUnder(matchup.betting.over_under)}</td>
        `;

        // Add selected analytics cells dynamically
        this.selectedAnalytics.forEach(analyticId => {
            const prediction = matchup.analytics[analyticId];
            const td = document.createElement('td');
            td.innerHTML = this.formatPrediction(prediction, matchup.actual_winner);

            // Make clickable if prediction exists
            if (prediction && prediction.calculation_details) {
                td.style.cursor = 'pointer';
                td.classList.add('clickable-prediction');
                td.addEventListener('click', () => {
                    this.showCalculationDetails(prediction, matchup.home_team, matchup.away_team);
                });
            }

            row.appendChild(td);
        });

        // Add consensus and result
        const consensusTd = document.createElement('td');
        consensusTd.className = 'consensus-col';
        consensusTd.innerHTML = this.formatPrediction(matchup.consensus, matchup.actual_winner);
        row.appendChild(consensusTd);

        const resultTd = document.createElement('td');
        resultTd.innerHTML = resultDisplay;
        row.appendChild(resultTd);

        return row;
    }

    formatSpread(spread) {
        if (spread === null || spread === undefined) return '-';
        const sign = spread > 0 ? '+' : '';
        return `${sign}${spread.toFixed(1)}`;
    }

    formatOverUnder(total) {
        if (total === null || total === undefined) return '-';
        return total.toFixed(1);
    }

    formatPrediction(prediction, actualWinner) {
        if (!prediction) return '-';

        const winner = prediction.predicted_winner;
        const confidence = Math.min(100, Math.max(0, prediction.confidence));

        // Check if prediction was correct
        let correctClass = '';
        let correctIcon = '';
        if (actualWinner) {
            if (winner === actualWinner) {
                correctClass = 'correct-prediction';
                correctIcon = ' ✓';
            } else if (actualWinner !== 'TIE') {
                correctClass = 'wrong-prediction';
                correctIcon = ' ✗';
            }
        }

        return `
            <div class="prediction-cell ${correctClass}">
                <span class="predicted-team">${winner}${correctIcon}</span>
                <span class="confidence">${confidence.toFixed(0)}%</span>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${confidence}%"></div>
                </div>
            </div>
        `;
    }

    async showAnalyticDetails(analyticKey) {
        try {
            const response = await fetch(`${this.apiBase}/api/nfl/analytics/details/${analyticKey}`);
            const data = await response.json();

            if (data.success) {
                const details = data.details;

                document.getElementById('modal-title').textContent = details.name;
                document.getElementById('modal-description').textContent = details.description;
                document.getElementById('modal-formula').textContent = details.formula;

                // Methodology
                const methodologyList = document.getElementById('modal-methodology');
                methodologyList.innerHTML = '';
                details.methodology.forEach(step => {
                    const li = document.createElement('li');
                    li.textContent = step;
                    methodologyList.appendChild(li);
                });

                // Strengths
                const strengthsList = document.getElementById('modal-strengths');
                strengthsList.innerHTML = '';
                details.strengths.forEach(strength => {
                    const li = document.createElement('li');
                    li.textContent = strength;
                    strengthsList.appendChild(li);
                });

                // Weaknesses
                const weaknessesList = document.getElementById('modal-weaknesses');
                weaknessesList.innerHTML = '';
                details.weaknesses.forEach(weakness => {
                    const li = document.createElement('li');
                    li.textContent = weakness;
                    weaknessesList.appendChild(li);
                });

                document.getElementById('analytic-modal').classList.remove('hidden');
            }
        } catch (error) {
            console.error('Error loading analytic details:', error);
        }
    }

    showCalculationDetails(prediction, homeTeam, awayTeam) {
        const details = prediction.calculation_details;
        if (!details) return;

        document.getElementById('calc-modal-title').textContent =
            `${prediction.analysis_name || 'Prediction'} Calculation`;

        // Formula
        document.getElementById('calc-formula').textContent = details.formula || 'N/A';

        // Home team calculation
        document.getElementById('calc-home-title').textContent = `${homeTeam} Calculation:`;
        document.getElementById('calc-home-calculation').textContent =
            details.home_calculation || JSON.stringify(prediction.home_team_stats, null, 2);

        // Away team calculation
        document.getElementById('calc-away-title').textContent = `${awayTeam} Calculation:`;
        document.getElementById('calc-away-calculation').textContent =
            details.away_calculation || JSON.stringify(prediction.away_team_stats, null, 2);

        // Final comparison
        document.getElementById('calc-final-comparison').textContent =
            details.final_comparison ||
            `Winner: ${prediction.predicted_winner} (${prediction.confidence}% confidence)`;

        // Extra info
        const extraInfo = document.getElementById('calc-extra-info');
        extraInfo.innerHTML = '';

        // Add any additional details fields
        Object.keys(details).forEach(key => {
            if (!['formula', 'home_calculation', 'away_calculation', 'final_comparison'].includes(key)) {
                const div = document.createElement('div');
                div.innerHTML = `<strong>${key.replace(/_/g, ' ')}:</strong> ${details[key]}`;
                extraInfo.appendChild(div);
            }
        });

        document.getElementById('calculation-modal').classList.remove('hidden');
    }

    showLoading(show) {
        const loading = document.getElementById('loading');
        if (show) {
            loading.classList.remove('hidden');
        } else {
            loading.classList.add('hidden');
        }
    }

    showError(message) {
        const error = document.getElementById('error');
        error.textContent = message;
        error.classList.remove('hidden');
    }

    hideError() {
        const error = document.getElementById('error');
        error.classList.add('hidden');
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    new FootballPredictionsApp();
});
