# Orbis-Edge — 7-Day Sprint & Execution Plan (`Plan.md`)

**Goal:** Deliver a working, benchmarked, hackathon-ready **Orbis-Edge** prototype demonstrating offline-first EV rerouting, TomTom Maps MCP integration, and ~200-byte GDPR-safe hazard delta syncing to target **TomTom Madrid (Navigation Intelligence / Maps Platform)** roles.

---

## Success Criteria (Exit Gates)
- [ ] **Airplane Mode Proof:** `OFFLINE_EDGE` kill-switch locks outbound network traffic to `0.0 KB/s` with zero UI crashes.
- [ ] **Latency SLA:** Local Ollama SLM (`qwen2.5:3b`) achieves `<200 ms` Time-to-First-Token (TTFT) for EV reroute intent parsing.
- [ ] **Hardware Budget:** Total footprint stays under `3.0 GB VRAM` and `4.0 GB System RAM`.
- [ ] **Bandwidth Reduction:** Hazard delta packets validated under `250 bytes` (`>99.0%` reduction vs. video upload).
- [ ] **Demo Readiness:** Clean GitHub repo + 2-minute recorded demo video + Madrid LinkedIn outreach ready.

---

## Day-by-Day Sprint Breakdown

### Day 1: Ecosystem Setup & ICM Workspace Scaffold
- [ ] Obtain free TomTom Developer API key at `my.tomtom.com` (enable Orbis Maps, Routing, Places, Snap to Roads, MCP).
- [ ] Test **TomTom Maps MCP Server** connectivity (`https://mcp.tomtom.com/maps` or `npx @tomtom-org/tomtom-mcp@latest`).
- [ ] Create the `orbis-edge-workspace/` directory layout (`AGENTS.md`, `_tools/`, `00_vehicle_context/`, `trips/madrid-centro-to-valencia/01_sync`..`06_cloud_sync`).
- [ ] Scaffold FastAPI orchestrator backend with `ONLINE` / `OFFLINE_EDGE` kill-switch middleware.
- [ ] Create Windows `.bat` startup script to launch FastAPI, Ollama check, and frontend cleanly.

### Day 2: Geospatial Ingestion & Local Caching (`01_sync`)
- [ ] Implement `_tools/sync_corridor.py` to fetch the Madrid Centro → M-30 → Valencia corridor, EV chargers (CCS2), and road speed limits via TomTom MCP & Snap to Roads.
- [ ] Normalize and store geometries as RFC 7946 GeoJSON (`[lon, lat]`, 5 decimal places) in `01_sync/cached_corridor.geojson` and SQLite.
- [ ] Implement `_tools/build_catalog.py` to generate and update `CATALOG.md` with cache timestamp, POI count, and corridor bounds.
- [ ] **Verification:** Confirm full offline read of cached Madrid POIs in `<100 ms` with no internet connection.

### Day 3: Local Edge SLM Integration (`04_edge_decision` + `05_verification`)
- [ ] Pull and configure quantized `qwen2.5:3b` (and benchmark against `phi-3.5`) in local Ollama.
- [ ] Author `04_edge_decision/STAGE.md` with strict zero-network rules and compact JSON output schema for EV rerouting.
- [ ] Wire FastAPI endpoint `/api/edge/reroute` to run the **Fast Loop**: read `ev_battery_spec.md` + `cached_corridor.geojson`, parse natural-language driver query, select nearest toll-free fast charger within battery reserve, and write verification report.
- [ ] **Verification:** Benchmark TTFT on RTX 4050 (target `<200 ms`) and confirm VRAM `<3.0 GB`.

### Day 4: Map Visualization & Edge Telemetry HUD
- [ ] Initialize frontend with **MapLibre GL** and `@tomtom-org/maps-sdk-plugin-agent-toolkit` (`v0.24.2`).
- [ ] Configure Orbis Maps vector style (with local cached fallback layer for offline demos).
- [ ] Build the **Cockpit Edge Telemetry HUD** displaying:
  - Network Mode toggle (`ONLINE` / `OFFLINE_EDGE` kill-switch)
  - Live VRAM / RAM usage (1 Hz polling)
  - Inference TTFT (`ms`)
  - Cumulative Cloud Bandwidth (`KB`)
  - Queued Delta Outbox count
- [ ] Add `clusterIncidents` display for Online mode and smooth vector reroute polyline updates for Offline mode.

### Day 5: Edge Hazard Delta Pipeline (`02_sensing` → `03_sanitization` → `06_cloud_sync`)
- [ ] Prepare a 5-second sample dashcam clip of road construction / temporary speed sign on a Madrid street (e.g., Calle de Alcalá).
- [ ] Wire lightweight ONNX/YOLOv8 detector to write raw detections to `02_sensing/raw_events/`.
- [ ] Implement `_tools/scrub_and_encode.py` to strip all image/PII references and produce ~200-byte OpenLR-style JSON deltas in `03_sanitization/clean_deltas/`.
- [ ] Implement `_tools/validate_delta.py` to enforce coordinate bounds, confidence threshold (`>0.75`), and byte budget (`<250 bytes`).
- [ ] Wire `06_cloud_sync/outbox/` to auto-flush queued deltas to the demo dashboard when the kill-switch returns to `ONLINE`.

### Day 6: Stress-Testing, Benchmarking & Smoke Tests
- [ ] Run end-to-end **Airplane Mode Test**: disconnect Wi-Fi / toggle kill-switch mid-route and execute 5 consecutive EV rerouting prompts.
- [ ] Log benchmark results into a clean Markdown table (`benchmarks.md`):
  - Avg / P95 TTFT (`ms`)
  - Peak VRAM / RAM (`GB`)
  - Bandwidth comparison (raw video MB vs. OpenLR-style delta bytes)
- [ ] Run UI smoke tests to confirm zero console errors during Online ↔ Offline transitions.

### Day 7: Packaging, Demo Video & Madrid Outreach
- [ ] Polish `README.md` with architecture diagram, setup instructions, and benchmark table.
- [ ] Record the **2-Minute Pitch Video**:
  - `0:00–0:25`: Online Madrid Centro route on Orbis Maps + live incident clusters.
  - `0:25–0:55`: Flip Airplane Mode Kill-Switch → Telemetry HUD shows `OFFLINE_EDGE` & `0.0 KB`.
  - `0:55–1:30`: Voice/text prompt inside M-30 tunnel → `<200 ms` offline EV charger reroute.
  - `1:30–2:00`: 5-second dashcam hazard clip → 198-byte delta queued → reconnect & instant sync.
- [ ] Publish GitHub repo and send targeted outreach + demo link to **TomTom Madrid** engineering leads (Navigation Intelligence & Maps Platform) and Developer Relations.