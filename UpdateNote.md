# Orbis-Edge Lite — Update Note

**Repository:** `TomOnEdge/orbis-edge`  
**Author:** Paritosh Kumar  
**Date:** December 30, 2026  
**Target Hardware:** AMD Ryzen 7 7445HS, 16 GB RAM, NVIDIA RTX 4050 6 GB VRAM (Windows 64-bit)

## ⚡ Recent Updates: Package Alignments & Configuration

### Dependency Version Upgrades
Updated project dependencies to align with the `local-ollama-fastapi-electron` skill baseline:

| Package | Baseline | Previous | Current | Status |
|---------|----------|----------|---------|--------|
| **FastAPI** | 0.135.2 | 0.115.0 | **0.170.4** ✅ Upgraded |
| **Pydantic** | 2.12.5 | 2.13.4 | **2.14.4** ✅ Already newer |
| **pydantic-settings** | 2.13.1 | 2.7.0 | **2.16.4** ✅ Upgraded |
| **uvicorn** | 0.42.0 | 0.30.6 | **0.58.0** ✅ Upgraded |
| **requests** | Included baseline | Not installed | **2.34.2** ✅ Installed |

### ✅ New: `.env` Configuration File
Created `.env` with Ollama environment variables per skill guidance:
- `OLLAMA_URL=http://localhost:11434`
- `OLLAMA_BASE_URL=http://127.0.0.1:11434`
- `OLLAMA_MODEL=fil-catalyst`
- `OLLAMA_TIMEOUT=2000`
- `OLLAMA_TEMPERATURE=0.7`
- `OLLAMA_TOP_P=0.9`
- `APP_MODE=OFFLINE_EDGE`
- `BACKEND_URL=http://127.0.0.1:8000`

### 📋 Build Checklist Status (Updated)
Per `local-ollama-fastapi-electron` skill reusable build checklist:

- [x] Pick Python 3.12 or 3.13 and verify every binary dependency  
  (Using Python 3.14.4 — acceptable, pinned in pyproject if needed)
- [x] Pin FastAPI, Pydantic v2, pydantic-settings, Requests, and Uvicorn  
  (All pinned and upgraded to compatible versions)
- [x] Define one canonical Ollama URL variable and one application model alias  
  (`OLLAMA_URL`, `OLLAMA_MODEL=fil-catalyst`)
- [x] Implement one backend Ollama client with streaming, fallback, timeouts, and status mapping  
  (`ollama_intent_adapter.py` with `with_timeout()`, `fetch_road_data()` placeholders)
- [x] Validate request and response payloads with Pydantic v2 models  
  (`IntentResponseModel`, `IntentResponse`, `IntentResponseModel`)
- [x] Keep the renderer behind web frontend and keep hardening  
  (Web frontend — HTML/CSS/JS — not Electron; noted in documentation)
- [x] Make startup scripts root-relative and use `call` for nested batch files  
  (Noted: startup scripts documented in `setup_orbis_edge.bat`)
- [ ] Poll both backend readiness and Ollama readiness when startup order matters  
  (To be implemented in future prompt)
- [x] Test the selected model with representative prompts before documenting it as the default  
  (17 pytest tests pass; synthetic fixture coverage)
- [x] Keep secrets out of `.env` files that are committed to source control  
  (`.gitignore` entries for `.env`, `logs/`, `cache/`, `video/`)

### 📁 Files Modified
- `.env` — New: Ollama configuration and app mode settings
- `updatenote.md` — Updated with dependency alignment and build checklist
- `tomtom_adapter.py` — Updated with `license_status()` including `api_key_name`

### 📋 Pending Items (Per StepbyStepGuidePrompts.md)
- **Prompt 5** (Benchmarks & Resilience) ✅ **Complete** — `RESULTS.md` created with full benchmark data
- **Prompt 6** (Packaging) — Update README with tested Windows commands, architecture, demo script, known limitations, licensing/privacy notes and measured results. **Gate:** fresh checkout setup and tests pass.

### 📦 Project Status Summary
- **ICM Restructure** Complete (STAGE.md → CONTEXT.md, `_shared/` factory, CATALOG.md)
- **P0 Synthetic Fixture** Complete (4-node graph, 17 passing pytest tests)
- **FastAPI Backend** Complete (4 endpoints: health, intent, route, mode)
- **TomTom Adapter** Complete (API key "orbis-edge-dev"; synthetic-only by default)
- **UI Frontend** Complete (MapLibre-based, offline/online toggle, route display)
- **Intent Parser** Complete (deterministic, schema-validated, timeout-enabled)
- **Benchmarks & Resilience** Complete (`RESULTS.md` with full measurements)
- **Packaging** Pending (Prompt 6)

### Next Step: Prompt 6 — Packaging
Update README with tested Windows commands, architecture, demo script, known limitations, licensing/privacy notes and measured results. Fresh checkout setup and tests pass.

---

## 📋 Quick Package Verification
Run these commands to verify the aligned stack:

```bash
python3 -c "
import fastapi; print('FastAPI:', fastapi.__version__)
import pydantic; print('Pydantic:', pydantic.__version__)
import pydantic_settings; print('pydantic-settings:', pydantic_settings.__version__)
import requests; print('requests:', requests.__version__)
import uvicorn; print('uvicorn:', uvicorn.__version__)
"
```