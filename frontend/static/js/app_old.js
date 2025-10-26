/**
 * Football Predictions Frontend Application
 * Handles data fetching, display, and D3.js visualizations
 */

class FootballPredictionsApp {
    constructor() {
        this.currentLeague = 'nfl';
        this.matchupsData = null;
        this.apiBase = '';  // Same origin
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadData();
    }

    setupEventListeners() {
        // Tab switching
        document.querySelectorAll('.tab-button').forEach(button => {
            button.addEventListener('click', (e) => {
                const league = e.target.dataset.league;
                this.switchLeague(league);
            });
        });

        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.loadData();
        });
    }

    switchLeague(league) {
        this.currentLeague = league;

        // Update tab styles
        document.querySelectorAll('.tab-button').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-league="${league}"]`).classList.add('active');

        // Load data for selected league
        this.loadData();
    }

    async loadData() {
        if (this.currentLeague === 'ncaaf') {
            this.showError('NCAAF predictions coming soon!');
            return;
        }

        this.showLoading(true);
        this.hideError();

        try {
            const response = await fetch(`${this.apiBase}/api/nfl/matchups`);
            const data = await response.json();

            if (data.success) {
                this.matchupsData = data;
                this.displayData(data);
                this.updateAnalyticsInfo(data.analytics_info);
                this.createConfidenceVisualization(data.matchups);
            } else {
                this.showError(data.error || 'Failed to load data');
            }
        } catch (error) {
            console.error('Error loading data:', error);
            this.showError('Failed to connect to server. Please try again.');
        } finally {
            this.showLoading(false);
        }
    }

    displayData(data) {
        // Update season and week info
        document.getElementById('season-value').textContent = data.season;
        document.getElementById('week-value').textContent = data.week;

        // Populate matchups table
        const tbody = document.getElementById('matchups-body');
        tbody.innerHTML = '';

        data.matchups.forEach(matchup => {
            const row = this.createMatchupRow(matchup);
            tbody.appendChild(row);
        });
    }

    createMatchupRow(matchup) {
        const row = document.createElement('tr');

        // Format date and time
        const gameDate = new Date(matchup.gameday);
        const dateStr = gameDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        const timeStr = matchup.gametime || 'TBD';

        row.innerHTML = `
            <td>${matchup.week}</td>
            <td>${dateStr} ${timeStr}</td>
            <td class="team-name">${matchup.away_team}</td>
            <td class="team-name">${matchup.home_team}</td>
            <td>${this.formatFavorite(matchup.betting)}</td>
            <td>${this.formatSpread(matchup.betting.spread)}</td>
            <td>${this.formatOverUnder(matchup.betting.over_under)}</td>
            <td>${this.formatPrediction(matchup.analytics.simple_greedy)}</td>
            <td>${this.formatPrediction(matchup.analytics.comparative)}</td>
            <td>${this.formatPrediction(matchup.analytics.line_quality)}</td>
            <td class="consensus-col">${this.formatConsensus(matchup.consensus)}</td>
        `;

        return row;
    }

    formatFavorite(betting) {
        if (!betting.favorite) return '-';
        return `<span class="favorite-indicator">${betting.favorite}</span>`;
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

    formatPrediction(prediction) {
        if (!prediction) return '-';

        const confidencePercent = Math.min(100, Math.max(0, prediction.confidence));

        return `
            <div class="prediction-cell">
                <span class="predicted-team">${prediction.predicted_winner}</span>
                <span class="confidence">${confidencePercent.toFixed(1)}% confidence</span>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${confidencePercent}%"></div>
                </div>
            </div>
        `;
    }

    formatConsensus(consensus) {
        if (!consensus) return '-';

        const confidencePercent = Math.min(100, Math.max(0, consensus.confidence));

        return `
            <div class="prediction-cell">
                <span class="predicted-team">${consensus.predicted_winner}</span>
                <span class="confidence">${confidencePercent.toFixed(1)}% confidence</span>
                <div style="font-size: 0.75rem; color: #6b7280; margin-top: 4px;">
                    ${consensus.agreement}
                </div>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${confidencePercent}%"></div>
                </div>
            </div>
        `;
    }

    updateAnalyticsInfo(analyticsInfo) {
        if (!analyticsInfo) return;

        // Update Analytics #1
        document.getElementById('analytic-1-name').textContent =
            analyticsInfo.analytics_1?.name || 'Analytics #1';
        document.getElementById('analytic-1-desc').textContent =
            analyticsInfo.analytics_1?.description || '';

        // Update Analytics #2
        document.getElementById('analytic-2-name').textContent =
            analyticsInfo.analytics_2?.name || 'Analytics #2';
        document.getElementById('analytic-2-desc').textContent =
            analyticsInfo.analytics_2?.description || '';

        // Update Analytics #3
        document.getElementById('analytic-3-name').textContent =
            analyticsInfo.analytics_3?.name || 'Analytics #3';
        document.getElementById('analytic-3-desc').textContent =
            analyticsInfo.analytics_3?.description || '';
    }

    createConfidenceVisualization(matchups) {
        // Clear previous visualization
        d3.select('#confidence-chart').selectAll('*').remove();

        if (!matchups || matchups.length === 0) return;

        // Prepare data for visualization
        const vizData = matchups.map(m => ({
            game: `${m.away_team} @ ${m.home_team}`,
            simple: m.analytics.simple_greedy?.confidence || 0,
            comparative: m.analytics.comparative?.confidence || 0,
            lineQuality: m.analytics.line_quality?.confidence || 0,
            consensus: m.consensus?.confidence || 0
        }));

        // Set up dimensions
        const margin = {top: 20, right: 120, bottom: 80, left: 100};
        const containerWidth = document.getElementById('confidence-chart').offsetWidth;
        const width = containerWidth - margin.left - margin.right;
        const height = 400 - margin.top - margin.bottom;

        // Create SVG
        const svg = d3.select('#confidence-chart')
            .append('svg')
            .attr('width', width + margin.left + margin.right)
            .attr('height', height + margin.top + margin.bottom)
            .append('g')
            .attr('transform', `translate(${margin.left},${margin.top})`);

        // Set up scales
        const x = d3.scaleBand()
            .domain(vizData.map(d => d.game))
            .range([0, width])
            .padding(0.3);

        const y = d3.scaleLinear()
            .domain([0, 100])
            .range([height, 0]);

        // Color scale for analytics
        const color = d3.scaleOrdinal()
            .domain(['simple', 'comparative', 'lineQuality', 'consensus'])
            .range(['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6']);

        // Add axes
        svg.append('g')
            .attr('transform', `translate(0,${height})`)
            .call(d3.axisBottom(x))
            .selectAll('text')
            .attr('transform', 'rotate(-45)')
            .style('text-anchor', 'end')
            .attr('dx', '-.8em')
            .attr('dy', '.15em');

        svg.append('g')
            .call(d3.axisLeft(y).ticks(10).tickFormat(d => d + '%'));

        // Add Y axis label
        svg.append('text')
            .attr('transform', 'rotate(-90)')
            .attr('y', 0 - margin.left + 20)
            .attr('x', 0 - (height / 2))
            .attr('dy', '1em')
            .style('text-anchor', 'middle')
            .text('Confidence (%)');

        // Create groups for each game
        const gameGroups = svg.selectAll('.game-group')
            .data(vizData)
            .enter()
            .append('g')
            .attr('class', 'game-group')
            .attr('transform', d => `translate(${x(d.game)},0)`);

        // Bar width for grouped bars
        const barWidth = x.bandwidth() / 4;

        // Add bars for each analytic
        ['simple', 'comparative', 'lineQuality', 'consensus'].forEach((analytic, i) => {
            gameGroups.append('rect')
                .attr('x', i * barWidth)
                .attr('y', d => y(d[analytic]))
                .attr('width', barWidth - 2)
                .attr('height', d => height - y(d[analytic]))
                .attr('fill', color(analytic))
                .attr('opacity', 0.8)
                .on('mouseover', function(event, d) {
                    d3.select(this).attr('opacity', 1);
                    showTooltip(event, d, analytic);
                })
                .on('mouseout', function() {
                    d3.select(this).attr('opacity', 0.8);
                    hideTooltip();
                });
        });

        // Add legend
        const legend = svg.append('g')
            .attr('transform', `translate(${width + 10}, 0)`);

        const legendData = [
            {label: 'Simple Greedy', key: 'simple'},
            {label: 'Comparative (Elo/EPA)', key: 'comparative'},
            {label: 'Line Quality', key: 'lineQuality'},
            {label: 'Consensus', key: 'consensus'}
        ];

        legendData.forEach((item, i) => {
            const legendRow = legend.append('g')
                .attr('transform', `translate(0, ${i * 25})`);

            legendRow.append('rect')
                .attr('width', 15)
                .attr('height', 15)
                .attr('fill', color(item.key));

            legendRow.append('text')
                .attr('x', 20)
                .attr('y', 12)
                .style('font-size', '12px')
                .text(item.label);
        });

        // Tooltip functions
        function showTooltip(event, d, analytic) {
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('position', 'absolute')
                .style('background-color', 'white')
                .style('border', '1px solid #ccc')
                .style('padding', '10px')
                .style('border-radius', '4px')
                .style('pointer-events', 'none')
                .style('box-shadow', '0 2px 4px rgba(0,0,0,0.1)');

            const analyticNames = {
                simple: 'Simple Greedy',
                comparative: 'Comparative (Elo/EPA)',
                lineQuality: 'Line Quality',
                consensus: 'Consensus'
            };

            tooltip.html(`
                <strong>${d.game}</strong><br/>
                ${analyticNames[analytic]}: ${d[analytic].toFixed(1)}%
            `)
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 28) + 'px');
        }

        function hideTooltip() {
            d3.selectAll('.tooltip').remove();
        }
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

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new FootballPredictionsApp();
});
