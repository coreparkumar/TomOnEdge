/* Orbis-Edge Lite - Offline EV Navigation Frontend */

document.addEventListener('DOMContentLoaded', function() {
    // Initial state
    let currentMode = 'OFFLINE_EDGE';
    let routeData = null;
    let map = null;

    // DOM elements
    const statusBar = document.getElementById('statusBar');
    const routeArea = document.getElementById('routeArea');
    const routeInfo = document.getElementById('routeInfo');
    const routeNodes = document.getElementById('routeNodes');
    const routeDistance = document.getElementById('routeDistance');
    const routeEnergy = document.getElementById('routeEnergy');
    const reservePct = document.getElementById('reservePct');
    const chargerInfo = document.getElementById('chargerInfo');
    const chargerHI = document.getElementById('chargerHI');
    const chargerKA = document.getElementById('chargerKA');
    const batteryPct = document.getElementById('batteryPct');
    const consumption = document.getElementById('consumption');
    const connectorType = document.getElementById('connectorType');
    const modeOnline = document.getElementById('modeOnline');
    const modeOffline = document.getElementById('modeOffline');
    const statusBarText = document.querySelector('.status-text');

    // Initialize with offline mode
    setMode('OFFLINE_EDGE');
    loadRouteData();

    // --- Mode switching ---

    function setMode(mode) {
        currentMode = mode;
        
        // Update buttons
        modeOnline.classList.toggle('active', mode === 'ONLINE');
        modeOffline.classList.toggle('active', mode === 'OFFLINE_EDGE');
        
        // Update status bar
        statusBarText.textContent = mode === 'OFFLINE_EDGE' ? 'OFFLINE_EDGE' : 'ONLINE';
        statusBarText.classList.toggle('offline', mode === 'OFFLINE_EDGE');
        
        // In OFFLINE_EDGE mode, hide online-specific content and show offline content
        if (mode === 'OFFLINE_EDGE') {
            // Show offline route (simulated)
            routeArea.style.display = 'block';
            chargerInfo.style.display = 'block';
            statusBarText.classList.add('offline');
            
            // If we have route data, display it
            if (routeData) {
                displayRouteData(routeData);
            }
        } else {
            // ONLINE mode - would fetch from API, but for now show notice
            routeArea.style.display = 'none';
            chargerInfo.style.display = 'none';
            statusBarText.classList.remove('offline');
            showNotice('Online mode selected. Live data would be fetched from TomTom API.');
        }
    }

    // --- Route data loading ---

    function loadRouteData() {
        // Simulate API call - using built-in fixture data
        routeData = {
            nodes: ['HI', 'IC1', 'IC2', 'KA'],
            distanceKm: 12.8,
            estimatedKwh: 2.56,
            reservePct: 71.6,
            path: ['HI', 'IC1', 'IC2', 'KA'],
            timestamp: Date.now()
        };
        
        displayRouteData(routeData);
    }

    function displayRouteData(data) {
        // Update route polyline points (simplified SVG)
        const pathPoints = data.path.reduce((acc, node, i) => {
            // Simple coordinate mapping for demonstration
            const x = 100 + (i * 110);
            const y = 100 - (i * 15) + Math.random() * 20;
            return acc + `${x},${y} `;
        }, '').trim();
        
        document.querySelector('.route-polyline').setAttribute('points', pathPoints);
        
        // Update route info
        routeNodes.textContent = data.path.join(' → ');
        routeDistance.textContent = `${data.distanceKm} km`;
        routeEnergy.textContent = `${data.estimatedKwh} kWh`;
        reservePct.textContent = `${data.reservePct}%`;
        
        // Show route area
        routeArea.style.display = 'block';
        chargerInfo.style.display = 'block';
        
        // Update vehicle state
        batteryPct.textContent = '78%';
        consumption.textContent = '0.2 kWh/km';
        connectorType.textContent = 'CCS';
    }

    // --- Charger info ---

    function displayChargerData() {
        // Show charger info (already in HTML, just revealed)
        chargerInfo.style.display = 'block';
        chargerHI.style.display = 'block';
        chargerKA.style.display = 'block';
    }

    // --- API simulation functions ---

    // Simulate fetching route data from API
    async function fetchRouteData() {
        // In a real app, this would be a fetch to /api/route
        // For now, use the built-in fixture
        return new Promise(resolve => {
            setTimeout(() => {
                resolve({
                    nodes: ['HI', 'IC1', 'IC2', 'KA'],
                    distanceKm: 12.8,
                    estimatedKwh: 2.56,
                    reservePct: 71.6,
                    path: ['HI', 'IC1', 'IC2', 'KA'],
                    timestamp: Date.now()
                });
            }, 500);
        });
    }

    // --- Event listeners ---

    // Refresh route button
    document.querySelector('.refresh-btn').addEventListener('click', loadRouteData);

    // Mode buttons already have inline onclick handlers

    // Initialize map if MapLibre is available
    if (typeof mapboxgl !== 'undefined') {
        initMap();
    } else {
        // MapLibre not loaded, use simulated route
        console.log('MapLibre JS not fully loaded - using simulated route');
    }
});
