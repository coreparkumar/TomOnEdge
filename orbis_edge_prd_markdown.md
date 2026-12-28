# Product Requirements Document: Orbis-Edge — Local Edge AI Co-Pilot

| Field | Specification |
| :--- | :--- |
| **Project Name** | Orbis-Edge (Hybrid Edge-to-Cloud Navigation Intelligence Prototype) |
| **GitHub Repo** | `github.com/TomOnEdge/orbis-edge` |
| **Author** | Paritosh Kumar |
| **Target Audience** | TomTom Engineering, Developer Relations, Hackathon Judges (Madrid AI & Navigation Intelligence Teams + Pune Hub) |
| **Document Status** | Draft v1.1 — Dual-Corridor & ICM Architecture |
| **Date** | December 28, 2026 |
| **Target Hardware** | Consumer Edge Proxy (AMD Ryzen 7 7445HS, 16 GB RAM, NVIDIA RTX 4050 6 GB VRAM, Windows 64-bit) |

---

## 1. Executive Summary & Strategic Alignment

**Orbis-Edge** is a local-first, offline-resilient automotive co-pilot prototype designed to showcase how TomTom's [Orbis Maps](https://developer.tomtom.com/map-display-api/documentation/tomtom-orbis-maps/vector-style), [TomTom Maps MCP Server](https://docs.tomtom.com/tomtom-maps-mcp/documentation/overview), and [Agent Toolkit Plugin](https://docs.tomtom.com/maps-sdk-js/guides/plugins/agent-toolkit/overview) operate inside resource-constrained vehicle head units and edge devices.

### Strategic Imperatives for TomTom (2026)
- **Automotive Dead Zones:** Connectivity blackouts in multi-level underground garages, cross-border road networks, mountain passes, and urban tunnels (e.g., Madrid's M-30 system or Pune's Katraj Tunnel & Chandani Chowk underpasses) immediately disrupt cloud-dependent voice agents.
- **Unsustainable Inference Unit Economics:** Streaming audio and telemetry directly to mega-scale cloud LLMs on every turn, lane check, or rerouting calculation introduces compounding cloud GPU and API costs across connected vehicle fleets.
- **Bandwidth Overhead & GDPR Constraints:** Streaming raw dashboard camera video streams to cloud pipelines violates European privacy regulations (GDPR) and exhausts edge cellular bandwidth.

Orbis-Edge implements a **Hybrid Edge-to-Cloud architecture**: sub-200 ms offline navigation intent parsing and local routing via quantized Small Language Models (SLMs), combined with ~200-byte OpenLR-style delta payloads synced via TomTom's Model Context Protocol (MCP) and Maps SDK upon cellular reconnect.

---

## 2. Goals & Non-Goals

### Goals
- **100% Offline Autonomy:** Achieve zero-latency intent parsing, EV battery range boundary checks, and cached local rerouting with `0.0 KB` cloud network transmission during disconnections (*"Airplane Mode Test"*).
- **Native TomTom Ecosystem Integration:** Leverage official TomTom 2026 developer tooling, including `tomtom-maps-mcp` and `@tomtom-org/maps-sdk-plugin-agent-toolkit` (v0.24.2 Public Preview), using clean modular boundaries.
- **Real-Time Edge Telemetry:** Provide an in-cockpit Heads-Up Display (HUD) showing VRAM/RAM consumption, Time-to-First-Token (TTFT), and cloud payload sizes.
- **Edge Hazard Delta Reporting:** Generate GDPR-compliant ~200-byte JSON delta packets for localized map anomalies, queuing them offline and syncing them once connectivity returns.

### Non-Goals
- **Global Vector Tile Offline Storage:** Scoped strictly to two demo corridors:
  1. `pune-hinjewadi-to-kothrud` (Pune, India — live real-world dead-zone & mixed-traffic testbed).
  2. `madrid-centro-to-valencia` (Madrid, Spain — target EU showcase corridor).
- **Automotive Head-Unit Certification:** Production compliance certifications (e.g., ASPICE, ISO 26262) or vehicle CAN-bus integration.
- **Cloud Routing Engine Replacement:** Long-distance continental routing remains delegated to TomTom Cloud Routing services.

---

