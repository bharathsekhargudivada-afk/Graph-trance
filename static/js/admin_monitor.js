document.addEventListener('DOMContentLoaded', () => {
    const patientEl = document.getElementById('patient-stats-data');
    const sessionsEl = document.getElementById('sessions-date-data');
    if (!patientEl || !sessionsEl) return;

    const patientStats = JSON.parse(patientEl.textContent);
    const sessionsByDate = JSON.parse(sessionsEl.textContent);

    const frameCtx = document.getElementById('chart-patient-frames');
    if (frameCtx && patientStats.length) {
        new Chart(frameCtx, {
            type: 'bar',
            data: {
                labels: patientStats.map((p) => p.username),
                datasets: [{
                    label: 'Frames',
                    data: patientStats.map((p) => p.frame_count),
                    backgroundColor: '#0d5c8c',
                    borderRadius: 6,
                }, {
                    label: 'Alerts',
                    data: patientStats.map((p) => p.alert_count),
                    backgroundColor: '#d73027',
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom' } },
                scales: {
                    y: { beginAtZero: true, grid: { color: '#e2e8f0' } },
                    x: { grid: { display: false } },
                },
            },
        });
    }

    const dateCtx = document.getElementById('chart-sessions-date');
    if (dateCtx && sessionsByDate.length) {
        new Chart(dateCtx, {
            type: 'line',
            data: {
                labels: sessionsByDate.map((s) => s.date),
                datasets: [{
                    label: 'Frames recorded',
                    data: sessionsByDate.map((s) => s.frames),
                    borderColor: '#00a896',
                    backgroundColor: 'rgba(0,168,150,0.15)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 4,
                }],
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: { beginAtZero: true, grid: { color: '#e2e8f0' } },
                    x: { grid: { display: false } },
                },
            },
        });
    }
});
