# AGENTS.md | Orbis-Edge Global Agent Contract

Applies to all coding agents and subdirectories unless a narrower stage `CONTEXT.md` adds restrictions.

## Mission & ICM Value
Implement [PRD.md](PRD.md) incrementally as a simulation-only, local-first EV navigation research MVP using **Folder-Agent ICM**: load only `PRD.md`, this file, the active stage `CONTEXT.md`, and `CATALOG.md` to keep changes small, auditable, low-token, and strictly isolated between stable rules/scripts and per-trip artifacts.

## Before every change
1. Read `PRD.md`, this file, `.agent/skills/orbis-edge/SKILL.md`, active stage `CONTEXT.md`, and relevant `CATALOG.md`.
2. Inspect `git diff` / `git status` and relevant tests; propose one small reversible patch.
3. Do not proceed past an exit gate without user `CONTINUE`.

## Immutable boundaries
- **Secrets:** Never print, log, commit, or return raw `TOMTOM_API_KEY` (only `key_loaded` and `key_length`). Keep `.env` gitignored.
- **Privacy:** No raw dashcam images, license plates, faces, or persistent vehicle identifiers in cloud sync.
- **Offline Kill-Switch:** `OFFLINE_EDGE` means **zero external egress** (including CDN assets, Ollama downloads, telemetry, third-party SDKs); localhost is allowed. `/api/online/*` and `/api/admin/ping-tomtom` must return HTTP `503` with `0.0 KB` egress in `OFFLINE_EDGE`.
- **Context Isolation:** Never inject `_shared/device_map.json` or raw multi-megabyte captures into LLM prompts.
- **Deterministic Safety:** LLM extracts intent only; deterministic routing (`_synthetic_fixture.py`) and battery/restriction validation cannot be bypassed. Fail closed on unknown/stale constraints and mark all guidance `simulation_only`.
- **Rights & Scope:** Do not silently install packages, delete user data, or make external network calls. Synthetic fixtures must be explicitly labeled. No TomTom hazard-upload integration without verified docs and permission.

## Stage Routing Table (Folder-Agent ICM)
- `00_vehicle_context/` — vehicle profile & static mode config (`telemetry.json`, `network_status.json`)
- `trips/<corridor>/01_sync/` — online-only (with permission) cached GeoJSON routes & chargers (`_shared/scripts/sync_corridor.py`)
- `trips/<corridor>/02_sensing/` — local authorized video only (P1); raw events never leave stage
- `trips/<corridor>/03_sanitization/` — local privacy filter (P1; `_shared/scripts/scrub_and_encode.py`)
- `trips/<corridor>/04_edge_decision/` — zero network; P0 reads `_synthetic_fixture.py` + `00_vehicle_context/` (P1 adds `clean_deltas/`); outputs intent + route candidate JSON
- `trips/<corridor>/05_verification/` — zero network; validates topology, battery, restrictions, schema, freshness, and byte budget (`_shared/scripts/validate_delta.py`, target `<= 500 B`)
- `trips/<corridor>/06_cloud_sync/outbox/` — reconnect-only approved anonymized payloads (P1 demo endpoint only)
- Active corridors: `pune-hinjewadi-to-kothrud` (P0), `madrid-centro-to-valencia` (P1)

## Tech Stack, Model & Endpoints
- **Backend:** FastAPI (`app.py`, `app:app`) on `http://127.0.0.1:8000` (use `@app.get`, `@app.post`, or `@app.api_route` — never Flask `@app.route`)
- **Frontend:** Electron (`electron/main.js`, `frontend/index.html`) + zero-build HUD (`static/index.html`) & Admin Dashboard (`/admin` -> `static/admin.html`)
- **Local LLM:** Ollama on `http://127.0.0.1:11434`, active model via `OLLAMA_MODEL` in `.env` (default `qwen2.5:7b`; target 6 GB VRAM ceiling, sub-200ms TTFT where feasible)
- **Orchestration:** `run.bat`, `backend.bat`, `frontend.bat`
- **Core Routes:** `/`, `/admin`, `/health`, `/api/health`, `/v1/models`, `/api/intent`, `/api/route`, `/api/mode`, `/api/admin/mode`, `/api/admin/kill-switch-state`, `/api/admin/health-check`, `/api/admin/ping-tomtom`, `/api/admin/run-kill-switch-matrix`, `/api/admin/validate-icm`, `/api/admin/test-slm`, `/api/admin/outbox-check`, `/api/admin/export-report`
- **UI Honesty:** Zero `undefined` cards or false-green summaries on failed API responses in `static/admin.html`.

## Workflow & Canonical Output Template
- Prefer Python scripts under `_shared/scripts/` for mechanical work (sync, scrubbing, byte-budget validation, catalog generation).
- Run focused tests then regression checks; update `CATALOG.md` only for validated outputs with real measurements and checksums.
- End every step with: `Scope | Files changed | Tests | Risks | STOP / CONTINUE needed`
