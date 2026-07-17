let currentFrameId = null;

async function loadHeatmap(frameId) {
    if (!frameId) return;
    currentFrameId = frameId;
    const container = document.getElementById('heatmap-container');
    container.innerHTML = '<div class="text-center py-5 text-muted">Loading heatmap...</div>';

    try {
        const resp = await fetch(`/api/v1/frames/${frameId}/heatmap/`);
        const data = await resp.json();
        const plotData = JSON.parse(data.plotly_json);
        Plotly.newPlot('heatmap-container', plotData.data, plotData.layout, { responsive: true });
    } catch (err) {
        container.innerHTML = '<div class="alert alert-warning">Failed to load heatmap.</div>';
    }
}

async function loadFrameMetrics(frameId) {
    if (!frameId) return;
    try {
        const resp = await fetch(`/api/v1/frames/${frameId}/`);
        const data = await resp.json();
        const m = data.metrics;
        document.getElementById('metric-peak').textContent = m.peak_pressure.toFixed(0);
        document.getElementById('metric-contact').textContent = m.contact_area.toFixed(1) + '%';
        document.getElementById('metric-risk').textContent = m.risk_score.toFixed(1);
        const trendEl = document.getElementById('trend-warning');
        if (trendEl) {
            trendEl.style.display = m.trend_warning ? 'block' : 'none';
        }
    } catch (err) {
        console.error('Failed to load metrics', err);
    }
}

window.loadHeatmap = loadHeatmap;
window.loadFrameMetrics = loadFrameMetrics;
window.getCurrentFrameId = () => currentFrameId;
