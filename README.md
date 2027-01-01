<p align="center">
  <img src="assets/logo.svg" alt="Orbis-Edge Lite Logo" width="112" height="112" />
</p>

<h1 align="center">Orbis-Edge Lite</h1>

<p align="center">
  <strong>Offline-resilient EV navigation intelligence &amp; diagnostics co-pilot</strong><br />
  Orbis-Edge explores a cost-conscious approach to navigation intelligence: lightweight local AI for understanding, deterministic Python algorithms for decisions, and cloud APIs for authoritative data, with offline resilience built into the architecture.
</p>

<p align="center">
  <img alt="Release" src="https://img.shields.io/badge/release-v0.1.0-22d3ee?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/pytest-20%2F20%20pass-34d399?style=flat-square" />
  <img alt="ICM" src="https://img.shields.io/badge/ICM-8%2F9%20P0%20pass-34d399?style=flat-square" />
  <img alt="Electron" src="https://img.shields.io/badge/electron%20security-4%2F4-6366f1?style=flat-square" />
  <img alt="Mode" src="https://img.shields.io/badge/default-OFFLINE__EDGE-fbbf24?style=flat-square" />
</p>

> **Disclaimer:** Simulation-only research MVP. **Not for real driving.** Not affiliated with or endorsed by TomTom N.V. Do not redistribute cached third-party map data without confirming applicable terms.

---

## Key Features
- **Deterministic Offline Routing (`_synthetic_fixture.py`):** Directed Dijkstra search over the Pune Hinjewadi–Kothrud synthetic corridor with **`BP1` toll-free bypass** (`12.8 km` tolled vs `15.4 km` toll-free), **20% minimum pack reserve**, connector matching (`CCS`), and fail-closed rejection on `CLOSED`/`UNKNOWN` restrictions or missing consumption.
- **Dual-Route Interactive Map (`static/`, `frontend/`):** Zero-dependency HTML5 `<canvas>` slippy map showing **original route (solid cyan→indigo)** and **alternate route (dashed amber; coral-rose when rejected by reserve)** simultaneously. Proxies live TomTom dark raster tiles & `calculateRoute` (`maxAlternatives=1`) server-side in `ONLINE` mode — **`TOMTOM_API_KEY` never reaches the browser**.
- **Local Edge AI Intent Parsing (`ollama_intent_adapter.py`):** Streaming localhost Ollama (`qwen2.5:7b` on `127.0.0.1:11434`) with strict Pydantic validation (`intent` + `allow_toll` only, `extra="forbid"`), context isolation (excludes `_shared/device_map.json`), automatic deterministic fallback, and hot-reloadable rules in `00_vehicle_context/intents.json`.
- **Zero-Scroll 5-View Admin Console (`/admin`):** Viewport-locked Modern Neo diagnostics console (`Dashboard`, `Kill-Switch & Sync`, `Outbox & Reports`, `ICM Validator`, `SLM & Intents`) with `Alt+1..5` shortcuts, live badges, editable SLM tester, `intents.json` viewer, and Markdown report export.
- **Hardened Electron Shell (`electron/main.js`):** `contextIsolation: true`, `nodeIntegration: false`, `enableRemoteModule: false`, `sandbox: true` (validated by `scripts/security-check.js`).
- **Folder-Agent ICM Tooling (`_shared/scripts/`):** `sync_corridor.py`, `scrub_and_encode.py` (`245 B` PII-scrubbed delta), `validate_delta.py`, and `build_catalog.py`.

---

## Quick Start (Windows)

```bat
git clone https://github.com/coreparkumar/TomOnEdge.git
cd TomOnEdge
Installer.bat
```

| Command | Description |
|---|---|
| `Installer.bat` | Full idempotent setup (`.venv`, `requirements.txt`, `.env`, Electron + security check, P0 artifacts, tests, optional Ollama pull / shortcut / `.exe`) |
| `Installer.bat --verify-only --no-pause` | Verify prerequisites & run automated tests |
| `Installer.bat --build-exe` | Build standalone Windows portable + NSIS `.exe` into `dist\` |
| `run.bat` | Start full stack: Ollama → FastAPI → Electron |
| `backend.bat` | Start FastAPI server only (`/`, `/admin`, `/presentation`, `/docs`) |
| `frontend.bat` | Start Electron desktop shell only |

Configure optional secrets in `.env` (copied automatically from `.env.example`, never committed).

---

## Verified Results (`v0.1.0`)

| Check | Result |
|---|---|
| `python -m pytest test_fixture.py -v` | **20 / 20 PASS** (`0.06 s`) |
| `.venv\Scripts\python.exe test_app.py` | **PASS** |
| `POST /api/admin/validate-icm` | **8 / 9 PASS** (Madrid GeoJSON deferred P1) |
| `node scripts/security-check.js` | **4 / 4 PASS** |
| Admin Console (`1280×800`) | **5/5 views, 10/10 buttons PASS**, `0 px` outer scroll |
| Live `qwen2.5:7b` (`127.0.0.1:11434`) | Cold: `11.0 s` TTFT · Warm: **`492.1 ms` TTFT / `1.81 s` total** |
| `scrub_and_encode` delta budget | **`245 B`** (`<= 250 B` P1 target) |

---

## Repository Map

```text
app.py                       # FastAPI backend, HTTP 503 kill-switch & TomTom proxy
_synthetic_fixture.py        # Directed Pune graph, BP1 bypass & fail-closed checks
ollama_intent_adapter.py     # Streaming localhost Ollama + hot-reload intents.json
tomtom_adapter.py            # License-gated TomTom fixture adapter
00_vehicle_context/          # telemetry.json, network_status.json, intents.json
_shared/scripts/             # sync_corridor, scrub_and_encode, validate_delta, build_catalog
electron/main.js             # Hardened Electron desktop shell
frontend/ & static/          # Modern Neo HUD, interactive map & 5-view /admin console
assets/                      # logo.svg, icon.png, icon.ico
docs/presentation.html       # 12-slide offline portfolio presentation (+ presentation.pdf)
Installer.bat                # Windows 1-click installer & .exe packager
RELEASE_NOTES.md             # v0.1.0 release notes
AGENTS.md / PRD.md           # Global agent contract & MVP specification
```

---

## Documentation
- [Live GitHub Pages Showcase](https://coreparkumar.github.io/TomOnEdge/) *(enable Settings → Pages → `main` / `/docs`)*
- [Release Notes (`v0.1.0`)](RELEASE_NOTES.md)
- [Portfolio Presentation (PDF)](presentation.pdf) & [Interactive HTML Deck](docs/presentation.html)
- [PRD](PRD.md) · [Agent Contract](AGENTS.md) · [Root CATALOG](CATALOG.md) · [Benchmark Notes](RESULTS.md)
