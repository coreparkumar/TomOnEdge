/* Orbis-Edge Lite - Offline-safe EV Navigation Frontend (no external CDN calls) */

(function () {
    const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '';

    document.addEventListener('DOMContentLoaded', () => {
        const routeStatus = document.getElementById('routeStatus');
        const routeNodes = document.getElementById('routeNodes');
        const routeDistance = document.getElementById('routeDistance');
        const routeEnergy = document.getElementById('routeEnergy');
        const reservePct = document.getElementById('reservePct');
        const dataAge = document.getElementById('dataAge');
        const routeReason = document.getElementById('routeReason');
        const routePolyline = document.getElementById('routePolyline');
        const routeMarkers = document.getElementById('routeMarkers');
        const socInput = document.getElementById('socInput');
        const tollFreeToggle = document.getElementById('tollFreeToggle');
        const modeOnline = document.getElementById('modeOnline');
        const modeOffline = document.getElementById('modeOffline');
        const refreshBtn = document.getElementById('refreshBtn');
        const statusBarText = document.getElementById('statusText');
        const modeDot = document.getElementById('modeDot');
        const adminDot = document.getElementById('adminDot');

        function applyModeUI(mode) {
            const isOffline = mode === 'OFFLINE_EDGE';
            modeOnline.classList.toggle('active', !isOffline);
            modeOffline.classList.toggle('active', isOffline);
            statusBarText.textContent = mode;
            statusBarText.classList.toggle('offline', isOffline);
            modeDot.className = 'status-dot ' + (isOffline ? 'offline' : 'online');
        }

        async function setMode(mode) {
            try {
                const resp = await fetch(`${API_BASE}/api/mode`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ mode }),
                });
                if (!resp.ok) {
                    showNotice(`Failed to switch mode (HTTP ${resp.status})`);
                    return;
                }
                applyModeUI(mode);
                if (mode === 'ONLINE') {
                    showNotice('ONLINE mode enabled (fixture-only until TomTom terms are approved).');
                }
                await loadRouteData();
            } catch (err) {
                console.error('Mode switch failed:', err);
                showNotice('Backend unreachable — mode unchanged.');
            }
        }

        async function fetchHealthStatus() {
            try {
                const resp = await fetch(`${API_BASE}/api/health`, { cache: 'no-store' });
                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                const data = await resp.json();
                applyModeUI(data.offline ? 'OFFLINE_EDGE' : 'ONLINE');
                if (adminDot) adminDot.style.background = '#00ff88';
            } catch (err) {
                console.warn('Health check failed:', err);
                applyModeUI('OFFLINE_EDGE');
                if (adminDot) adminDot.style.background = '#ff5555';
            }
        }

        function renderSchematic(nodes, isSuccess) {
            routeMarkers.innerHTML = '';
            if (!Array.isArray(nodes) || nodes.length === 0) {
                routePolyline.setAttribute('points', '');
                return;
            }
            const span = nodes.length > 1 ? 600 / (nodes.length - 1) : 0;
            const coords = nodes.map((label, i) => ({
                label,
                x: Math.round(100 + i * span),
                y: i % 2 === 0 ? 105 : 85,
            }));
            routePolyline.setAttribute('points', coords.map((c) => `${c.x},${c.y}`).join(' '));
            routePolyline.setAttribute('stroke', isSuccess ? '#0066ff' : '#ff5555');

            const ns = 'http://www.w3.org/2000/svg';
            coords.forEach((c) => {
                const circle = document.createElementNS(ns, 'circle');
                circle.setAttribute('cx', String(c.x));
                circle.setAttribute('cy', String(c.y));
                circle.setAttribute('r', '7');
                circle.setAttribute('fill', isSuccess ? '#00ff88' : '#ff5555');
                routeMarkers.appendChild(circle);

                const text = document.createElementNS(ns, 'text');
                text.setAttribute('x', String(c.x));
                text.setAttribute('y', String(c.y + 24));
                text.setAttribute('text-anchor', 'middle');
                text.setAttribute('fill', '#e0e0e0');
                text.setAttribute('font-size', '12');
                text.textContent = c.label;
                routeMarkers.appendChild(text);
            });
        }

        async function loadRouteData() {
            const soc = Number(socInput ? socInput.value : 78);
            const allowToll = !(tollFreeToggle && tollFreeToggle.checked);
            try {
                const resp = await fetch(`${API_BASE}/api/route`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        origin_node: 'HI',
                        destination_node: 'KA',
                        intent: 'find_route',
                        allow_toll: allowToll,
                        battery: {
                            soc_pct: soc,
                            energy_consumption_kwh_per_km: 0.2,
                            connector_type: 'CCS',
                        },
                    }),
                });
                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                const data = await resp.json();
                const ok = data.status === 'success';
                routeStatus.textContent = data.status.toUpperCase();
                routeNodes.textContent = data.route_nodes ? data.route_nodes.join(' → ') : 'none';
                routeDistance.textContent = data.distance_km != null ? `${data.distance_km} km` : '-';
                routeEnergy.textContent = data.estimated_kwh != null ? `${data.estimated_kwh} kWh` : '-';
                reservePct.textContent = data.reserve_pct != null ? `${data.reserve_pct}%` : '-';
                dataAge.textContent = data.data_age != null ? `${data.data_age} s` : '-';
                routeReason.textContent = data.reason || 'none';
                renderSchematic(data.route_nodes, ok);
                if (!ok) {
                    showNotice(`Route rejected: ${data.reason}`);
                }
            } catch (err) {
                console.error('Route request failed:', err);
                routeStatus.textContent = 'ERROR';
                routeReason.textContent = 'backend_unreachable';
                renderSchematic([], false);
                showNotice('Could not reach local backend /api/route.');
            }
        }

        modeOnline.addEventListener('click', () => setMode('ONLINE'));
        modeOffline.addEventListener('click', () => setMode('OFFLINE_EDGE'));
        refreshBtn.addEventListener('click', loadRouteData);
        if (socInput) socInput.addEventListener('change', loadRouteData);
        if (tollFreeToggle) tollFreeToggle.addEventListener('change', loadRouteData);

        fetchHealthStatus().then(loadRouteData);
    });

    function showNotice(message) {
        const notice = document.createElement('div');
        notice.className = 'notice';
        notice.textContent = message;
        notice.style.cssText = `
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: var(--bg-secondary, #12121a);
            border: 1px solid var(--border, #2a2a3a);
            color: #e0e0e0;
            padding: 12px 20px;
            border-radius: 6px;
            z-index: 1000;
            max-width: 90%;
            text-align: center;
        `;
        document.body.appendChild(notice);
        setTimeout(() => {
            notice.style.opacity = '0';
            notice.style.transition = 'opacity 0.5s';
            setTimeout(() => notice.remove(), 500);
        }, 3000);
    }
})();
