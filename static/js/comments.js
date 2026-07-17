function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (match) return decodeURIComponent(match[1]);
    return window.DASHBOARD_CONFIG?.csrfToken || '';
}

async function loadComments() {
    const list = document.getElementById('comments-list');
    if (!list) return;
    try {
        const resp = await fetch('/api/v1/comments/');
        const data = await resp.json();
        const comments = data.results || data;
        if (!comments.length) {
            list.innerHTML = '<p class="text-muted small">No comments yet.</p>';
            return;
        }
        list.innerHTML = comments.map((c) => `
            <div class="border-bottom py-2">
                <small class="text-muted">Frame ${c.frame_index} — ${new Date(c.frame_timestamp).toLocaleString()}</small>
                <p class="mb-1">${escapeHtml(c.text)}</p>
                ${(c.replies || []).map((r) => `
                    <div class="ms-3 small text-muted"><i class="bi bi-reply"></i> ${escapeHtml(r.clinician_name || r.clinician)}: ${escapeHtml(r.text)}</div>
                `).join('')}
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = '<p class="text-muted small">Could not load comments.</p>';
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function submitComment(frameId, text) {
    const resp = await fetch('/api/v1/comments/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({ frame_id: frameId, text }),
    });
    return resp.ok;
}

function initComments(config) {
    const form = document.getElementById('comment-form');
    if (form && config.role === 'patient') {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const text = document.getElementById('comment-text').value.trim();
            const frameId = window.getCurrentFrameId?.();
            if (!text || !frameId) return;
            const ok = await submitComment(frameId, text);
            if (ok) {
                document.getElementById('comment-text').value = '';
                loadComments();
            }
        });
        loadComments();
    }

    document.querySelectorAll('.reply-form').forEach((form) => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const commentId = form.dataset.commentId;
            const input = form.querySelector('.reply-input');
            const text = input.value.trim();
            if (!text) return;
            await fetch(`/api/v1/comments/${commentId}/replies/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: JSON.stringify({ text }),
            });
            input.value = '';
            location.reload();
        });
    });
}

window.initComments = initComments;
