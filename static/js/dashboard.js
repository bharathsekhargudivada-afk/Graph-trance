let sessionFrames = [];

async function loadSessionFrames(sessionId) {
    if (!sessionId) return;
    const resp = await fetch(`/api/v1/sessions/${sessionId}/frames/`);
    const data = await resp.json();
    sessionFrames = data.frames || [];

    const slider = document.getElementById('frame-slider');
    if (!slider || sessionFrames.length === 0) return;

    slider.min = 0;
    slider.max = sessionFrames.length - 1;
    slider.value = sessionFrames.length - 1;

    slider.oninput = () => {
        const idx = parseInt(slider.value, 10);
        selectFrame(idx);
    };

    selectFrame(sessionFrames.length - 1);
}

function selectFrame(index) {
    const frame = sessionFrames[index];
    if (!frame) return;

    const slider = document.getElementById('frame-slider');
    if (slider) slider.value = index;

    const timeEl = document.getElementById('frame-time');
    const indexEl = document.getElementById('frame-index-label');
    if (timeEl) timeEl.textContent = new Date(frame.timestamp).toLocaleString();
    if (indexEl) {
        indexEl.textContent = `Frame ${frame.frame_index}${frame.has_alert ? ' ⚠' : ''}`;
        indexEl.style.color = frame.has_alert ? '#d73027' : '';
    }

    if (window.loadHeatmap) window.loadHeatmap(frame.id);
    if (window.loadFrameMetrics) window.loadFrameMetrics(frame.id);
}

async function initDashboard() {
    const config = window.DASHBOARD_CONFIG;
    if (!config) return;

    if (window.initCharts) window.initCharts();
    if (window.setupRangeButtons) window.setupRangeButtons(config.patientId);
    if (window.loadCharts) window.loadCharts(config.patientId, '24h');

    const sessionSelect = document.getElementById('session-select');
    if (sessionSelect) {
        sessionSelect.addEventListener('change', () => loadSessionFrames(sessionSelect.value));
        if (config.initialSessionId) {
            await loadSessionFrames(config.initialSessionId);
        }
    } else if (config.initialFrameId && window.loadHeatmap) {
        window.loadHeatmap(config.initialFrameId);
        window.loadFrameMetrics(config.initialFrameId);
    }

    if (window.initComments) window.initComments(config);
}

document.addEventListener('DOMContentLoaded', initDashboard);
