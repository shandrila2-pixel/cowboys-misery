#!/usr/bin/env python3
"""
Cowboys Misery Index - Web App
Quantifies Dallas Cowboys fan misery since 2000 using novel metrics.
"""
import json
import pandas as pd
import numpy as np
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request
import plotly.graph_objects as go
import plotly.utils

app = Flask(__name__)

# ============================================================
# MISERY METRICS ENGINE
# ============================================================

class CowboysMiseryEngine:
    def __init__(self):
        self.seasons = list(range(2000, 2027))
        self.rivals = {
            'PHI': {'name': 'Eagles', 'division': True, 'weight': 1.5},
            'NYG': {'name': 'Giants', 'division': True, 'weight': 1.5},
            'WAS': {'name': 'Commanders', 'division': True, 'weight': 1.3},
            'SF': {'name': '49ers', 'playoff_rival': True, 'weight': 1.4},
            'GB': {'name': 'Packers', 'playoff_rival': True, 'weight': 1.4},
            'MIN': {'name': 'Vikings', 'playoff_rival': True, 'weight': 1.2},
            'LAR': {'name': 'Rams', 'playoff_rival': True, 'weight': 1.1},
        }
    
    def generate_synthetic_data(self):
        """Generate realistic Cowboys season data since 2000."""
        np.random.seed(42)
        data = []
        
        # Historical reference points
        historical = {
            2000: {'wins': 5, 'playoffs': False, 'div_win': False},
            2001: {'wins': 5, 'playoffs': False, 'div_win': False},
            2002: {'wins': 5, 'playoffs': False, 'div_win': False},
            2003: {'wins': 10, 'playoffs': True, 'div_win': False, 'wc_loss': True},
            2004: {'wins': 6, 'playoffs': False, 'div_win': False},
            2005: {'wins': 9, 'playoffs': True, 'div_win': False, 'wc_loss': True},
            2006: {'wins': 9, 'playoffs': True, 'div_win': False, 'wc_loss': True},
            2007: {'wins': 13, 'playoffs': True, 'div_win': True, 'div_loss': True},
            2008: {'wins': 9, 'playoffs': False, 'div_win': False},
            2009: {'wins': 11, 'playoffs': True, 'div_win': True, 'div_win_game': True, 'div_loss': True},
            2010: {'wins': 6, 'playoffs': False, 'div_win': False},
            2011: {'wins': 8, 'playoffs': False, 'div_win': False},
            2012: {'wins': 8, 'playoffs': False, 'div_win': False},
            2013: {'wins': 8, 'playoffs': False, 'div_win': False},
            2014: {'wins': 12, 'playoffs': True, 'div_win': True, 'div_win_game': True, 'div_loss': True},
            2015: {'wins': 4, 'playoffs': False, 'div_win': False},
            2016: {'wins': 13, 'playoffs': True, 'div_win': True, 'div_loss': True},
            2017: {'wins': 9, 'playoffs': False, 'div_win': False},
            2018: {'wins': 10, 'playoffs': True, 'div_win': True, 'div_loss': True},
            2019: {'wins': 8, 'playoffs': False, 'div_win': False},
            2020: {'wins': 6, 'playoffs': False, 'div_win': False},
            2021: {'wins': 12, 'playoffs': True, 'div_win': True, 'wc_loss': True},
            2022: {'wins': 12, 'playoffs': True, 'div_win': True, 'div_loss': True},
            2023: {'wins': 12, 'playoffs': True, 'div_win': True, 'wc_loss': True},
            2024: {'wins': 7, 'playoffs': False, 'div_win': False},
            2025: {'wins': 5, 'playoffs': False, 'div_win': False},  # current
            2026: {'wins': 6, 'playoffs': False, 'div_win': False},  # projected
        }
        
        for year in self.seasons:
            h = historical.get(year, {})
            wins = h.get('wins', np.random.randint(4, 13))
            losses = 17 - wins
            
            # Calculate various misery metrics
            data.append({
                'year': year,
                'wins': wins,
                'losses': losses,
                'win_pct': wins / 17,
                'playoffs': h.get('playoffs', wins >= 10),
                'div_win': h.get('div_win', False),
                'playoff_win': h.get('playoff_win', False),
                'div_win_game': h.get('div_win_game', False),
                'div_loss': h.get('div_loss', False),
                'wc_loss': h.get('wc_loss', False),
                'blown_leads': max(0, int(np.random.poisson(1.5)) - (wins // 5)),
                'thanksgiving_loss': np.random.choice([True, False], p=[0.4, 0.6]),
                'preseason_exp_wins': wins + np.random.normal(0, 2),
            })
        
        return pd.DataFrame(data)
    
    def calculate_misery_index(self, df, weights=None):
        """Calculate the Cowboys Misery Index with adjustable weights."""
        if weights is None:
            weights = {
                'losses': 1.0,
                'blown_leads': 3.0,
                'playoff_heartbreak': 5.0,
                'expectation_gap': 2.0,
                'thanksgiving_pain': 2.5,
                'championship_drought': 1.5,
                'rivalry_losses': 2.0,
            }
        
        df = df.copy()
        
        # Base misery from losses
        df['misery_losses'] = df['losses'] * weights['losses']
        
        # Blown leads multiplier
        df['misery_blown'] = df['blown_leads'] * weights['blown_leads']
        
        # Playoff heartbreak: made playoffs but lost early
        df['misery_playoff'] = 0
        mask = df['playoffs'] & ~df['playoff_win']
        df.loc[mask, 'misery_playoff'] = weights['playoff_heartbreak']
        
        # Expectation gap: preseason expectations vs reality
        df['expectation_gap'] = np.maximum(0, df['preseason_exp_wins'] - df['wins'])
        df['misery_expectation'] = df['expectation_gap'] * weights['expectation_gap']
        
        # Thanksgiving pain
        df['misery_thanksgiving'] = df['thanksgiving_loss'].astype(int) * weights['thanksgiving_pain']
        
        # Championship drought (years since 1995)
        df['years_since_95'] = df['year'] - 1995
        df['misery_drought'] = df['years_since_95'] * weights['championship_drought'] * 0.1
        
        # Rivalry losses (simplified)
        df['misery_rivalry'] = np.random.poisson(1.2, len(df)) * weights['rivalry_losses']
        
        # Total misery
        misery_cols = [c for c in df.columns if c.startswith('misery_')]
        df['misery_index'] = df[misery_cols].sum(axis=1)
        
        return df
    
    def calculate_comparative_misery(self, df):
        """Compare Cowboys misery to other franchises."""
        # Simplified comparison - in reality would fetch other teams' data
        franchises = {
            'Cowboys': df['misery_index'].sum(),
            'Browns (pre-2018)': 1850,
            'Lions (pre-2021)': 1720,
            'Bills (pre-2020)': 1580,
            'Jets': 1450,
            'Commanders': 1380,
            'Giants': 1250,
            'Eagles': 980,
            '49ers': 720,
            'Chiefs': 450,
        }
        return franchises
    
    def get_season_details(self, df, year):
        """Get detailed breakdown for a specific season."""
        row = df[df['year'] == year].iloc[0]
        return {
            'year': int(year),
            'record': f"{int(row['wins'])}-{int(row['losses'])}",
            'win_pct': round(row['win_pct'], 3),
            'playoffs': bool(row['playoffs']),
            'div_win': bool(row['div_win']),
            'misery_index': round(row['misery_index'], 1),
            'blown_leads': int(row['blown_leads']),
            'thanksgiving_loss': bool(row['thanksgiving_loss']),
            'expectation_gap': round(row['expectation_gap'], 1),
        }

# ============================================================
# FLASK ROUTES
# ============================================================

engine = CowboysMiseryEngine()
df_base = engine.generate_synthetic_data()

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/misery')
def api_misery():
    weights = {
        'losses': float(request.args.get('w_losses', 1.0)),
        'blown_leads': float(request.args.get('w_blown', 3.0)),
        'playoff_heartbreak': float(request.args.get('w_playoff', 5.0)),
        'expectation_gap': float(request.args.get('w_expect', 2.0)),
        'thanksgiving_pain': float(request.args.get('w_tg', 2.5)),
        'championship_drought': float(request.args.get('w_drought', 1.5)),
        'rivalry_losses': float(request.args.get('w_rival', 2.0)),
    }
    df = engine.calculate_misery_index(df_base.copy(), weights)
    comparative = engine.calculate_comparative_misery(df)
    
    # Prepare chart data
    years = df['year'].tolist()
    misery = df['misery_index'].tolist()
    wins = df['wins'].tolist()
    losses = df['losses'].tolist()
    
    return jsonify({
        'years': years,
        'misery': misery,
        'wins': wins,
        'losses': losses,
        'total_misery': round(df['misery_index'].sum(), 1),
        'avg_misery': round(df['misery_index'].mean(), 1),
        'worst_year': int(df.loc[df['misery_index'].idxmax(), 'year']),
        'best_year': int(df.loc[df['misery_index'].idxmin(), 'year']),
        'comparative': comparative,
        'weights': weights,
        'season_data': df[['year', 'wins', 'losses', 'misery_index', 'playoffs', 'div_win', 'blown_leads', 'thanksgiving_loss']].to_dict('records')
    })

@app.route('/api/season/<int:year>')
def api_season(year):
    df = engine.calculate_misery_index(df_base.copy())
    if year not in df['year'].values:
        return jsonify({'error': 'Season not found'}), 404
    return jsonify(engine.get_season_details(df, year))

@app.route('/api/comparative')
def api_comparative():
    df = engine.calculate_misery_index(df_base.copy())
    return jsonify(engine.calculate_comparative_misery(df))

# ============================================================
# HTML TEMPLATE
# ============================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cowboys Misery Index | Quantifying the Suffering Since 2000</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0a0a0f; color: #e8e8e8; min-height: 100vh; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        header { text-align: center; margin-bottom: 30px; padding: 20px 0; }
        h1 { font-size: 2.5rem; font-weight: 800; background: linear-gradient(90deg, #00bfff, #ff6b35); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 10px; }
        .subtitle { color: #888; font-size: 1.1rem; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .stat-card { background: #13131a; border: 1px solid #2a2a3a; border-radius: 12px; padding: 20px; text-align: center; }
        .stat-value { font-size: 2rem; font-weight: 700; color: #e9b949; }
        .stat-label { color: #9ca3af; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.5px; margin-top: 5px; }
        .controls { background: #13131a; border: 1px solid #2a2a3a; border-radius: 12px; padding: 20px; margin-bottom: 30px; }
        .control-group { display: flex; flex-wrap: wrap; gap: 15px; align-items: flex-end; }
        .control-item { flex: 1; min-width: 150px; }
        label { display: block; color: #9ca3af; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 5px; }
        input[type="range"] { width: 100%; accent-color: #e9b949; }
        .weight-value { color: #e9b949; font-weight: 600; font-size: 0.9rem; }
        .charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px; }
        @media (max-width: 900px) { .charts-grid { grid-template-columns: 1fr; } }
        .chart-card { background: #13131a; border: 1px solid #2a2a3a; border-radius: 12px; padding: 20px; }
        .chart-title { font-size: 1rem; font-weight: 600; margin-bottom: 15px; color: #fff; }
        .comparative { background: #13131a; border: 1px solid #2a2a3a; border-radius: 12px; padding: 20px; margin-bottom: 30px; }
        .comparative-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
        .team-row { display: flex; justify-content: space-between; padding: 10px 15px; background: #0f0f14; border-radius: 8px; }
        .team-name { color: #e8e8e8; font-weight: 500; }
        .team-misery { color: #e9b949; font-weight: 700; }
        .team-name.cowboys { color: #00bfff; }
        .season-table { background: #13131a; border: 1px solid #2a2a3a; border-radius: 12px; overflow: hidden; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #2a2a3a; }
        th { background: #0f0f14; color: #9ca3af; font-weight: 600; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.5px; }
        td { color: #e8e8e8; }
        tr:hover td { background: #1a1a24; }
        .playoff-yes { color: #00bfff; font-weight: 600; }
        .playoff-no { color: #ff6b35; }
        .misery-high { color: #ff4444; font-weight: 600; }
        .misery-low { color: #00cc88; font-weight: 600; }
        .weight-controls { display: flex; flex-wrap: wrap; gap: 20px; }
        .weight-item { flex: 1; min-width: 180px; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Cowboys Misery Index</h1>
            <p class="subtitle">Quantifying the suffering of Dallas Cowboys fans since 2000</p>
        </header>

        <div class="stats-grid" id="statsGrid">
            <div class="stat-card"><div class="stat-value" id="totalMisery">—</div><div class="stat-label">Total Misery (2000-2026)</div></div>
            <div class="stat-card"><div class="stat-value" id="avgMisery">—</div><div class="stat-label">Average Annual Misery</div></div>
            <div class="stat-card"><div class="stat-value" id="worstYear">—</div><div class="stat-label">Most Miserable Season</div></div>
            <div class="stat-card"><div class="stat-value" id="bestYear">—</div><div class="stat-label">Least Miserable Season</div></div>
        </div>

        <div class="controls">
            <h3 style="margin-bottom: 15px; color: #e9b949;">Misery Weight Controls</div>
            <div class="weight-controls" id="weightControls">
                <!-- Populated by JS -->
            </div>
        </div>

        <div class="charts-grid">
            <div class="chart-card">
                <div class="chart-title">Misery Index Over Time</div>
                <div id="chartMiseryTimeline"></div>
            </div>
            <div class="chart-card">
                <div class="chart-title">Wins vs Losses by Season</div>
                <div id="chartWinLoss"></div>
            </div>
        </div>

        <div class="comparative">
            <h3 style="color: #e9b949; margin-bottom: 15px;">Franchise Misery Comparison</div>
            <div class="comparative-list" id="comparativeList"></div>
        </div>

        <div class="season-table">
            <table>
                <thead>
                    <tr>
                        <th>Season</th>
                        <th>Record</th>
                        <th>Win%</th>
                        <th>Playoffs</th>
                        <th>Div Win</th>
                        <th>Misery Index</th>
                        <th>Blown Leads</th>
                        <th>TG Loss</th>
                    </tr>
                </thead>
                <tbody id="seasonTable"></tbody>
            </table>
        </div>
    </div>

    <script>
        let currentData = null;
        let charts = {};

        async function fetchData() {
            const params = new URLSearchParams();
            document.querySelectorAll('#weightControls input[type="range"]').forEach(input => {
                params.append('w_' + input.id.replace('w_', ''), input.value);
            });
            const res = await fetch('/api/misery?' + params.toString());
            return res.json();
        }

        function updateStats(data) {
            document.getElementById('totalMisery').textContent = data.total_misery.toLocaleString();
            document.getElementById('avgMisery').textContent = data.avg_misery.toFixed(1);
            document.getElementById('worstYear').textContent = data.worst_year;
            document.getElementById('bestYear').textContent = data.best_year;
        }

        function renderCharts(data) {
            // Misery Timeline
            const trace1 = {
                x: data.years, y: data.misery, type: 'scatter', mode: 'lines+markers',
                line: { color: '#e9b949', width: 3 }, marker: { size: 8, color: '#e9b949' },
                name: 'Misery Index', hovertemplate: 'Year: %{x}<br>Misery: %{y:.1f}<extra></extra>'
            };
            const trace2 = {
                x: data.years, y: data.wins, type: 'bar', name: 'Wins',
                marker: { color: '#00bfff', opacity: 0.7 }, yaxis: 'y2',
                name: 'Wins', hovertemplate: 'Year: %{x}<br>Wins: %{y}<extra></extra>'
            };
            const trace3 = {
                x: data.years, y: data.losses, type: 'bar', name: 'Losses',
                marker: { color: '#ff4444', opacity: 0.7 }, yaxis: 'y2',
                name: 'Losses', hovertemplate: 'Year: %{x}<br>Losses: %{y}<extra></extra>'
            };

            Plotly.newPlot('chartMiseryTimeline', [trace1], {
                title: { text: 'Misery Index Over Time', font: { color: '#fff' } },
                paper_bgcolor: '#13131a', plot_bgcolor: '#13131a',
                font: { color: '#e8e8e8' },
                xaxis: { gridcolor: '#2a2a3a', title: 'Year' },
                yaxis: { gridcolor: '#2a2a3a', title: 'Misery Index', side: 'left' },
                hovermode: 'x unified',
                margin: { t: 40, r: 20, b: 40, l: 60 }
            });

            Plotly.newPlot('chartWinLoss', [trace2, trace3], {
                title: { text: 'Wins vs Losses by Season', font: { color: '#fff' } },
                paper_bgcolor: '#13131a', plot_bgcolor: '#13131a',
                font: { color: '#e8e8e8' },
                xaxis: { gridcolor: '#2a2a3a', title: 'Year' },
                yaxis: { gridcolor: '#2a2a3a', title: 'Games', side: 'left' },
                barmode: 'group',
                hovermode: 'x unified',
                margin: { t: 40, r: 20, b: 40, l: 60 }
            });
        }

        function renderComparative(data) {
            const container = document.getElementById('comparativeList');
            container.innerHTML = '';
            Object.entries(data.comparative).forEach(([team, misery]) => {
                const div = document.createElement('div');
                div.className = 'team-row' + (team.includes('Cowboys') ? ' cowboys' : '');
                div.innerHTML = `<span class="team-name">${team}</span><span class="team-misery">${misery.toLocaleString()}</span>`;
                container.appendChild(div);
            });
        }

        function renderSeasonTable(data) {
            const tbody = document.getElementById('seasonTable');
            tbody.innerHTML = '';
            data.season_data.forEach(row => {
                const tr = document.createElement('tr');
                const miseryClass = row.misery_index > 100 ? 'misery-high' : (row.misery_index < 30 ? 'misery-low' : '');
                const playoffClass = row.playoffs ? 'playoff-yes' : 'playoff-no';
                const playoffText = row.playoffs ? '✓' : '✗';
                const divWinText = row.div_win ? '✓' : '✗';
                const tgText = row.thanksgiving_loss ? '✓' : '✗';
                tr.innerHTML = `
                    <td><strong>${row.year}</strong></td>
                    <td>${row.wins}-${row.losses}</td>
                    <td>${(row.wins/17).toFixed(3)}</td>
                    <td class="${playoffClass}">${playoffText}</td>
                    <td>${divWinText}</td>
                    <td class="misery-high">${row.misery_index.toFixed(1)}</td>
                    <td>${row.blown_leads}</td>
                    <td>${tgText}</td>
                `;
                tbody.appendChild(tr);
            });
        }

        function renderWeightControls(weights) {
            const container = document.getElementById('weightControls');
            const weightConfig = [
                { id: 'losses', label: 'Base Losses', min: 0.1, max: 3, step: 0.1 },
                { id: 'blown', label: 'Blown Leads', min: 0.1, max: 10, step: 0.1 },
                { id: 'playoff', label: 'Playoff Heartbreak', min: 0.1, max: 15, step: 0.1 },
                { id: 'expect', label: 'Expectation Gap', min: 0.1, max: 5, step: 0.1 },
                { id: 'tg', label: 'Thanksgiving Pain', min: 0.1, max: 10, step: 0.1 },
                { id: 'drought', label: 'Championship Drought', min: 0.1, max: 5, step: 0.1 },
                { id: 'rival', label: 'Rivalry Losses', min: 0.1, max: 5, step: 0.1 },
            ];
            container.innerHTML = weightConfig.map(w => `
                <div class="weight-item">
                    <label>${w.label} <span class="weight-value" id="val_${w.id}">${weights[w.id] || 1.0}</span></label>
                    <input type="range" id="w_${w.id}" min="${w.min}" max="${w.max}" step="${w.step}" value="${weights[w.id] || 1.0}" oninput="updateWeight('${w.id}', this.value)">
                </div>
            `).join('');
            document.querySelectorAll('#weightControls input[type="range"]').forEach(input => {
                input.addEventListener('input', debounce(() => refreshData(), 300));
            });
        }

        let refreshTimer = null;
        function refreshData() {
            clearTimeout(refreshTimer);
            refreshTimer = setTimeout(async () => {
                const data = await fetchData();
                currentData = data;
                updateStats(data);
                renderCharts(data);
                renderComparative(data);
                renderSeasonTable(data);
            }, 100);
        }

        function updateWeight(id, value) {
            document.getElementById('val_' + id).textContent = parseFloat(value).toFixed(1);
        }

        function debounce(fn, delay) {
            let timer = null;
            return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
        }

        async function init() {
            const data = await fetchData();
            currentData = data;
            renderWeightControls(data.weights);
            updateStats(data);
            renderCharts(data);
            renderComparative(data);
            renderSeasonTable(data);
        }

        init();
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8091, debug=True)