## 3. Target Users & Personas
- **TomTom Engineering Leads (Madrid, Spain & Pune, India Hubs):** Evaluators in Navigation Intelligence, Maps Platform, and Connected Automotive Software looking for edge-to-cloud efficiency, lower query costs, and native ecosystem integrations.
- **Autonomous & EV Commuter (Persona):** Real-world EV driver navigating urban corridors (Madrid M-30 tunnels or Pune's Hinjewadi–Kothrud–Katraj corridors), frequently experiencing cellular blackouts while managing battery constraints.

---

## 4. Technical Architecture (Hybrid Edge-to-Cloud)

| Architectural Tier | Core Components | Operational Responsibility & Interface |
| :--- | :--- | :--- |
| **Layer 1: Online Sync & Geospatial Grounding** | [TomTom Maps MCP Server](https://github.com/tomtom-international/tomtom-maps-mcp) | Remote HTTP (`https://mcp.tomtom.com/maps`) or local stdio (`npx @tomtom-org/tomtom-mcp@latest`). Retrieves RFC 7946 GeoJSON (`[lon, lat]`, 5 decimal places / ~1.1m precision) for corridor bounds, EV POIs, and live traffic. |
| **Layer 2: Local Cache & Backend Orchestrator** | Python 3.11+, FastAPI, SQLite, GeoPandas | Caches TomTom Routing, Places, and Snap to Roads endpoints (speed limits, lane counts, junctions). Enforces `"Network Kill-Switch"` middleware (`ONLINE` vs. `OFFLINE_EDGE`). |
| **Layer 3: On-Device Edge AI Brain** | Ollama, Quantized SLMs (`qwen2.5:3b`, `phi-3.5`), YOLOv8/ONNX | Runs within 6 GB VRAM budget. Executes conversational NLU, intent classification, and tool-call matching against local GeoJSON tables offline. Local vision infers road signs/hazards and emits ~200 B delta packets. |
| **Layer 4: Client Map & Agent UI** | MapLibre GL, [Agent Toolkit Plugin](https://docs.tomtom.com/maps-sdk-js/guides/plugins/agent-toolkit/overview) (v0.24.2), `@turf/turf`, `h3-js` | Delivers client-side `ToolState` persistence, dynamic route slicing, and `clusterIncidents` via a Web Worker. Renders the live **Edge Telemetry HUD**. |

### 4.1 Folder-Agent ICM Filesystem Architecture
To stay inside the **6 GB VRAM budget**, Orbis-Edge replaces heavy multi-agent frameworks with the **Interpretable Context Methodology (ICM)** filesystem architecture:
- **Tiny, Clean Context Windows:** Quantized 3B SLMs read only the active `STAGE.md` and compact state files.
- **Micro-Scoped Tool Entitlements:** `04_edge_decision` enforces zero external network entitlements.
- **Deterministic Python Utilities:** Geospatial math, PII scrubbing, and OpenLR-style encoding run in `_tools/*.py` at zero LLM token cost.
- **Transparent Disk State:** Every stage progression and queued delta is auditable in `CATALOG.md`.

```text
orbis-edge-workspace/
├── AGENTS.md                          # Global agent contract, safety policies & latency SLAs
├── _tools/                            # Deterministic edge execution utilities
│   ├── sync_corridor.py               # Fetches corridor GeoJSON via TomTom MCP
│   ├── scrub_and_encode.py            # Local PII redaction & ~200B OpenLR-style encoder
│   ├── validate_delta.py              # Schema, coordinate bound & confidence validator
│   ├── build_catalog.py               # Generates CATALOG.md indexes across stages
│   └── device_map.json                # Isolated hardware/vehicle IDs [NEVER in prompts]
├── 00_vehicle_context/                # Persistent vehicle telemetry & hardware state
│   ├── telemetry.json                 # Real-time battery SOC, speed, bearing, heading
│   └── network_status.json            # Kill-switch state (ONLINE / OFFLINE_EDGE)
└── trips/                             # Active dual-corridor workspace instances
    ├── pune-hinjewadi-to-kothrud/     # Live testbed corridor (Pune, India)
    │   ├── CATALOG.md                 # Central manifest tracking stage progression
    │   ├── 01_sync/                   # STAGE.md + pre-cached TomTom geometries & POIs
    │   ├── 02_sensing/                # STAGE.md + raw telemetry & ONNX hazard flags
    │   ├── 03_sanitization/           # STAGE.md + scrubbed, anonymized candidate deltas
    │   ├── 04_edge_decision/          # STAGE.md + zero-network offline EV rerouting
    │   ├── 05_verification/           # STAGE.md + safety & reachability checks
    │   └── 06_cloud_sync/             # STAGE.md + queued ~200B OpenLR deltas
    └── madrid-centro-to-valencia/     # Showcase corridor (Madrid, Spain)
        ├── CATALOG.md
        ├── 01_sync/
        ├── 02_sensing/
        ├── 03_sanitization/
        ├── 04_edge_decision/
        ├── 05_verification/
        └── 06_cloud_sync/
```

### 4.2 Dual-Loop Execution Adaptation

| Loop Mode | Active Stages | Latency SLA | Data Shelves & Tooling | HITL & Network Gate |
| :--- | :--- | :--- | :--- | :--- |
| **Fast Loop** (Real-Time In-Vehicle) | `04_edge_decision` + `05_verification` | **< 200 ms** (TTFT) | Local GeoJSON tables, SQLite spatial cache, MapLibre GL update | Strictly zero network calls; non-blocking driver confirmation |
| **Slow Sync Loop** (Telemetry & Deltas) | `01_sync` → `02_sensing` → `03_sanitization` → `06_cloud_sync` | 1 s – 5 s (Background) | Compact JSON/GeoJSON shelves (<250 B OpenLR records), `_tools/` | Gated by kill-switch; offline buffer with instant reconnect flush |

---

## 5. Core Functional Requirements (FR)

| ID | Feature | Requirement Description | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- |
| **FR-1** | Dual-Corridor Pre-Caching | Pre-cache Madrid (Centro, M-30, Valencia) and Pune (Hinjewadi Phase 3 → Kothrud / Katraj Tunnel / Chandani Chowk) corridors, EV chargers, and speed limits. | **P0** | All target POIs and geometries accessible in local SQLite/GeoJSON within 10s of launch. |
| **FR-2** | Airplane Mode Kill-Switch | Explicit UI toggle and middleware interceptor that cuts external cloud communication without crashing. | **P0** | Transitions to `OFFLINE_EDGE`; outbound network reports `0.0 KB/s`. |
| **FR-3** | Offline NL Rerouting | Parse conversational EV prompts locally and query cached geometry. | **P0** | Reroute & MapLibre update rendered in `< 200 ms` TTFT; zero outbound HTTP requests. |
| **FR-4** | Edge Hazard Delta Packet | Detect road hazards (construction, speed signs) locally and emit anonymized JSON delta. | **P1** | Emits `< 250 B` packet containing coords, hazard tag, and confidence; queued offline. |
| **FR-5** | Real-Time Telemetry HUD | Persistent overlay tracking VRAM, RAM, TTFT, mode, and cumulative cloud bandwidth. | **P0** | Updates at >= 1 Hz, reflecting live online/offline metrics. |

---

## 6. Non-Functional Requirements
- **Inference Latency:** TTFT `< 200 ms` on RTX 4050 (6 GB VRAM).
- **Memory Constraints:** Total footprint `<= 3.0 GB VRAM` and `<= 4.0 GB System RAM`.
- **Bandwidth Optimization:** `> 99.0%` reduction vs. raw dashcam video upload (`< 500 B` per event).
- **GDPR Compliance:** Zero video frames, license plates, or facial data leave device memory.
- **API Quota Protection:** Stays within TomTom free developer tier (200k tiles/mo, 20k routing/mo, 20k geocoding/mo, 2.5k Snap to Roads/mo).

---

## 7. Demo Script ("The 2-Minute Pitch")
1. **Online Grounding (0:00–0:25):** Show Madrid Centro / Pune route on Orbis Maps with live `clusterIncidents` and EV charger status.
2. **Airplane Mode Kill-Switch (0:25–0:55):** Flip to `OFFLINE_EDGE`; Telemetry HUD shows `0.0 KB` outbound.
3. **Sub-200 ms Offline Reroute (0:55–1:30):** Prompt *"Battery dropping fast inside this tunnel—find the closest toll-free fast charger."* Show local SLM rerouting offline in `< 200 ms`.
4. **Hazard Delta & Sync (1:30–2:00):** Play 5s dashcam construction clip → emit ~198-byte OpenLR delta → reconnect → instant cloud flush.

---

## 8. 7-Day Implementation Milestones
- **Day 1:** Ecosystem setup, TomTom API keys, `tomtom-maps-mcp`, FastAPI scaffold & `.bat` scripts.
- **Day 2:** Geospatial ingestion & local SQLite/GeoJSON caching (`01_sync`).
- **Day 3:** Local Ollama SLM (`qwen2.5:3b` / `phi-3.5`) & offline intent parsing (`04_edge_decision`).
- **Day 4:** MapLibre GL, Agent Toolkit (`v0.24.2`), and live Edge Telemetry HUD.
- **Day 5:** Local ONNX hazard detector, ~200 B OpenLR delta pipeline (`02_sensing` → `06_cloud_sync`).
- **Day 6:** Stress testing, Airplane Mode validation, VRAM/TTFT benchmarking.
- **Day 7:** GitHub packaging (`TomOnEdge/orbis-edge`), 2-minute demo video, and dual-hub outreach (Madrid & Pune).

---

## 9. Success Metrics & Dual-Hub Hiring Alignment
- **Technical Validation:** Benchmarked proof of `< 200 ms` offline intent parsing, `< 3.0 GB` VRAM, and `> 99%` bandwidth reduction.
- **TomTom Stack Mastery:** Operational proof of Orbis Maps, TomTom Maps MCP, and Agent Toolkit Plugin.
- **Dual-Hub Visibility (Pune & Madrid):** Publishing `TomOnEdge/orbis-edge` with both Pune and Madrid corridors puts the project directly on the radar of both **TomTom Pune** (Yerwada, Nagar Road) and **TomTom Madrid** (AI & Navigation Intelligence).

*Disclaimer: Independent open-source hackathon prototype built using public developer APIs. Not affiliated with or endorsed by TomTom N.V.*