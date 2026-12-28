# Orbis-Edge — Technical Architecture (`architech.md`)

**Version:** 1.0 (Prototype / Hackathon Scope)  
**Target Hardware:** AMD Ryzen 7 7445HS | 16 GB RAM | NVIDIA RTX 4050 (6 GB VRAM) | Windows 64-bit  
**Core Stack:** TomTom Orbis Maps, TomTom Maps MCP Server, `@tomtom-org/maps-sdk-plugin-agent-toolkit` (v0.24.2), Python 3.11+ / FastAPI, SQLite, Ollama (`qwen2.5:3b` / `phi-3.5`), YOLOv8 / ONNX, MapLibre GL

---

## 1. Architectural Vision

**Orbis-Edge** is a **Hybrid Edge-to-Cloud Automotive Co-Pilot** built on the **Folder-Agent ICM (Interpretable Context Methodology)** filesystem architecture. Instead of relying on bloated multi-agent frameworks (e.g., CrewAI, AutoGen) or cloud-dependent LLMs, it uses:

1. **Filesystem-First State & Context:** Scoped Markdown contracts (`AGENTS.md`, `STAGE.md`, `CATALOG.md`) paired with compact JSON/GeoJSON data shelves.
2. **Dual-Loop Execution:** Separating real-time, zero-network driving decisions (**Fast Loop**, `<200 ms` TTFT) from background geospatial syncing and hazard telemetry (**Slow Sync Loop**).
3. **Hard Hardware & Privacy Boundaries:** Staying strictly under **3.0 GB VRAM** and **4.0 GB System RAM**, while ensuring zero raw dashcam imagery or PII leaves the vehicle memory boundary.

---

## 2. Four-Layer System Overview

```text
+-----------------------------------------------------------------------+
|  LAYER 4: CLIENT MAP & COCKPIT HUD                                    |
|  MapLibre GL | @tomtom-org/maps-sdk-plugin-agent-toolkit (v0.24.2)    |
|  @turf/turf | h3-js | Live Edge Telemetry HUD (VRAM, TTFT, Bandwidth) |
+-----------------------------------^-----------------------------------+
                                    | Local WebSocket / HTTP (localhost)
+-----------------------------------v-----------------------------------+
|  LAYER 3: ON-DEVICE EDGE AI BRAIN (<= 3.0 GB VRAM)                    |
|  Ollama (qwen2.5:3b / phi-3.5) -> Offline NLU & EV Reroute Intent     |
|  YOLOv8 / ONNX Runtime         -> Dashcam Hazard & Road-Sign Detector |
+-----------------------------------^-----------------------------------+
                                    | Scoped ICM Disk Reads/Writes
+-----------------------------------v-----------------------------------+
|  LAYER 2: LOCAL CACHE & ORCHESTRATOR (FastAPI + SQLite + _tools/)     |
|  Network Kill-Switch Middleware (ONLINE <-> OFFLINE_EDGE)             |
|  Deterministic Python Utilities (sync, scrub, OpenLR encode, validate)|
+-----------------------------------^-----------------------------------+
                                    | Gated by Kill-Switch (0.0 KB offline)
+-----------------------------------v-----------------------------------+
|  LAYER 1: ONLINE SYNC & GEOSPATIAL GROUNDING (TomTom Ecosystem)       |
|  TomTom Maps MCP Server (https://mcp.tomtom.com/maps or stdio CLI)    |
|  TomTom Routing, Places Search, Snap to Roads & Orbis Vector Tiles    |
+-----------------------------------------------------------------------+
```

### Layer Responsibilities

| Tier | Core Components | Key Responsibilities |
| :--- | :--- | :--- |
| **Layer 1: Online Sync** | `tomtom-maps-mcp` (`https://mcp.tomtom.com/maps` or `npx @tomtom-org/tomtom-mcp@latest`) | Retrieves RFC 7946 GeoJSON (`[lon, lat]`, 5 decimal places / ~1.1m precision, max 1,000 vertices) for Madrid Centro, M-30 tunnels, and EV POIs. |
| **Layer 2: Orchestrator** | FastAPI, SQLite, GeoPandas, `_tools/*.py` | Caches corridors locally, enforces the `ONLINE` / `OFFLINE_EDGE` kill-switch, and runs deterministic geospatial & PII scrubbing logic at zero LLM token cost. |
| **Layer 3: Edge AI Brain** | Ollama (`qwen2.5:3b`), ONNX Runtime | Parses natural-language driver commands offline and runs lightweight vision inference on simulated dashcam clips to flag construction/speed signs. |
| **Layer 4: Client HUD** | MapLibre GL, Agent Toolkit Plugin (v0.24.2) | Renders Orbis Maps, manages client-side `ToolState`, clusters incidents (`clusterIncidents`), and displays live VRAM, RAM, TTFT, and bandwidth metrics. |

---

## 3. Folder-Agent ICM Workspace Layout

