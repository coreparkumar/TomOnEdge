# Orbis-Edge — Update Note

**Repository:** `TomOnEdge/orbis-edge`  
**Author:** Paritosh Kumar  
**Date:** December 28, 2026  
**Target Hardware:** AMD Ryzen 7 7445HS · 16 GB RAM · NVIDIA RTX 4050 (6 GB VRAM) · Windows 64-bit  

---

## Summary of Artifacts Created

### 1. Product Requirements Document (Google Doc & Markdown)
* **Files:** `Orbis-Edge PRD — Local Edge AI Prototype (TomTom MCP & SDK)` (Google Doc) and `PRD.md`
* **Description:** Executive-ready PRD covering strategic alignment with TomTom's 2026 ecosystem (`tomtom-maps-mcp`, `@tomtom-org/maps-sdk-plugin-agent-toolkit` v0.24.2 Public Preview, Orbis Maps), goals/non-goals, functional & non-functional requirements, a 2-minute hackathon demo script, a 7-day sprint plan, and dual-hub visibility for both **TomTom Pune** and **TomTom Madrid**.

### 2. Architecture & Execution Plan
* **`architech.md`:** Detailed **Hybrid Edge-to-Cloud** and **Folder-Agent ICM (Interpretable Context Methodology)** dual-loop architecture specification (adapted from `arXiv:2603.16021` / `RinDig/icm-architect`). Splits execution into a **Fast Loop** (`04_edge_decision` + `05_verification` for sub-200 ms offline EV rerouting) and a **Slow Sync Loop** (`01_sync` → `02_sensing` → `03_sanitization` → `06_cloud_sync` for corridor caching and ~200-byte OpenLR-style JSON hazard deltas).
* **`Plan.md`:** Actionable 7-day implementation schedule from TomTom API/MCP setup and GeoJSON caching through Ollama SLM integration, MapLibre/Agent Toolkit HUD, ONNX hazard detection, benchmarking, and demo outreach.

### 3. Windows Workspace Scaffolder
* **File:** `setup_orbis_edge.bat`
* **Description:** Non-destructive Windows batch script that scaffolds the full `orbis-edge-workspace/` directory layout:
  * **Root Contract:** `AGENTS.md` (resource budgets, offline isolation, GDPR rules, identity wall)
  * **Deterministic Tools (`_tools/`):** Python stubs for `sync_corridor.py`, `scrub_and_encode.py`, `validate_delta.py`, `build_catalog.py`, and isolated `device_map.json`
  * **Vehicle Context (`00_vehicle_context/`):** `telemetry.json` and `network_status.json`
  * **Dual Corridors (`trips/`):** Complete `01_sync/` through `06_cloud_sync/` stage folders, `STAGE.md` definitions, `CATALOG.md` manifests, and placeholder GeoJSON/report files for both **`pune-hinjewadi-to-kothrud`** (live local dead-zone testbed) and **`madrid-centro-to-valencia`** (EU showcase corridor).

### 4. GitHub Profile & Branding Setup
* Ready-to-use `TomOnEdge` GitHub profile README intro (with independent prototype disclaimer) and a quick `.bat` snippet to initialize and push docs to `github.com/TomOnEdge/orbis-edge`.

---

## Next Steps
1. Run `setup_orbis_edge.bat` inside the local repo folder.
2. Implement `_tools/sync_corridor.py` to pull live corridor GeoJSON and EV charger POIs from TomTom Routing / Snap to Roads / MCP.
3. Wire up the FastAPI kill-switch backend (`ONLINE` vs `OFFLINE_EDGE`) and local Ollama SLM (`qwen2.5:3b` / `phi-3.5`).