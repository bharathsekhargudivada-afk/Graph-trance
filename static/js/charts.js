let peakChart = null;
let contactChart = null;
let riskChart = null;
let currentRange = '24h';

function buildChart(canvasId, label, color) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: label,
                data: [],
                borderColor: color,
                backgroundColor: color + '33',
                tension: 0.3,
                pointRadius: 0,
            }],
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: true },
                tooltip: {
                    callbacks: {
                        title: (items) => items[0]?.label || '',
                    },
                },
            },
            scales: {
                x: {
                    ticks: { maxTicksLimit: 6, maxRotation: 0 },
                    title: { display: true, text: 'Time' },
                },
                y: {
                    title: { display: true, text: label },
                },
            },
        },
    });
}

function initCharts() {
    peakChart = buildChart('chart-peak', 'Peak Pressure', '#2166ac');
    contactChart = buildChart('chart-contact', 'Contact Area %', '#1a9850');
    riskChart = buildChart('chart-risk', 'Risk Score', '#d73027');
}

function updateChart(chart, labels, values) {
    if (!chart) return;
    chart.data.labels = labels;
    chart.data.datasets[0].data = values;
    chart.update();
}

async function loadCharts(patientId, range) {
    if (!patientId) return;
    currentRange = range || currentRange;
    try {
        const resp = await fetch(`/api/v1/patients/${patientId}/metrics/?range=${currentRange}`);
        const payload = await resp.json();
        const data = payload.data || [];
        const labels = data.map((d) => new Date(d.timestamp).toLocaleTimeString());
        updateChart(peakChart, labels, data.map((d) => d.peak_pressure));
        updateChart(contactChart, labels, data.map((d) => d.contact_area));
        updateChart(riskChart, labels, data.map((d) => d.risk_score));
    } catch (err) {
        console.error('Failed to load charts', err);
    }
}

function setupRangeButtons(patientId) {
    document.querySelectorAll('.range-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.range-btn').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            loadCharts(patientId, btn.dataset.range);
        });
    });
}

window.initCharts = initCharts;
window.loadCharts = loadCharts;
window.setupRangeButtons = setupRangeButtons;
