# Orbis-Edge Lite
**Offline-resilient EV navigation intelligence | independent TomTom ecosystem portfolio prototype**

Status: **planned MVP**. No performance, GDPR, or production-safety claims have been verified.

## What it demonstrates
A simulated Pune EV trip starts online, caches a licensed/fixture corridor, then switches to `OFFLINE_EDGE`. A local Qwen2.5 3B intent parser interprets a charging request; a deterministic graph router checks reachability, toll preference, connector type and 20% battery reserve. MapLibre displays a simulation-only route. Future work adds hazard delta sync and a Madrid corridor.

## Stack
Python 3.11+, FastAPI, SQLite, Ollama (`qwen2.5:7b`), NetworkX (initial prototype), MapLibre GL, pytest. Optional TomTom developer APIs and MCP when verified. Target Windows laptop: Ryzen 7 7445HS, 16 GB RAM, RTX 4050 6 GB VRAM.

## Repository map
```text
AGENTS.md                    # global coding-agent contract
.agent/skills/orbis-edge/SKILL.md
_tools/                      # deterministic import/validate/benchmark scripts
backend/                     # FastAPI, graph routing, intent parsing
frontend/                    # MapLibre UI
00_vehicle_context/          # simulated vehicle profile, network mode
trips/pune-hinjewadi-to-kothrud/
  CATALOG.md
  01_sync/STAGE.md
  02_sensing/STAGE.md          # P1
  03_sanitization/STAGE.md     # P1
  04_edge_decision/STAGE.md
  05_verification/STAGE.md
  06_cloud_sync/STAGE.md       # P1
fixtures/                    # synthetic graph, chargers, tests
benchmarks/                  # actual measurements only
```

## Developer quick start (after implementation)
1. Install Python 3.11+, Node.js LTS, Git, and Ollama. Confirm local versions.
2. Copy `.env.example` to `.env`; add a TomTom key only if using approved live APIs. Never commit it.
3. `python -m venv .venv` then activate `.venv` in your terminal.
4. `pip install -r requirements.txt`; `ollama pull qwen2.5:7b`.
5. `pytest -q`; start backend with `uvicorn backend.main:app --reload`.
6. In `frontend/`, run `npm install` and `npm run dev` once package scripts exist.
7. Start in synthetic fixture mode. Switch offline and run five requests; record egress independently of UI.

These are intended commands for the planned repository; source code and dependency files still need implementation.

## Demo proof
- Show online fixture/API import and cache provenance.
- Disable external connectivity, parse a request, and compute a battery-safe route.
- Show an unreachable-route rejection.
- Record p50/p95 latency, TTFT, peak memory and actual outbound traffic.
- Restore online mode without losing local route state.

## Safety, data, and attribution
Do not use for driving. Do not publish licensed TomTom map data or raw video without permission. A demo event queue does not imply an official TomTom ingestion endpoint. Project is not affiliated with or endorsed by TomTom N.V.

See [PRD](PRD.md), [step-by-step prompts](StepbyStepGuidePrompts.md), and [agent contract](AGENTS.md).
