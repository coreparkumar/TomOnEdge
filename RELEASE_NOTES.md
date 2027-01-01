# Orbis-Edge Lite `v0.1.0` — First Public Research MVP

**Release date:** 2027-01-01  
**Tag:** `v0.1.0`  
**Owner:** Paritosh Kumar  
**Status:** Simulation-only, local-first EV navigation & edge AI diagnostics research MVP *(not affiliated with or endorsed by TomTom N.V.; not for real driving)*

---

## Highlights

### 1. Offline-Resilient EV Routing & Fail-Closed Safety
- Restored directed **Dijkstra** pathfinding in `_synthetic_fixture.py` with **20% minimum battery pack reserve**, connector compatibility (`CCS`), toll preference, and fail-closed rejection on `CLOSED` / `UNKNOWN` restrictions and missing energy consumption.
- Added synthetic toll-free bypass **`BP1`** on the Pune corridor (`HI → IC1 → BP1 → IC2 → KA`, **`15.4 km`** vs tolled **`12.8 km`**):
  - At `SOC = 78%`, toll-free requests deterministically reroute via `BP1` (`3.08 kWh`, `70.3%` left).
  - At `SOC = 27%`, the shorter tolled path passes (`20.6%`), while the longer toll-free bypass fails closed (`insufficient_battery_reserve`, `19.3% < 20%`).

### 2. Server-Proxied Live TomTom Maps & Dual-Route Visualization
- Server-side proxy endpoints in `app.py` (`GET /api/online/map-config`, `/api/online/map/tile/{z}/{x}/{y}.png`, `/api/online/route/{corridor}` with `maxAlternatives=1`, and local `/api/corridor/{corridor}/cached` + `/routes-comparison`).
- **`TOMTOM_API_KEY` stays strictly server-side** (never sent to HTML, JS, browser DevTools, or Git).
- Zero-dependency HTML5 `<canvas>` interactive slippy map in both `static/` and Electron `frontend/` — displays **original route (solid cyan→indigo)** and **alternate route (dashed amber, coral-rose when rejected by reserve)** simultaneously with `BP1 (no toll)` marker, legend, Turn-by-Turn list, and graceful `OFFLINE_EDGE` cached GeoJSON fallback.

### 3. Local Edge AI Intent Parsing & Hot-Reloadable Rules
- Wired **live localhost Ollama** (`qwen2.5:7b` on `127.0.0.1:11434`) with NDJSON streaming for real `ttft_ms` / `total_ms` measurement, strict Pydantic `OllamaIntentOutput` (`intent` + `allow_toll` only, `extra="forbid"`), localhost-only guard, and context isolation (excludes `_shared/device_map.json`).
- Added hot-reloadable **`00_vehicle_context/intents.json`** (`GET /api/intents/config`) + live editable prompt bar (`Ask Edge AI` + preset chips) on the HUD.

### 4. Zero-Scroll Modern Neo UI & Support Console
- Unified offline-only **Modern Neo** dark theme across HUD (`/`), Electron (`frontend/`), and Admin Console (`/admin`) — **zero external CDN URLs, fonts, or scripts**.
- Redesigned `/admin` as a **viewport-locked, 0 px outer scroll, 5-view console** (`Dashboard`, `Kill-Switch & Sync`, `Outbox & Reports`, `ICM Validator`, `SLM & Intents`) with grouped left sidebar, live badges, `Alt+1..5` shortcuts, 3×3 ICM grid with filters, editable SLM tester, live `intents.json` viewer, and Windows-safe Markdown report export.

### 5. Folder-Agent ICM Tooling, Packaging & Portfolio Deck
- Implemented all 4 deterministic utilities in `_shared/scripts/`: `sync_corridor.py`, `scrub_and_encode.py` (`245 B` compact PII-scrubbed delta), `validate_delta.py`, and `build_catalog.py`.
- Aligned `AGENTS.md` (`83 → 42` lines), `.agent/skills/orbis-edge/SKILL.md`, and stage `CONTEXT.md` files.
- Added **`Installer.bat`**, `requirements.txt`, `.env.example`, brand **logo & multi-size Windows icon** (`assets/logo.svg`, `assets/icon.png`, `assets/icon.ico`), and **`electron-builder`** packaging configuration (`npm run dist`).
- Added standalone 12-slide **portfolio presentation** (`docs/presentation.html` + `/presentation` route + verified 16:9 widescreen `presentation.pdf`).

