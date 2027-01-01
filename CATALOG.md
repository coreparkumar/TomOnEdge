# Orbis-Edge Lite | Root CATALOG

Updated UTC: 2027-01-01T03:14:31Z

| Corridor / Area | Status | Evidence | Known Gaps |
|---|---|---|---|
| `trips/pune-hinjewadi-to-kothrud` | P0 fixture + scripts + API PASS | `pytest test_fixture.py` (17/17); `test_app.py` PASS; `validate-icm` (8/9); Admin UI (10/10 buttons) | Host-level egress capture and live Ollama inference pending |
| `trips/madrid-centro-to-valencia` | Deferred P1 | Corridor skeleton only | Empty `cached_corridor.geojson`; unimplemented scripts |
| Backend (`app.py`) | Hardened P0 MVP | `test_app.py` PASS (HTTP `503` on `/api/online/*` & `ping-tomtom` offline, fail-closed routing) | `app_minimal.py` is an outdated duplicate; live Ollama call not yet wired |
| Electron & UI (`electron/main.js`, `frontend/`, `static/`) | Offline-safe assets verified | `node --check` PASS; `security-check.js` 4/4; zero external CDN URLs | Live Electron visual smoke test pending |
| Config & Batch (`backend.bat`, `frontend.bat`, `.env`, `.vscode/mcp.json`) | Fixed | `.env` key renamed to `TOMTOM_API_KEY` (`key_loaded: true`); `LISTENING` + `tokens=5` fixed | Untracked root scratch scripts/logs awaiting user cleanup decision |

See [trips/pune-hinjewadi-to-kothrud/CATALOG.md](trips/pune-hinjewadi-to-kothrud/CATALOG.md) for per-stage Pune details.
