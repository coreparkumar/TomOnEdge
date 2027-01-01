/* Orbis-Edge Lite - Offline-safe EV Navigation Frontend (Modern Neo theme) */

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
            statusBarText.className = 'status-text ' + (isOffline ? 'offline' : 'online');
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
                    showNotice(`Failed to switch mode (HTTP ${resp.status})`, 'danger');
                    return;
                }
                applyModeUI(mode);
                if (mode === 'ONLINE') {
                    showNotice('ONLINE mode enabled (fixture-only until TomTom terms are approved).', 'warn');
                }
                await loadRouteData();
            } catch (err) {
                console.error('Mode switch failed:', err);
                showNotice('Backend unreachable — mode unchanged.', 'danger');
            }
        }

        async function fetchHealthStatus() {
            try {
                const resp = await fetch(`${API_BASE}/api/health`, { cache: 'no-store' });
                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                const data = await resp.json();
                applyModeUI(data.offline ? 'OFFLINE_EDGE' : 'ONLINE');
                if (adminDot) {
                    adminDot.style.background = '#34d399';
                    adminDot.style.boxShadow = '0 0 8px rgba(52, 211, 153, 0.7)';
                }
            } catch (err) {
                console.warn('Health check failed:', err);
                applyModeUI('OFFLINE_EDGE');
                if (adminDot) {
                    adminDot.style.background = '#fb7185';
                    adminDot.style.boxShadow = '0 0 8px rgba(251, 113, 133, 0.7)';
                }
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
                y: i % 2 === 0 ? 92 : 66,
            }));

            routePolyline.setAttribute('points', coords.map((c) => `${c.x},${c.y}`).join(' '));
            routePolyline.setAttribute('stroke', isSuccess ? 'url(#neoRouteGrad)' : '#fb7185');

            const ns = 'http://www.w3.org/2000/svg';
            coords.forEach((c) => {
                // Soft outer ring
                const halo = document.createElementNS(ns, 'circle');
                halo.setAttribute('cx', String(c.x));
                halo.setAttribute('cy', String(c.y));
                halo.setAttribute('r', '13');
                halo.setAttribute('fill', isSuccess ? 'rgba(52, 211, 153, 0.16)' : 'rgba(251, 113, 133, 0.18)');
                routeMarkers.appendChild(halo);

                // Inner core node
                const circle = document.createElementNS(ns, 'circle');
                circle.setAttribute('cx', String(c.x));
                circle.setAttribute('cy', String(c.y));
                circle.setAttribute('r', '6.5');
                circle.setAttribute('fill', isSuccess ? '#34d399' : '#fb7185');
                circle.setAttribute('stroke', '#090e1a');
                circle.setAttribute('stroke-width', '2');
                routeMarkers.appendChild(circle);

                // Label pill backing
                const pill = document.createElementNS(ns, 'rect');
                pill.setAttribute('x', String(c.x - 24));
                pill.setAttribute('y', String(c.y + 18));
                pill.setAttribute('width', '48');
                pill.setAttribute('height', '22');
                pill.setAttribute('rx', '11');
                pill.setAttribute('fill', '#11192e');
                pill.setAttribute('stroke', 'rgba(148, 163, 184, 0.25)');
                routeMarkers.appendChild(pill);

                // Crisp high-contrast label
                const text = document.createElementNS(ns, 'text');
                text.setAttribute('x', String(c.x));
                text.setAttribute('y', String(c.y + 33));
                text.setAttribute('text-anchor', 'middle');
                text.setAttribute('fill', '#f1f5f9');
                text.setAttribute('font-size', '11');
                text.setAttribute('font-weight', '700');
                text.setAttribute('font-family', 'Consolas, ui-monospace, monospace');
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
                routeStatus.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                routeNodes.textContent = data.route_nodes ? data.route_nodes.join(' → ') : 'none';
                routeDistance.textContent = data.distance_km != null ? `${data.distance_km} km` : '-';
                routeEnergy.textContent = data.estimated_kwh != null ? `${data.estimated_kwh} kWh` : '-';
                reservePct.textContent = data.reserve_pct != null ? `${data.reserve_pct}%` : '-';
                dataAge.textContent = data.data_age != null ? `${data.data_age} s` : '-';
                routeReason.textContent = data.reason || 'none';
                routeReason.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                renderSchematic(data.route_nodes, ok);
                if (!ok) {
                    showNotice(`Route rejected: ${data.reason}`, 'danger');
                }
            } catch (err) {
                console.error('Route request failed:', err);
                routeStatus.textContent = 'ERROR';
                routeStatus.className = 'info-value status-fail';
                routeReason.textContent = 'backend_unreachable';
                routeReason.className = 'info-value status-fail';
                renderSchematic([], false);
                showNotice('Could not reach local backend /api/route.', 'danger');
            }
        }

        modeOnline.addEventListener('click', () => setMode('ONLINE'));
        modeOffline.addEventListener('click', () => setMode('OFFLINE_EDGE'));
        refreshBtn.addEventListener('click', loadRouteData);
        if (socInput) socInput.addEventListener('change', loadRouteData);
        if (tollFreeToggle) tollFreeToggle.addEventListener('change', loadRouteData);

        fetchHealthStatus().then(loadRouteData);
    });

    function showNotice(message, tone) {
        const notice = document.createElement('div');
        notice.className = 'notice';
        notice.textContent = message;
        const border =
            tone === 'danger' ? 'rgba(251, 113, 133, 0.45)' :
            tone === 'warn' ? 'rgba(251, 191, 36, 0.45)' :
            'rgba(34, 211, 238, 0.35)';
        const color =
            tone === 'danger' ? '#fecdd3' :
            tone === 'warn' ? '#fde68a' :
            '#cffafe';
        notice.style.cssText = `
            position: fixed;
            bottom: 22px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(15, 22, 41, 0.94);
            backdrop-filter: blur(10px);
            border: 1px solid ${border};
            color: ${color};
            padding: 11px 18px;
            border-radius: 999px;
            font-size: 0.84rem;
            font-weight: 500;
            box-shadow: 0 10px 28px rgba(2, 6, 23, 0.55);
            z-index: 1000;
            max-width: 90%;
            text-align: center;
        `;
        document.body.appendChild(notice);
        setTimeout(() => {
            notice.style.opacity = '0';
            notice.style.transition = 'opacity 0.45s ease';
            setTimeout(() => notice.remove(), 450);
        }, 3000);
    }
})();