Every stage operates with **micro-scoped tool entitlements** declared in its `STAGE.md`. Sensitive IDs stay isolated in `device_map.json` and are never injected into SLM prompts.

```text
orbis-edge-workspace/
├── AGENTS.md                          # Global agent contract, safety invariants, latency SLAs
├── _tools/                            # Deterministic Python scripts (zero LLM tokens)
│   ├── sync_corridor.py               # Online-only: fetches GeoJSON via TomTom MCP / APIs
│   ├── scrub_and_encode.py            # Local PII redaction + ~200B OpenLR-style encoder
│   ├── validate_delta.py              # Schema, coordinate bounds & <250B size validator
│   ├── build_catalog.py               # Updates CATALOG.md manifest across stages
│   └── device_map.json                # Isolated hardware/vehicle IDs [NEVER in prompts]
├── 00_vehicle_context/                # Static & live vehicle profile
│   ├── ev_battery_spec.md             # Battery capacity, CCS2 connector, 20% min reserve
│   ├── madrid_corridor_rules.md       # M-30 tunnel rules, toll avoidance, speed defaults
│   ├── telemetry.json                 # Real-time SOC, speed, bearing, heading
│   └── network_status.json            # Kill-switch state: {"mode": "ONLINE" | "OFFLINE_EDGE"}
└── trips/
    └── madrid-centro-to-valencia/
        ├── CATALOG.md                 # Central manifest of stage status & queued deltas
        ├── 01_sync/
        │   ├── STAGE.md               # Online-only scope: TomTom MCP, Routing, Snap to Roads
        │   └── cached_corridor.geojson# Pre-fetched route, speed limits & EV chargers
        ├── 02_sensing/
        │   ├── STAGE.md               # Local ONNX vision inference rules (zero network)
        │   └── raw_events/            # Raw hazard flags (e.g., event_001.json)
        ├── 03_sanitization/
        │   ├── STAGE.md               # GDPR scrubbing rules (no imagery/plates/faces)
        │   └── clean_deltas/          # Uniform shelf of <250B anonymized JSON deltas
        ├── 04_edge_decision/
        │   ├── STAGE.md               # ZERO NETWORK: Offline SLM EV rerouting (<200ms TTFT)
        │   └── reroutes/              # Independent offline reroute plans
        ├── 05_verification/
        │   ├── STAGE.md               # Reachability, battery reserve & bounds verification
        │   └── validation_report.md   # Deterministic output from validate_delta.py
        └── 06_cloud_sync/
            ├── STAGE.md               # Reconnect-only: flushes approved delta queue
            └── outbox/                # Approved ~200B OpenLR-style delta packets
```

---

## 4. Dual-Loop Execution Model

To meet real-time automotive constraints without blocking the driver, execution is split into two independent loops:

| Loop | Active Stages | Latency SLA | Network Rule | Human-in-the-Loop (HITL) |
| :--- | :--- | :--- | :--- | :--- |
| **Fast Loop** (Real-Time In-Vehicle) | `04_edge_decision` → `05_verification` | **< 200 ms** (TTFT) | **Strictly 0.0 KB outbound** (hard-blocked by kill-switch) | Non-blocking voice/HUD reroute confirmation |
| **Slow Sync Loop** (Telemetry & Deltas) | `01_sync` → `02_sensing` → `03_sanitization` → `06_cloud_sync` | 1 s – 5 s (Background) | Gated by `network_status.json`; buffers locally when offline | Optional dashboard delta approval on reconnect |

---

## 5. Data Contracts & Edge Delta Schema

When the local ONNX pipeline spots a hazard (e.g., temporary road construction on Calle de Alcalá), `scrub_and_encode.py` strips all visual frames and emits an OpenLR-style JSON packet under **250 bytes**:

```json
{
  "v": 1,
  "ts": 1766891760,
  "loc": [-3.68834, 40.42028],
  "brg": 82,
  "frc": 2,
  "hz": "WORK_ZONE",
  "spd": 30,
  "cnf": 0.91
}
```
*Payload size: ~115 bytes raw (~198 bytes with envelope/hash) — a **>99.9% bandwidth reduction** compared to uploading raw dashcam video.*

---

## 6. Kill-Switch & Privacy Guarantees

* **Network Kill-Switch Middleware:** FastAPI checks `00_vehicle_context/network_status.json` on every request. When set to `OFFLINE_EDGE`, all outbound HTTP clients (`httpx` / `tomtom-maps-mcp`) raise an immediate local bypass and serve strictly from `01_sync/cached_corridor.geojson` and SQLite.
* **GDPR-by-Design:** Raw video frames exist only in volatile RAM during ONNX inference and are immediately garbage-collected. Only coordinate-bound vector assertions enter `03_sanitization/clean_deltas/`.
* **API Quota Protection:** Pre-caching keeps usage comfortably inside TomTom's free developer tier (200k map tiles/mo, 20k routing/mo, 20k geocoding/mo, 2.5k Snap to Roads/mo).