---

## Verified Test Evidence (`v0.1.0`)

| Check | Result |
|---|---|
| `python -m pytest test_fixture.py -v` | **20 / 20 PASS** (`0.06 s`) |
| `.venv\Scripts\python.exe test_app.py` | **PASS** (all API & fail-closed contracts) |
| `POST /api/admin/validate-icm` | **8 / 9 PASS** (all P0 checks pass; Madrid GeoJSON deferred P1) |
| `node scripts/security-check.js` | **4 / 4 PASS** (`contextIsolation`, `nodeIntegration`, `enableRemoteModule`, `sandbox`) |
| Live Admin Console (`1280×800`) | **5/5 views, 10/10 buttons PASS**, `0 px` outer scroll, `0` JS errors |
| Live HUD (`OFFLINE_EDGE` + `ONLINE`) | **PASS**, `0` browser requests to `api.tomtom.com`, `0` exposed keys |
| Live Ollama `qwen2.5:7b` (`127.0.0.1:11434`) | Cold: `11,033.6 ms` TTFT / `12,415.0 ms` total · Warm: **`492.1 ms` TTFT / `1,812.8 ms` total** |
| `scrub_and_encode` delta size | **`245 B`** (`<= 250 B` P1 target) |
| `Installer.bat --verify-only --no-pause` | **PASS** (exit `0`) |

---

## Quick Start (Windows)

```bat
git clone https://github.com/coreparkumar/TomOnEdge.git
cd TomOnEdge
Installer.bat
```

Optional flags:
- `Installer.bat --verify-only --no-pause` — verify environment & run tests without installing
- `Installer.bat --skip-ollama` — skip optional Ollama model pull
- `Installer.bat --build-exe` — build standalone portable + NSIS `.exe` installer into `dist\`

Launch:
- `run.bat` — Full stack (Ollama → FastAPI → Electron)
- `backend.bat` — API + Web HUD (`/`) + Admin Console (`/admin`) + Presentation (`/presentation`)
- `frontend.bat` — Electron desktop shell only

---

## Known Limitations & Honest Scope Notes
- **Simulation-only MVP:** No real CAN bus integration, vehicle control, or automotive safety certification.
- **Warm SLM TTFT:** `qwen2.5:7b` warm TTFT (`492.1 ms`) exceeds the aspirational `< 200 ms` target; benchmarking smaller 3B–4B quantized models is planned next.
- **Host-level egress proof:** `OFFLINE_EDGE` HTTP `503` blocking is verified at FastAPI middleware and browser DevTools level; OS-wide firewall/packet capture proof is a follow-up item.
- **OpenLR placeholder:** Sanitized delta JSON uses `loc_fmt: "openlr_style_placeholder"` (not spec-validated binary OpenLR).
- **Madrid corridor & ONNX sensing:** Deferred to P1 after P0 sign-off.
- **Data rights:** Live cached TomTom GeoJSON stays local and uncommitted; verify TomTom developer terms before redistributing third-party map data.
- **Desktop `.exe` auto-start:** Launches a Modern Neo loading screen (`frontend/loading.html`), auto-starts FastAPI from the configured local repo (via `ORBIS_BACKEND_DIR` or `resources/backend-path.txt`), waits for `/api/health`, then opens the full HUD (with standalone Pune synthetic fallback if backend isn't present). Cleanly stops any backend it spawned on quit.

### Release Artifacts (Gitignored in `dist\`)
- `Orbis-Edge-Lite-0.1.0-x64-setup.exe` (`96.11 MB`, NSIS installer) — SHA-256: `4A656A38607DCACDBFAE72E07381D0CE66AA3B4D1CFB5195B8EC4843C993A5A9`
- `Orbis-Edge-Lite-0.1.0-x64-portable.exe` (`88.3 MB`, portable) — SHA-256: `5B4F4D0055BC244DE9916ECEE58CBE0479271CCD2718A99846DAA446E571563F`
