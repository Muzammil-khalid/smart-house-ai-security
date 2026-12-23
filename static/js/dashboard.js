document.addEventListener("DOMContentLoaded", () => {
    // Theme toggle. The actual theme was already applied by an inline
    // script in <head> (before first paint) — this just wires up the
    // button to flip it and remember the choice.
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        const syncToggleIcon = () => {
            const isLight = document.documentElement.getAttribute('data-theme') === 'light';
            themeToggle.innerText = isLight ? '☀️' : '🌙';
        };
        syncToggleIcon();

        themeToggle.addEventListener('click', () => {
            const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
            document.documentElement.setAttribute('data-theme', next);
            localStorage.setItem('smart-house-theme', next);
            syncToggleIcon();
        });
    }

    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatSend = document.getElementById('chat-send');
    const chatBox = document.getElementById('chat-box');

    // Small helper: swap a metric's state class + text in one place,
    // so every card follows the same color+weight convention
    // (state is never conveyed by color alone — see style.css).
    function setState(el, isAlert, alertText, okText, useWarn = false) {
        el.innerText = isAlert ? alertText : okText;
        el.classList.remove('state-ok', 'state-warn', 'state-danger', 'alert-active');
        if (isAlert) {
            el.classList.add(useWarn ? 'state-warn' : 'state-danger', 'alert-active');
        } else {
            el.classList.add('state-ok');
        }
    }

    async function fetchTelemetry() {
        try {
            const response = await fetch('/api/telemetry');
            const data = await response.json();

            document.getElementById('val-distance').innerText = data.distance >= 0 ? data.distance : '--';
            document.getElementById('raw-log-entry').innerText = data.raw_log;

            setState(document.getElementById('val-intruder'), data.intruder, 'DETECTED', 'CLEAR');

            const confirmEl = document.getElementById('val-intruder-confirm');
            if (data.intruder) {
                confirmEl.innerText = data.intruder_confirmed ? '📷 camera confirmed' : 'awaiting camera confirmation';
                confirmEl.style.color = data.intruder_confirmed ? 'var(--danger)' : 'var(--ink-2)';
            } else {
                confirmEl.innerText = '';
            }
            setState(document.getElementById('val-wire'), data.wire_cut, 'TAMPERED', 'INTACT');
            setState(document.getElementById('val-fire'), data.fire, 'FIRE ALERT', 'SAFE');
            setState(document.getElementById('val-rain'), data.rain, 'RAINING', 'DRY', /* useWarn */ true);

            // Graded (analog) wetness reading — older firmware won't send this,
            // so data.rain_analog stays null until the board is re-flashed.
            const rainAnalogEl = document.getElementById('val-rain-analog');
            rainAnalogEl.innerText = (data.rain_analog !== null && data.rain_analog !== undefined)
                ? `raw: ${data.rain_analog}`
                : '';

            const servoEl = document.getElementById('val-servo');
            servoEl.innerText = data.rain ? 'INSIDE' : 'OUTSIDE';
            servoEl.style.color = data.rain ? 'var(--warn)' : 'var(--accent)';

        } catch (err) {
            console.error("Telemetry fetch error:", err);
        }
    }

    fetchTelemetry();
    setInterval(fetchTelemetry, 1500);

    // Camera preview: polls the latest JPEG snapshot yolo_detector.py
    // writes to disk. Not true video — a few updates per second, which
    // is enough to see detection boxes track a moving person.
    const cameraImg = document.getElementById('camera-preview');
    const cameraPlaceholder = document.getElementById('camera-placeholder');
    const cameraStatus = document.getElementById('camera-status');
    let cameraHasLoadedOnce = false;
    let consecutiveCameraFailures = 0;

    function fetchCameraFrame() {
        const probe = new Image();
        probe.onload = () => {
            cameraImg.src = probe.src;
            cameraImg.style.display = 'block';
            cameraPlaceholder.style.display = 'none';
            cameraStatus.innerText = 'live';
            cameraStatus.className = 'camera-status state-ok';
            cameraHasLoadedOnce = true;
            consecutiveCameraFailures = 0;
        };
        probe.onerror = () => {
            consecutiveCameraFailures++;
            // Only flip to "offline" after a couple of misses — a single
            // dropped poll during vision script startup isn't worth
            // flickering the whole panel over.
            if (consecutiveCameraFailures >= 2) {
                cameraStatus.innerText = 'offline';
                cameraStatus.className = 'camera-status state-danger';
                if (!cameraHasLoadedOnce) {
                    cameraPlaceholder.style.display = 'flex';
                    cameraImg.style.display = 'none';
                }
            }
        };
        // Cache-busting query param — the browser would otherwise happily
        // keep showing the very first frame it ever fetched.
        probe.src = `/api/camera_frame?t=${Date.now()}`;
    }

    fetchCameraFrame();
    setInterval(fetchCameraFrame, 400);

    function addBubble(text, variant) {
        const bubble = document.createElement('div');
        bubble.className = `bubble bubble--${variant}`;
        bubble.innerText = text; // textContent-safe; no HTML injection
        chatBox.appendChild(bubble);
        chatBox.scrollTop = chatBox.scrollHeight;
        return bubble;
    }

    if (chatForm) {
        chatForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const message = chatInput.value.trim();
            if (!message) return;

            addBubble(message, 'user');
            chatInput.value = '';

            // Immediate status feedback while the request is in flight
            // (§1 response) — the button reflects state the instant the
            // action starts, not only once it resolves.
            chatSend.disabled = true;
            chatSend.innerText = '…';

            try {
                const res = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message })
                });
                const resData = await res.json();
                const leoText = resData.reply || resData.error || "No response.";
                addBubble(leoText, resData.reply ? 'assistant' : 'error');
            } catch (err) {
                addBubble('Backend communication error.', 'error');
            } finally {
                chatSend.disabled = false;
                chatSend.innerText = 'Send';
                chatInput.focus();
            }
        });
    }
});