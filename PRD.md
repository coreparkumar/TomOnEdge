# Orbis-Edge Lite | Revised MVP PRD
Version: 2.0 proposal | Status: design, not implemented | Owner: Paritosh Kumar

## 1. Problem and outcome
Connectivity interruptions can make cloud-dependent navigation assistants unavailable. Demonstrate a **research-only, offline-resilient EV route assistant** on one preselected Pune corridor using a locally routable graph. Synthetic, clearly labeled fixtures are the default until the right to ingest, cache, render, and retain third-party data has been verified. This is an independent portfolio project, not a TomTom product or safety-certified navigation system.

## 2. Users and scenario
- Primary reviewer: navigation, maps-platform, and edge-software engineers.
- Demo user: simulated EV driver on a Pune Hinjewadi-to-Kothrud corridor.
- Scenario: start with a locally preloaded corridor and chargers (synthetic fixtures are sufficient); disable all external networking; ask 'Find a reachable toll-free charger with my remaining battery'; parse locally, compute locally, validate locally, and display a route. Online ingestion is optional and license-gated.

## 3. Scope
### P0: Pune corridor research demo
The P0 outcome is a local, testable route decision over a small synthetic Pune-like graph, followed by a clearly labeled UI demonstration. The deterministic route path must work before model, live-data, or map integrations are added.

- **FR-01 — Fixture and graph:** Provide a labeled synthetic corridor fixture with nodes, directed edges, distance/cost, toll and restriction state, chargers/connectors, source, timestamp, and freshness. A polyline alone is not a routable graph.
- **FR-02 — Deterministic route:** Search the local graph with Dijkstra or A*. Apply toll preference/filter, connector compatibility, configured energy consumption, battery state of charge, and a 20% minimum reserve. Reject missing or stale critical data with a typed reason; never invent a route or assume an unknown restriction is safe.
- **FR-03 — Offline intent:** Accept a constrained intent from a deterministic form first. An optional local Ollama adapter may map text to that schema; validate its output and fall back to the form on timeout or invalid output. The model cannot produce route geometry or bypass route validation.
- **FR-04 — Offline boundary:** `OFFLINE_EDGE` serves the local fixture/cache and blocks external egress from the application, browser, model support processes, and other demo processes. A UI indicator alone is not proof; document an independent host/network isolation method and its observed results.
- **FR-05 — Demo UI:** Display the simulated route candidate, explanation or typed failure, source/data timestamp, offline state, and a persistent simulated/not-for-driving notice. Do not rely on external fonts, scripts, analytics, or map tiles in offline mode; a local neutral schematic is acceptable.
- **FR-06 — Verification and measurement:** Add focused route and API tests, then record reproducible p50/p95 route and end-to-end latency, model TTFT when enabled, peak RAM/VRAM, and network observations. Report measured values with environment and method; targets are not claims.
- **FR-07 — Optional online ingestion:** Add an adapter for approved TomTom data only after current terms and permitted cache/render/retention use are confirmed. Keep it disabled by default and retain fixture-only operation without credentials.

### P1, only after P0 passes
- ONNX/YOLO hazard recognition from licensed or synthetic clips, privacy scrub, event confidence checks, local outbox, reconnect review, and demo-only synchronization endpoint.
- Madrid Centro-to-Valencia corridor after Pune passes the P0 acceptance gates.
### Out of scope
- Automotive certification, real vehicle control/CAN, guaranteed charger availability, production road guidance, global offline map tiles, automatic publication of hazards to TomTom, live voice input.

## 4. Acceptance gates
- **Offline proof:** after applying a documented host/network isolation method, run five consecutive simulated requests. Observe zero external outbound traffic from the app and its supporting processes, and confirm the UI remains responsive. Include the method, scope, duration, and evidence; interface counters alone do not prove zero egress.
- **Correctness:** fixtures cover reachable and disconnected paths, unreachable chargers, toll-only paths, unknown/missing restrictions, unknown consumption, insufficient reserve, wrong connector, stale graph/charger data, and invalid intent. Assert typed failure outcomes and never fabricate a route.
- **Performance:** record p50/p95 route latency and end-to-end latency separately, model TTFT when enabled, plus peak RAM/VRAM, hardware/software environment, and measurement method. <200 ms TTFT, <3 GB VRAM, and <4 GB RAM are aspirational targets only.
- **Safety:** each recommendation labeled simulated; fail closed on unknown energy/road data; no turn-by-turn real-driving advice.
- **Privacy:** no raw imagery or IDs transmitted; event payload <250 B is a phase-two target, not proof of GDPR compliance.
- **Reproducibility:** clean Windows setup, local fixture mode without API key or network access, focused tests, demo steps, and architecture notes. A demo recording is desirable but does not replace test evidence.

## 5. Data and interfaces
- `POST /api/intent`: `{text, vehicle_state}` -> validated intent JSON, model timing.
- `POST /api/route`: `{origin_node, intent, battery}` -> a typed success or failure. Success includes `{status, route_nodes, distance_km, estimated_kwh, reserve_pct, data_age}`; failure includes a stable `reason` code and explanatory message. Battery and consumption inputs must be validated; unknown required values fail closed.
- `POST /api/mode`: `ONLINE | OFFLINE_EDGE`; reject unsupported modes.
- `GET /api/health`: local process and cache status.
- SQLite tables for P0: `road_nodes`, `road_edges`, `chargers`, `cache_manifest`, `route_runs`. `outbox` is P1.
- Every imported record tracks source, license/retention decision, timestamp, and confidence/quality where available. Keep API secrets in `.env`, never in repo. Synthetic records must identify themselves as synthetic.

## 6. Architecture: Folder-Agent ICM
`AGENTS.md` root policy -> stage contracts and `CATALOG.md` manifests -> deterministic tools -> FastAPI services. P0 is the local route path (`04_edge_decision -> 05_verification`) over declared fixture/cache inputs. Online ingestion (`01_sync`) is optional and gated by verified data rights. Sensing, sanitization, and cloud sync (`02`, `03`, and `06`) are P1. AI parses intent only; routing and validation remain deterministic. Each stage reads only declared inputs and uses only declared network permissions.

## 7. Risks and decisions
- TomTom cache, tiles, rendering, retention, and redistribution: verify current developer terms before use; if unclear, use local synthetic fixtures, clearly labeled. Live ingestion is not a P0 prerequisite.
- TomTom MCP and agent toolkit: optional integration after direct APIs work; verify availability, versions and licensing before adoption.
- Offline basemap: use a permitted local rendering strategy or neutral local schematic; do not assume online vector tiles work offline.
- Offline isolation: an application switch cannot guarantee system-wide zero egress. Acceptance depends on independently observed host/network isolation across all demo processes.
- OpenLR-style JSON is **not** automatically valid OpenLR encoding. Implement actual encoding only if validated against a specification.
- GDPR: minimize location trace retention, scrub identifiers and obtain permission for clips; do not claim compliance from payload size alone.

## 8. Delivery
Sequence work by dependency: (1) typed contracts and synthetic graph fixture, (2) deterministic routing and correctness tests, (3) API and local intent form, (4) optional local model with schema validation and fallback, (5) UI and offline assets, (6) independent egress verification and measurements, (7) setup documentation and demo. Treat seven days as a planning estimate, not an acceptance criterion. Do not begin P1 until all P0 acceptance gates pass.
