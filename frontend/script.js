/* Orbis-Edge Lite - Interactive Offline/Online EV Map HUD (zero CDN, zero exposed keys) */

(function () {
    const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '';
    const TILE_SIZE = 256;

    function lonToWorldX(lon, zoom) {
        return ((lon + 180) / 360) * TILE_SIZE * Math.pow(2, zoom);
    }

    function latToWorldY(lat, zoom) {
        const clamped = Math.max(-85.0511, Math.min(85.0511, lat));
        const rad = (clamped * Math.PI) / 180;
        return ((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) * TILE_SIZE * Math.pow(2, zoom);
    }

    function worldXToLon(x, zoom) {
        return (x / (TILE_SIZE * Math.pow(2, zoom))) * 360 - 180;
    }

    function worldYToLat(y, zoom) {
        const n = Math.PI - (2 * Math.PI * y) / (TILE_SIZE * Math.pow(2, zoom));
        return (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)));
    }

    document.addEventListener('DOMContentLoaded', () => {
        const routeStatus = document.getElementById('routeStatus');
        const routeNodes = document.getElementById('routeNodes');
        const routeDistance = document.getElementById('routeDistance');
        const routeEnergy = document.getElementById('routeEnergy');
        const reservePct = document.getElementById('reservePct');
        const dataAge = document.getElementById('dataAge');
        const routeReason = document.getElementById('routeReason');
        const socInput = document.getElementById('socInput');
        const tollFreeToggle = document.getElementById('tollFreeToggle');
        const modeOnline = document.getElementById('modeOnline');
        const modeOffline = document.getElementById('modeOffline');
        const refreshBtn = document.getElementById('refreshBtn');
        const statusBarText = document.getElementById('statusText');
        const modeDot = document.getElementById('modeDot');
        const adminDot = document.getElementById('adminDot');

        const mapCanvas = document.getElementById('mapCanvas');
        const ctx = mapCanvas.getContext('2d');
        const mapModeBadge = document.getElementById('mapModeBadge');
        const mapDistStat = document.getElementById('mapDistStat');
        const mapEtaStat = document.getElementById('mapEtaStat');
        const mapDelayStat = document.getElementById('mapDelayStat');
        const legendPrimary = document.getElementById('legendPrimary');
        const legendAlt = document.getElementById('legendAlt');
        const legendAltSwatch = document.getElementById('legendAltSwatch');
        const tbtSummary = document.getElementById('tbtSummary');
        const tbtList = document.getElementById('tbtList');
        const corridorBtns = Array.from(document.querySelectorAll('.corridor-pill'));
        const intentPromptInput = document.getElementById('intentPromptInput');
        const askIntentBtn = document.getElementById('askIntentBtn');
        const intentMeta = document.getElementById('intentMeta');
        const promptChips = Array.from(document.querySelectorAll('.prompt-chip'));

        let activeCorridor = 'pune-hinjewadi-to-kothrud';
        let onlineTilesEnabled = false;
        let tileUrlTemplate = null;
        let centerLon = 73.773;
        let centerLat = 18.549;
        let zoom = 12;
        let currentGeojson = null;
        let selectedVariant = 'primary';
        let alternateRejected = false;
        let dragging = false;
        let dragStart = null;
        const tileCache = new Map();

        function setMapBadge(online, text) {
            mapModeBadge.className = 'map-badge ' + (online ? 'online' : 'offline');
            mapModeBadge.textContent = text;
        }

        function resizeCanvas() {
            const rect = mapCanvas.parentElement.getBoundingClientRect();
            const dpr = window.devicePixelRatio || 1;
            mapCanvas.width = Math.max(1, Math.round(rect.width * dpr));
            mapCanvas.height = Math.max(1, Math.round(rect.height * dpr));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            drawMap();
        }

        function extractGeometry(geojson) {
            const lines = [];
            const points = [];
            if (!geojson || !Array.isArray(geojson.features)) return { lines, points };
            for (const f of geojson.features) {
                if (!f || !f.geometry) continue;
                const { type, coordinates } = f.geometry;
                const props = f.properties || {};
                if (type === 'LineString' && Array.isArray(coordinates) && coordinates.length >= 2) {
                    const variant = props.variant || (props.kind === 'route_alternate' ? 'alternate' : 'primary');
                    lines.push({ coords: coordinates, variant, props });
                } else if (type === 'Point' && Array.isArray(coordinates) && coordinates.length >= 2) {
                    points.push({ coord: coordinates, props });
                }
            }
            return { lines, points };
        }

        function fitBounds(geojson, fallbackCoords) {
            const { lines, points } = extractGeometry(geojson);
            const all = [];
            lines.forEach((l) => l.coords.forEach((c) => all.push(c)));
            points.forEach((p) => all.push(p.coord));
            if (all.length === 0 && fallbackCoords) {
                all.push(fallbackCoords.origin, fallbackCoords.destination);
            }
            if (all.length === 0) return;

            let minLon = Infinity, maxLon = -Infinity, minLat = Infinity, maxLat = -Infinity;
            for (const [lon, lat] of all) {
                if (lon < minLon) minLon = lon;
                if (lon > maxLon) maxLon = lon;
                if (lat < minLat) minLat = lat;
                if (lat > maxLat) maxLat = lat;
            }
            centerLon = (minLon + maxLon) / 2;
            centerLat = (minLat + maxLat) / 2;

            const w = mapCanvas.parentElement.clientWidth || 640;
            const h = mapCanvas.parentElement.clientHeight || 310;
            let bestZoom = 5;
            for (let z = 15; z >= 4; z--) {
                const dx = Math.abs(lonToWorldX(maxLon, z) - lonToWorldX(minLon, z));
                const dy = Math.abs(latToWorldY(maxLat, z) - latToWorldY(minLat, z));
                if (dx < w * 0.78 && dy < h * 0.72) {
                    bestZoom = z;
                    break;
                }
            }
            zoom = bestZoom;
            drawMap();
        }

        function getTile(z, x, y) {
            const key = `${z}/${x}/${y}`;
            if (tileCache.has(key)) return tileCache.get(key);
            const url = tileUrlTemplate
                .replace('{z}', String(z))
                .replace('{x}', String(x))
                .replace('{y}', String(y));
            const img = new Image();
            img.onload = () => drawMap();
            img.src = url;
            tileCache.set(key, img);
            return img;
        }

        function drawMap() {
            const w = mapCanvas.parentElement.clientWidth || 640;
            const h = mapCanvas.parentElement.clientHeight || 310;
            ctx.clearRect(0, 0, w, h);

            ctx.fillStyle = '#0b1224';
            ctx.fillRect(0, 0, w, h);

            const cx = lonToWorldX(centerLon, zoom);
            const cy = latToWorldY(centerLat, zoom);
            const leftWorld = cx - w / 2;
            const topWorld = cy - h / 2;

            if (onlineTilesEnabled && tileUrlTemplate) {
                const maxTile = (1 << zoom) - 1;
                const minTx = Math.floor(leftWorld / TILE_SIZE);
                const maxTx = Math.floor((leftWorld + w) / TILE_SIZE);
                const minTy = Math.floor(topWorld / TILE_SIZE);
                const maxTy = Math.floor((topWorld + h) / TILE_SIZE);
                for (let tx = minTx; tx <= maxTx; tx++) {
                    for (let ty = minTy; ty <= maxTy; ty++) {
                        if (ty < 0 || ty > maxTile) continue;
                        const wrappedX = ((tx % (maxTile + 1)) + (maxTile + 1)) % (maxTile + 1);
                        const img = getTile(zoom, wrappedX, ty);
                        if (img.complete && img.naturalWidth > 0) {
                            ctx.drawImage(img, tx * TILE_SIZE - leftWorld, ty * TILE_SIZE - topWorld, TILE_SIZE, TILE_SIZE);
                        }
                    }
                }
            } else {
                ctx.strokeStyle = 'rgba(148, 163, 184, 0.08)';
                ctx.lineWidth = 1;
                for (let x = -(leftWorld % 32); x < w; x += 32) {
                    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
                }
                for (let y = -(topWorld % 32); y < h; y += 32) {
                    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
                }
            }

            const project = ([lon, lat]) => [
                lonToWorldX(lon, zoom) - leftWorld,
                latToWorldY(lat, zoom) - topWorld,
            ];

            const { lines, points } = extractGeometry(currentGeojson);

            if (lines.length === 0 && points.length === 0) {
                ctx.fillStyle = '#8b9db6';
                ctx.font = '600 13px "Segoe UI", system-ui, sans-serif';
                ctx.textAlign = 'center';
                ctx.fillText('No cached GeoJSON features for this corridor yet.', w / 2, h / 2 - 6);
                ctx.font = '11px Consolas, monospace';
                ctx.fillText('Switch to ONLINE mode to fetch & cache TomTom routing.', w / 2, h / 2 + 16);
                return;
            }

            const ordered = [...lines].sort((a, b) => {
                const aSel = a.variant === selectedVariant ? 1 : 0;
                const bSel = b.variant === selectedVariant ? 1 : 0;
                return aSel - bSel;
            });

            ordered.forEach(({ coords, variant }) => {
                const isAlt = variant === 'alternate';
                const isSelected = variant === selectedVariant;
                ctx.save();
                ctx.lineCap = 'round';
                ctx.lineJoin = 'round';
                ctx.globalAlpha = isSelected ? 1.0 : 0.62;
                if (isAlt) {
                    const altColor = alternateRejected ? '#fb7185' : '#fbbf24';
                    ctx.strokeStyle = altColor;
                    ctx.shadowColor = alternateRejected ? 'rgba(251, 113, 133, 0.65)' : 'rgba(251, 191, 36, 0.65)';
                    ctx.shadowBlur = isSelected ? 13 : 6;
                    ctx.lineWidth = isSelected ? 4.5 : 3;
                    ctx.setLineDash([10, 7]);
                } else {
                    const grad = ctx.createLinearGradient(0, 0, w, 0);
                    grad.addColorStop(0, '#22d3ee');
                    grad.addColorStop(1, '#6366f1');
                    ctx.strokeStyle = grad;
                    ctx.shadowColor = 'rgba(34, 211, 238, 0.72)';
                    ctx.shadowBlur = isSelected ? 13 : 6;
                    ctx.lineWidth = isSelected ? 4.5 : 2.8;
                    ctx.setLineDash([]);
                }
                ctx.beginPath();
                coords.forEach((c, idx) => {
                    const [px, py] = project(c);
                    if (idx === 0) ctx.moveTo(px, py);
                    else ctx.lineTo(px, py);
                });
                ctx.stroke();
                ctx.restore();
            });

            let firstPt = null, lastPt = null;
            if (lines.length > 0) {
                firstPt = lines[0].coords[0];
                lastPt = lines[0].coords[lines[0].coords.length - 1];
            }

            points.forEach(({ coord, props }) => {
                const [px, py] = project(coord);
                const kind = props.kind || 'node';
                const color =
                    kind === 'origin' ? '#34d399' :
                    kind === 'destination' ? '#fb7185' :
                    kind === 'bypass' ? (alternateRejected ? '#fb7185' : '#fbbf24') :
                    kind === 'charger' ? '#22d3ee' : '#34d399';
                ctx.fillStyle =
                    color === '#fb7185' ? 'rgba(251, 113, 133, 0.22)' :
                    color === '#fbbf24' ? 'rgba(251, 191, 36, 0.22)' :
                    'rgba(52, 211, 153, 0.2)';
                ctx.beginPath(); ctx.arc(px, py, kind === 'bypass' ? 11 : 10, 0, Math.PI * 2); ctx.fill();
                ctx.fillStyle = color;
                ctx.beginPath(); ctx.arc(px, py, 5, 0, Math.PI * 2); ctx.fill();
                ctx.strokeStyle = '#090e1a'; ctx.lineWidth = 1.8; ctx.stroke();

                const label =
                    kind === 'bypass' ? `${props.node_id || 'BP1'} (no toll)` :
                    props.node_id || (kind === 'origin' ? 'Origin' : kind === 'destination' ? 'Dest' : '');
                if (label) {
                    ctx.font = '700 10px Consolas, monospace';
                    const tw = ctx.measureText(label).width + 12;
                    const yOff = kind === 'bypass' ? -28 : 10;
                    ctx.fillStyle = 'rgba(17, 25, 46, 0.92)';
                    ctx.fillRect(px - tw / 2, py + yOff, tw, 17);
                    ctx.strokeStyle = kind === 'bypass' ? (alternateRejected ? 'rgba(251, 113, 133, 0.5)' : 'rgba(251, 191, 36, 0.55)') : 'rgba(148, 163, 184, 0.28)';
                    ctx.strokeRect(px - tw / 2, py + yOff, tw, 17);
                    ctx.fillStyle = kind === 'bypass' ? (alternateRejected ? '#fecdd3' : '#fde68a') : '#f1f5f9';
                    ctx.textAlign = 'center';
                    ctx.fillText(label, px, py + yOff + 12);
                }
            });

            if (points.length === 0 && firstPt && lastPt) {
                [[firstPt, '#34d399'], [lastPt, '#fb7185']].forEach(([c, col]) => {
                    const [px, py] = project(c);
                    ctx.fillStyle = col;
                    ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI * 2); ctx.fill();
                });
            }
        }

        function updateRouteSummary(summary, instructions) {
            if (summary && summary.distance_m > 0) {
                mapDistStat.textContent = `Dist: ${(summary.distance_m / 1000).toFixed(1)} km`;
                mapEtaStat.textContent = `ETA: ${Math.max(1, Math.round(summary.travel_time_s / 60))} min`;
                const delayMin = Math.round((summary.traffic_delay_s || 0) / 60);
                mapDelayStat.textContent = `Delay: ${delayMin} min`;
            } else {
                mapDistStat.textContent = 'Dist: local fixture';
                mapEtaStat.textContent = 'ETA: --';
                mapDelayStat.textContent = 'Delay: 0 min';
            }

            const steps = Array.isArray(instructions) ? instructions : [];
            tbtSummary.textContent = `Turn-by-Turn Instructions (${steps.length} steps) ▾`;
            tbtList.innerHTML = '';
            if (steps.length === 0) {
                const empty = document.createElement('div');
                empty.className = 'tbt-item';
                empty.textContent = 'No turn-by-turn instructions cached for this corridor. Switch to ONLINE to fetch live TomTom routing.';
                tbtList.appendChild(empty);
                return;
            }
            steps.forEach((step, idx) => {
                const row = document.createElement('div');
                row.className = 'tbt-item';
                const left = document.createElement('span');
                left.textContent = `${idx + 1}. ${step.message}`;
                const right = document.createElement('span');
                right.className = 'tbt-dist';
                right.textContent = `${((step.route_offset_m || 0) / 1000).toFixed(1)} km`;
                row.append(left, right);
                tbtList.appendChild(row);
            });
        }

        function updateLegend(primaryLabel, altLabel, rejected) {
            if (legendPrimary) legendPrimary.textContent = primaryLabel || 'Primary (Tolled)';
            if (legendAlt) legendAlt.textContent = altLabel || 'Alternate (Toll-Free)';
            if (legendAltSwatch) {
                legendAltSwatch.className = 'legend-swatch ' + (rejected ? 'rejected' : 'alternate');
            }
        }

        // Bundled standalone fallback used ONLY over Electron file:// when FastAPI backend is not yet running.
        const STANDALONE_PUNE = {
            nodes: {
                HI: { lon: 73.9168, lat: 18.5742 },
                IC1: { lon: 73.9400, lat: 18.5600 },
                BP1: { lon: 73.9590, lat: 18.5540 },
                IC2: { lon: 73.9550, lat: 18.5450 },
                KA: { lon: 73.9800, lat: 18.5200 },
            },
            primary: { nodes: ['HI', 'IC1', 'IC2', 'KA'], distance_km: 12.8, toll: true },
            alternate: { nodes: ['HI', 'IC1', 'BP1', 'IC2', 'KA'], distance_km: 15.4, toll: false },
            capacity_kwh: 40.0,
            min_reserve_pct: 20.0,
            consumption: 0.2,
        };

        function buildStandaloneGeojson(corridor) {
            if (corridor !== 'pune-hinjewadi-to-kothrud') {
                return { type: 'FeatureCollection', corridor, synthetic: true, features: [] };
            }
            const pt = (id) => [STANDALONE_PUNE.nodes[id].lon, STANDALONE_PUNE.nodes[id].lat];
            const features = [
                {
                    type: 'Feature',
                    id: 'route:primary',
                    geometry: { type: 'LineString', coordinates: STANDALONE_PUNE.primary.nodes.map(pt) },
                    properties: { kind: 'route_polyline', variant: 'primary', distance_km: 12.8, toll: true },
                },
                {
                    type: 'Feature',
                    id: 'route:alternate',
                    geometry: { type: 'LineString', coordinates: STANDALONE_PUNE.alternate.nodes.map(pt) },
                    properties: { kind: 'route_alternate', variant: 'alternate', distance_km: 15.4, toll: false },
                },
            ];
            Object.keys(STANDALONE_PUNE.nodes).forEach((id) => {
                const kind = id === 'HI' ? 'origin' : id === 'KA' ? 'destination' : id === 'BP1' ? 'bypass' : 'node';
                features.push({
                    type: 'Feature',
                    id: `node:${id}`,
                    geometry: { type: 'Point', coordinates: pt(id) },
                    properties: { kind, node_id: id },
                });
            });
            return { type: 'FeatureCollection', corridor, synthetic: true, features };
        }

        function evaluateStandaloneRoute(soc, allowToll) {
            const route = allowToll ? STANDALONE_PUNE.primary : STANDALONE_PUNE.alternate;
            const estKwh = Number((route.distance_km * STANDALONE_PUNE.consumption).toFixed(2));
            const remPct = Number((soc - (estKwh / STANDALONE_PUNE.capacity_kwh) * 100).toFixed(1));
            const ok = soc >= 0 && soc <= 100 && remPct >= STANDALONE_PUNE.min_reserve_pct;
            return {
                status: ok ? 'success' : 'failure',
                reason: ok ? null : 'insufficient_battery_reserve',
                route_nodes: route.nodes,
                distance_km: route.distance_km,
                estimated_kwh: estKwh,
                reserve_pct: remPct,
                data_age: 0,
            };
        }

        const IS_FILE_MODE = window.location.protocol === 'file:';

        async function loadCachedCorridor() {
            onlineTilesEnabled = false;
            tileUrlTemplate = null;
            try {
                const [cmpResp, cacheResp] = await Promise.all([
                    fetch(`${API_BASE}/api/corridor/${activeCorridor}/routes-comparison`, { cache: 'no-store' }),
                    fetch(`${API_BASE}/api/corridor/${activeCorridor}/cached`, { cache: 'no-store' }),
                ]);
                const cmp = cmpResp.ok ? await cmpResp.json() : null;
                const cached = cacheResp.ok ? await cacheResp.json() : null;

                if (cmp && cmp.primary && cmp.alternate) {
                    currentGeojson = cmp.geojson;
                    setMapBadge(false, 'OFFLINE_EDGE — Primary + Toll-Free Alternate');
                    updateLegend(
                        `Original (${cmp.primary.distance_km} km · toll)`,
                        `Alternate BP1 (${cmp.alternate.distance_km} km · free)`,
                        alternateRejected
                    );
                    updateRouteSummary(cached?.summary || null, cached?.instructions || []);
                    fitBounds(currentGeojson, cached?.default_coords);
                    return;
                }

                if (!cached) throw new Error('no cached data');
                currentGeojson = cached.geojson;
                setMapBadge(false, 'OFFLINE_EDGE — Using Cached Corridor GeoJSON');
                updateLegend('Primary Route', 'Alternate (none cached)', false);
                updateRouteSummary(cached.summary, cached.instructions);
                fitBounds(currentGeojson, cached.default_coords);
            } catch (err) {
                console.warn('Cached GeoJSON load failed:', err);
                if (IS_FILE_MODE) {
                    currentGeojson = buildStandaloneGeojson(activeCorridor);
                    const hasPune = activeCorridor === 'pune-hinjewadi-to-kothrud';
                    setMapBadge(false, hasPune ? 'OFFLINE_EDGE — Embedded Synthetic Cache (Backend offline)' : 'OFFLINE_EDGE — Madrid P1 Placeholder');
                    updateLegend(
                        hasPune ? 'Original (12.8 km · toll)' : 'Primary (none cached)',
                        hasPune ? 'Alternate BP1 (15.4 km · free)' : 'Alternate (none cached)',
                        alternateRejected
                    );
                    updateRouteSummary(null, []);
                    fitBounds(currentGeojson);
                    return;
                }
                currentGeojson = null;
                setMapBadge(false, 'OFFLINE_EDGE — No Cached GeoJSON');
                updateRouteSummary(null, []);
                drawMap();
            }
        }

        async function loadCorridorMap() {
            try {
                const cfgResp = await fetch(`${API_BASE}/api/online/map-config`, { cache: 'no-store' });
                if (cfgResp.status === 503 || !cfgResp.ok) {
                    await loadCachedCorridor();
                    return;
                }
                const cfg = await cfgResp.json();
                if (!cfg.sdk_enabled) {
                    setMapBadge(false, 'ONLINE — TOMTOM_API_KEY Missing (Using Cache)');
                    await loadCachedCorridor();
                    return;
                }
                onlineTilesEnabled = true;
                tileUrlTemplate = cfg.tile_url_template;
                setMapBadge(true, 'ONLINE — Live TomTom Tiles (Key Proxied)');

                const rtResp = await fetch(`${API_BASE}/api/online/route/${activeCorridor}`, { cache: 'no-store' });
                if (!rtResp.ok) {
                    setMapBadge(true, 'ONLINE — Route Fetch Failed (Showing Cache)');
                    await loadCachedCorridor();
                    return;
                }
                const rt = await rtResp.json();
                currentGeojson = rt.geojson;
                const pKm = rt.summary?.distance_m ? (rt.summary.distance_m / 1000).toFixed(1) : '--';
                const altSum = rt.geojson?.alternate_summary;
                const aKm = altSum?.distance_m ? (altSum.distance_m / 1000).toFixed(1) : null;
                updateLegend(
                    `Primary (${pKm} km)`,
                    aKm ? `Alternate (${aKm} km)` : 'Alternate (unavailable)',
                    false
                );
                updateRouteSummary(rt.summary, rt.instructions);
                fitBounds(currentGeojson, cfg.default_corridors?.[activeCorridor]);
            } catch (err) {
                console.warn('Online map unavailable, falling back to cached GeoJSON:', err);
                await loadCachedCorridor();
            }
        }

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
                    showNotice('ONLINE mode enabled — loading TomTom tiles & route via local proxy.', 'warn');
                }
                await Promise.all([loadRouteData(), loadCorridorMap()]);
            } catch (err) {
                console.error('Mode switch failed:', err);
                if (IS_FILE_MODE) {
                    applyModeUI('OFFLINE_EDGE');
                    showNotice('ONLINE mode requires the local backend proxy (start backend.bat or run.bat). Staying in OFFLINE_EDGE.', 'warn');
                    return;
                }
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
                selectedVariant = allowToll ? 'primary' : 'alternate';
                alternateRejected = !allowToll && !ok;
                routeStatus.textContent = data.status.toUpperCase();
                routeStatus.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                routeNodes.textContent = data.route_nodes ? data.route_nodes.join(' → ') : 'none';
                routeDistance.textContent = data.distance_km != null ? `${data.distance_km} km` : '-';
                routeEnergy.textContent = data.estimated_kwh != null ? `${data.estimated_kwh} kWh` : '-';
                reservePct.textContent = data.reserve_pct != null ? `${data.reserve_pct}%` : '-';
                dataAge.textContent = data.data_age != null ? `${data.data_age} s` : '-';
                routeReason.textContent = data.reason || 'none';
                routeReason.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                if (legendAltSwatch) {
                    legendAltSwatch.className = 'legend-swatch ' + (alternateRejected ? 'rejected' : 'alternate');
                }
                drawMap();
                if (!ok) {
                    showNotice(`Route rejected: ${data.reason}`, 'danger');
                }
            } catch (err) {
                console.error('Route request failed:', err);
                if (IS_FILE_MODE) {
                    const data = evaluateStandaloneRoute(soc, allowToll);
                    const ok = data.status === 'success';
                    selectedVariant = allowToll ? 'primary' : 'alternate';
                    alternateRejected = !allowToll && !ok;
                    routeStatus.textContent = data.status.toUpperCase();
                    routeStatus.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                    routeNodes.textContent = data.route_nodes.join(' → ');
                    routeDistance.textContent = `${data.distance_km} km`;
                    routeEnergy.textContent = `${data.estimated_kwh} kWh`;
                    reservePct.textContent = `${data.reserve_pct}%`;
                    dataAge.textContent = 'embedded';
                    routeReason.textContent = data.reason || 'standalone_offline_fixture';
                    routeReason.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                    if (legendAltSwatch) {
                        legendAltSwatch.className = 'legend-swatch ' + (alternateRejected ? 'rejected' : 'alternate');
                    }
                    if (intentMeta) {
                        intentMeta.textContent = 'Standalone offline mode — run backend.bat for live API, TomTom proxy & Ollama.';
                    }
                    drawMap();
                    return;
                }
                routeStatus.textContent = 'ERROR';
                routeStatus.className = 'info-value status-fail';
                routeReason.textContent = 'backend_unreachable';
                routeReason.className = 'info-value status-fail';
                showNotice('Could not reach local backend /api/route.', 'danger');
            }
        }

        mapCanvas.addEventListener('mousedown', (e) => {
            dragging = true;
            dragStart = { x: e.clientX, y: e.clientY, cx: lonToWorldX(centerLon, zoom), cy: latToWorldY(centerLat, zoom) };
        });
        window.addEventListener('mousemove', (e) => {
            if (!dragging || !dragStart) return;
            centerLon = worldXToLon(dragStart.cx - (e.clientX - dragStart.x), zoom);
            centerLat = worldYToLat(dragStart.cy - (e.clientY - dragStart.y), zoom);
            drawMap();
        });
        window.addEventListener('mouseup', () => { dragging = false; });
        mapCanvas.addEventListener('wheel', (e) => {
            e.preventDefault();
            zoom = Math.max(4, Math.min(18, zoom + (e.deltaY < 0 ? 1 : -1)));
            drawMap();
        }, { passive: false });

        document.getElementById('zoomInBtn').addEventListener('click', () => { zoom = Math.min(18, zoom + 1); drawMap(); });
        document.getElementById('zoomOutBtn').addEventListener('click', () => { zoom = Math.max(4, zoom - 1); drawMap(); });
        document.getElementById('fitRouteBtn').addEventListener('click', () => fitBounds(currentGeojson));

        corridorBtns.forEach((btn) => {
            btn.addEventListener('click', () => {
                activeCorridor = btn.dataset.corridor;
                corridorBtns.forEach((b) => b.classList.toggle('active', b === btn));
                loadCorridorMap();
            });
        });

        async function submitIntentPrompt() {
            const text = intentPromptInput ? intentPromptInput.value.trim() : '';
            if (!text) return;
            const soc = Number(socInput ? socInput.value : 78);
            if (askIntentBtn) {
                askIntentBtn.disabled = true;
                askIntentBtn.textContent = 'Parsing...';
            }
            if (intentMeta) intentMeta.textContent = 'Calling POST /api/intent...';

            try {
                const resp = await fetch(`${API_BASE}/api/intent`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        text,
                        origin_node: 'HI',
                        destination_node: 'KA',
                        vehicle_state: {
                            soc_pct: soc,
                            energy_consumption_kwh_per_km: 0.2,
                            connector_type: 'CCS',
                        },
                    }),
                });
                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                const data = await resp.json();
                const ok = data.status === 'success';

                const usedBypass = Array.isArray(data.route_nodes) && data.route_nodes.includes('BP1');
                if (tollFreeToggle) tollFreeToggle.checked = usedBypass;
                selectedVariant = usedBypass ? 'alternate' : 'primary';
                alternateRejected = usedBypass && !ok;
                if (legendAltSwatch) {
                    legendAltSwatch.className = 'legend-swatch ' + (alternateRejected ? 'rejected' : 'alternate');
                }
                drawMap();

                routeStatus.textContent = data.status.toUpperCase();
                routeStatus.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                routeNodes.textContent = data.route_nodes ? data.route_nodes.join(' → ') : 'none';
                routeDistance.textContent = data.distance_km != null ? `${data.distance_km} km` : '-';
                routeEnergy.textContent = data.estimated_kwh != null ? `${data.estimated_kwh} kWh` : '-';
                reservePct.textContent = data.reserve_pct != null ? `${data.reserve_pct}%` : '-';
                routeReason.textContent = data.reason || 'none';
                routeReason.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');

                if (intentMeta) {
                    const ttft = data.timing?.ttft_ms ?? '--';
                    const fbk = data.fallback_reason ? ` (${data.fallback_reason})` : '';
                    intentMeta.textContent = `intent: ${data.intent} · mode: ${data.execution_mode}${fbk} · ${ttft} ms${usedBypass ? ' · rerouted via BP1 (toll-free)' : ''}`;
                }
                showNotice(
                    ok
                        ? `Intent "${data.intent}" → ${data.route_nodes.join(' → ')} (${data.distance_km} km)`
                        : `Intent "${data.intent}" rejected: ${data.reason}`,
                    ok ? 'info' : 'danger'
                );
            } catch (err) {
                console.error('Intent request failed:', err);
                if (IS_FILE_MODE) {
                    const low = text.toLowerCase();
                    const noToll = /toll-free|no toll|avoid toll|free road|without toll|without paying toll/.test(low);
                    const intentName = /charge|plug|station/.test(low) ? 'find_charger' : /battery|range|soc/.test(low) ? 'check_battery' : 'find_route';
                    const data = evaluateStandaloneRoute(soc, !noToll);
                    const ok = data.status === 'success';
                    if (tollFreeToggle) tollFreeToggle.checked = noToll;
                    selectedVariant = noToll ? 'alternate' : 'primary';
                    alternateRejected = noToll && !ok;
                    routeStatus.textContent = data.status.toUpperCase();
                    routeStatus.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                    routeNodes.textContent = data.route_nodes.join(' → ');
                    routeDistance.textContent = `${data.distance_km} km`;
                    routeEnergy.textContent = `${data.estimated_kwh} kWh`;
                    reservePct.textContent = `${data.reserve_pct}%`;
                    routeReason.textContent = data.reason || 'none';
                    routeReason.className = 'info-value ' + (ok ? 'status-ok' : 'status-fail');
                    if (legendAltSwatch) {
                        legendAltSwatch.className = 'legend-swatch ' + (alternateRejected ? 'rejected' : 'alternate');
                    }
                    if (intentMeta) {
                        intentMeta.textContent = `intent: ${intentName} · mode: standalone_embedded · start backend.bat for live API/Ollama`;
                    }
                    drawMap();
                    showNotice(
                        ok ? `Standalone "${intentName}" → ${data.route_nodes.join(' → ')} (${data.distance_km} km)` : `Rejected: ${data.reason}`,
                        ok ? 'warn' : 'danger'
                    );
                    return;
                }
                if (intentMeta) intentMeta.textContent = 'Error calling POST /api/intent';
                showNotice('Could not reach local backend /api/intent.', 'danger');
            } finally {
                if (askIntentBtn) {
                    askIntentBtn.disabled = false;
                    askIntentBtn.textContent = 'Ask Edge AI';
                }
            }
        }

        if (askIntentBtn) askIntentBtn.addEventListener('click', submitIntentPrompt);
        if (intentPromptInput) {
            intentPromptInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    submitIntentPrompt();
                }
            });
        }
        promptChips.forEach((chip) => {
            chip.addEventListener('click', () => {
                if (intentPromptInput) intentPromptInput.value = chip.dataset.prompt || '';
                submitIntentPrompt();
            });
        });

        modeOnline.addEventListener('click', () => setMode('ONLINE'));
        modeOffline.addEventListener('click', () => setMode('OFFLINE_EDGE'));
        refreshBtn.addEventListener('click', () => { loadRouteData(); loadCorridorMap(); });
        if (socInput) socInput.addEventListener('change', loadRouteData);
        if (tollFreeToggle) tollFreeToggle.addEventListener('change', loadRouteData);
        window.addEventListener('resize', resizeCanvas);

        resizeCanvas();
        fetchHealthStatus().then(() => Promise.all([loadRouteData(), loadCorridorMap()]));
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
