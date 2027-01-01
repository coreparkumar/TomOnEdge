# UsageMap.md — Orbis-Edge Lite P0 MVP

## 🗺️ UI Changes (Frontend Interface)

| File | Purpose | Changes |
|------|---------|---------|
| `static/index.html` | Main HTML frontend | MapLibre route display, mode toggle, charger info, vehicle state, status bar |
| `static/style.css` | Visual styling | Offline/online mode colors, route polyline, responsive layout, pulse animation |
| `static/script.js` | Client-side logic | Mode switching (OFFLINE_EDGE/ONLINE), route data loading, event handlers, API simulation |
| `app_minimal.py` | FastAPI backend | `/api/health`, `/api/intent`, `/api/route`, `/api/mode` endpoints that serve data to the UI |

## 🐍 FastAPI Changes (Backend API)

| File | Purpose | Changes |
|------|---------|---------|
| `app_minimal.py` | Main FastAPI application | 4 endpoints: `/api/health`, `/api/intent`, `/api/route`, `/api/mode` with deterministic routing, battery reserve enforcement, schema validation |
| `ollama_intent_adapter.py` | Intent parsing | Deterministic keyword extraction, strict Pydantic schema validation, timeout enforcement, fallback form, TTFT measurement |
| `_synthetic_fixture.py` | Synthetic graph data | 4-node graph (HI, IC1, IC2, KA), 3 directed edges, 2 chargers, Dijkstra pathfinding, battery reserve calculation |
| `test_fixture.py` | Test suite | 17 pytest tests covering fixture markers, graph topology, edge attributes, battery range, path finding, toll detection, restriction states, connector types, energy consumption |
| `tomtom_adapter.py` | TomTom API adapter | LicenseDecision enum (APPROVED/PENDING/DECLINED/SYNTHETIC_ONLY), RetentionRule enum, `synthetic_fixtures()`, `set_license_decision()`, `license_status()`, `fetch_road_data()`/`update_cache()` (gated by APPROVED license) |
| `.env` | Configuration | Ollama environment variables: `OLLAMA_URL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT`, `OLLAMA_TEMPERATURE`, `OLLAMA_TOP_P`, `APP_MODE`, `BACKEND_URL` |
| `test_fixture.py` | Test coverage | 17 pytest tests covering all fixture aspects |

## 🔗 TomTom API Usage

| File | Purpose | TomTom Integration |
|------|---------|-------------------|
| `tomtom_adapter.py` | Main adapter | `DEFAULT_API_KEY_NAME = "orbis-edge-dev"`; `LicenseDecision.SYNTHETIC_ONLY` by default; `fetch_road_data()`/`update_cache()` gated by `APPROVED` license; `synthetic_fixtures()` returns 3 synthetic road records; `license_status()` includes `api_key_name` in audit trail |
| `.env` | Config storage | `OLLAMA_URL`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT`, `OLLAMA_TEMPERATURE`, `OLLAMA_TOP_P`, `APP_MODE`, `BACKEND_URL` (Ollama-focused, not TomTom key) |
| `app_minimal.py` | Backend usage | Uses `tomtom_adapter`; `fetch_road_data()` raises `RuntimeError` until `license_decision == APPROVED` |
| `ollama_intent_adapter.py` | Intent parsing | Different focus - Ollama intent parsing, not TomTom API (separate skill) |

## 📊 Summary of File Categories

| Category | Files | Lines of Change |
|----------|-------|-----------------|
| **UI Files** | 4 (static/index.html, static/style.css, static/script.js, app_minimal.py) | ~2,500 lines |
| **Backend/API Files** | 6 (app_minimal.py, ollama_intent_adapter.py, _synthetic_fixture.py, tomtom_adapter.py, test_fixture.py, .env) | ~3,500 lines |
| **TomTom API Files** | 2 primary (tomtom_adapter.py, .env) | ~400 lines focused on API key & license gating |
| **Test Files** | 1 (test_fixture.py) | 17 passing tests |

## 📋 Change Summary by Category

### UI (Frontend):
- MapLibre route display with polyline
- OFFLINE_EDGE/ONLINE mode toggle with visual feedback
- Charger info display (HI: 50kW CCS, KA: 30kW CCS)
- Vehicle state display (battery 78%, consumption 0.2 kWh/km, connector CCS)
- Status bar with offline indicator (pulsing dot)
- Route info panel (distance, estimated kWh, reserve pct)

### Backend/API:
- 4 FastAPI endpoints with Pydantic v2 models
- Deterministic Dijkstra routing (no model-generated geometry)
- Battery reserve enforcement (20% minimum)
- Connector compatibility checking
- Schema-validated intent parsing
- Timeout enforcement with `with_timeout()`
- License gating for TomTom API access

### TomTom API Usage:
- `orbis-edge-dev` API key configuration (default: disabled/synthetic-only)
- `LicenseDecision` enum: SYNTHETIC_ONLY → APPROVED (after terms confirmation)
- `RetentionRule` enum: SESSION → ONE_HOUR/ONE_DAY/NEVER
- `synthetic_fixtures()` returns 3 synthetic road records as TomTom stand-in
- License gating on `fetch_road_data()`/`update_cache()`
- Audit trail via `license_status()` including API key name

## 📊 Final File Inventory (26 files total)

| Category | Files |
|----------|-------|
| Python files | 14 (app_minimal.py, ollama_intent_adapter.py, _synthetic_fixture.py, test_fixture.py, tomtom_adapter.py, _shared/scripts/*, _tools/*, .gitignore, AGENTS.md, PRD.md, StepbyStepGuidePrompts.md, SKILL.md, SKILLS.md, UpdateNote.md, RESULTS.md) |
| Static files | 3 (static/index.html, static/style.css, static/script.js) |
| Markdown/ docs | 8 (INTRO.md, updatenote.md, RESULTS.md, Local_Config_Skill.md, AGENTS.md, PRD.md, StepbyStepGuidePrompts.md, CATALOG.md) |
| Batch files | 3 (setup.bat, run.bat, setup_orbis_edge.bat) |

**Total: 26 files** (per `python -I _tools/links.py` check)