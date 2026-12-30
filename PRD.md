# Orbis-Edge Lite | Revised MVP PRD
Version: 2.0 proposal | Status: design, not implemented | Owner: Paritosh Kumar

## 1. Problem and outcome
Connectivity interruptions can make cloud-dependent navigation assistants unavailable. Demonstrate a **research-only, offline-resilient EV route assistant** on a preselected Pune corridor using permitted TomTom online data and a locally routable graph. This is an independent portfolio project, not a TomTom product or safety-certified navigation system.

## 2. Users and scenario
- Primary reviewer: TomTom navigation, maps-platform, and edge-software engineers in Pune/Madrid.
- Demo user: simulated EV driver on a Pune Hinjewadi-to-Kothrud corridor.
- Scenario: while online, preload a corridor and chargers; disable all external networking; ask 'Find a reachable toll-free charger with my remaining battery'; parse locally, compute locally, validate locally, and display a route.

## 3. Scope
### P0, seven-day MVP
FR-01 Online corridor ingestion through approved TomTom APIs, with license-aware cache policy and fixture fallback.
FR-02 Build a **routable** local road graph with edges, nodes, costs, restrictions, provenance and freshness; a polyline alone is insufficient.
FR-03 OFFLINE_EDGE mode blocks all external egress from backend, browser and supporting processes; provide test evidence, not just a UI counter.
FR-04 Ollama qwen2.5:3b maps text into a constrained JSON intent schema. Invalid/slow model output fails closed to a deterministic UI form.
FR-05 Deterministic A*/Dijkstra route search with toll filter, charger connector match, simulated battery state-of-charge, consumption estimate, 20% reserve and explicit unknown-data rejection.
FR-06 MapLibre UI displays candidate routes, explanation, offline status, data timestamp, and simulated/not-for-driving notice.
FR-07 Automated functional tests and reproducible latency, RAM, VRAM and network measurements.

### P1, after MVP
- ONNX/YOLO hazard recognition from licensed/synthetic clips, privacy scrub, event confidence checks, local outbox, reconnect review and demo-only synchronization endpoint.
- Madrid Centro-to-Valencia corridor after Pune passes acceptance.
### Out of scope
- Automotive certification, real vehicle control/CAN, guaranteed charger availability, production road guidance, global offline map tiles, automatic publication of hazards to TomTom, live voice input.

## 4. Acceptance gates
- **Offline proof:** five consecutive simulated requests after network isolation; zero observed external outbound packets across app processes; route UI remains responsive. Log test method and interface counters.
- **Correctness:** unit fixtures cover disconnected graphs, unreachable chargers, toll-only roads, missing restrictions, insufficient reserve, wrong connector and stale data. Never fabricate a route.
- **Performance:** record p50/p95 end-to-end latency and SLM TTFT separately, plus peak RAM/VRAM. Aspirational TTFT <200 ms, VRAM <3 GB, RAM <4 GB; no unmeasured claim of achievement.
- **Safety:** each recommendation labeled simulated; fail closed on unknown energy/road data; no turn-by-turn real-driving advice.
- **Privacy:** no raw imagery or IDs transmitted; event payload <250 B is a phase-two target, not proof of GDPR compliance.
- **Reproducibility:** clean Windows setup, local fixture mode without API key, tests, demo recording and architecture notes.

## 5. Data and interfaces
- `POST /api/intent`: `{text, vehicle_state}` -> validated intent JSON, model timing.
- `POST /api/route`: `{origin_node, intent, battery}` -> `{status, route_nodes, distance_km, estimated_kwh, reserve_pct, reason, data_age}`.
- `POST /api/mode`: `ONLINE | OFFLINE_EDGE`; reject unsupported modes.
- `GET /api/health`: local process and cache status.
- SQLite tables: `road_nodes`, `road_edges`, `chargers`, `cache_manifest`, `route_runs`, `outbox` (P1).
- Every imported record tracks source, license/retention decision, timestamp and confidence/quality where available. Keep API secrets in `.env`, never in repo.

## 6. Architecture: Folder-Agent ICM
`AGENTS.md` root policy -> stage-local `STAGE.md` contracts -> `CATALOG.md` manifests -> deterministic `_tools/` -> FastAPI services. Fast loop: `04_edge_decision -> 05_verification`; slow loop: `01_sync -> 02_sensing -> 03_sanitization -> 06_cloud_sync` (last three P1). AI parses intent only; routing, constraints, and privacy validation remain deterministic. No stage reads arbitrary folders or obtains undeclared network permissions.

## 7. Risks and decisions
- TomTom cache/tiles/redistribution: verify current developer terms before storage or publication; if unclear use local synthetic fixtures, clearly labeled.
- TomTom MCP and agent toolkit: optional integration after direct APIs work; verify availability, versions and licensing before adoption.
- Offline basemap: use a permitted local rendering strategy or neutral local schematic; do not assume online vector tiles work offline.
- OpenLR-style JSON is **not** automatically valid OpenLR encoding. Implement actual encoding only if validated against a specification.
- GDPR: minimize location trace retention, scrub identifiers and obtain permission for clips; do not claim compliance from payload size alone.

## 8. Delivery
Seven days: (1) scaffold + API/fixture, (2) graph/cache, (3) deterministic routing, (4) SLM schema, (5) map + offline switch, (6) isolation and benchmark tests, (7) README/demo. Gate each day with tests; do not begin P1 until P0 passes.
