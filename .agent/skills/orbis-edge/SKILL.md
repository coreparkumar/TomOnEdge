---
name: orbis-edge-icm
description: Stage-scoped, offline-safe implementation workflow for Orbis-Edge Lite using Folder-Agent ICM, FastAPI, local routing, and Ollama.
---
# Orbis-Edge ICM Skill

## Trigger
Use when implementing, debugging, testing, or documenting the Orbis-Edge repository. This is a repository-local coding-agent skill.

## Why ICM Helps Here
- **Low token usage:** Load only `PRD.md`, root `AGENTS.md`, the active stage's `CONTEXT.md`, and `CATALOG.md` instead of scanning the entire repo.
- **Boundary safety:** Separates stable workflow rules/scripts (`_shared/scripts/`, `AGENTS.md`) from per-trip artifacts (`trips/<corridor>/`).
- **Auditable checkpoints:** `CATALOG.md` checksums and `STOP / CONTINUE` gates keep changes small, reversible, and resumable across sessions.

## Procedure
1. Read `PRD.md`, root `AGENTS.md`, relevant stage `CONTEXT.md`, and `CATALOG.md` (plus `StepbyStepGuidePrompts.md` when following milestone prompts).
2. Identify the active stage (P0 vs P1), permitted inputs/outputs, and network entitlement (`OFFLINE_EDGE` vs `ONLINE`).
3. Inspect `git status` / `git diff`; choose the smallest reversible patch.
4. Implement deterministic data processing and unit tests before model or UI integration.
5. Run stage acceptance tests, verify zero egress in `OFFLINE_EDGE`, and record actual measurements (not estimates).
6. Update `CATALOG.md` with output paths, UTC timestamps, SHA-256 checksums, and PASS/FAIL evidence.
7. Report concise diff summary, test evidence, open risks, and STOP for user approval.

## Refusal / Stop Conditions
Missing source rights, missing graph topology, invalid battery assumptions, privacy uncertainty, unverified sync destination, unexpected external network traffic, or failed safety tests. Never claim passing benchmarks without measured logs.

## Local Ollama + FastAPI + Electron Pattern
- Keep Electron hardened (`contextIsolation: true`, `nodeIntegration: false`, `enableRemoteModule: false`, `sandbox: true`), validated by `node scripts/security-check.js`.
- Keep startup batch scripts root-relative (`cd /d "%~dp0"`), use `GEQ` (not `ge`), avoid unescaped parentheses inside `if (...)` blocks, use `nul` (not `/dev/null`), and use `call` for nested `.bat` files.
- Use `run.bat` for full startup (Ollama -> Backend -> Electron), `backend.bat` for API-only dev, and `frontend.bat` for Electron-only dev.
- Configure the model via `OLLAMA_MODEL` in `.env` (default `qwen2.5:7b`).

## Validation & Testing Checklist
- Syntax: `python -m py_compile app.py _synthetic_fixture.py tomtom_adapter.py`
- Unit & API tests: `python -m pytest test_fixture.py -q` and `.venv\Scripts\python.exe test_app.py`
- Electron hardening: `node scripts/security-check.js` and `node --check electron/main.js`
- Admin Dashboard & kill-switch matrix: `http://127.0.0.1:8000/admin` (confirm HTTP `503` in `OFFLINE_EDGE`, zero `undefined` cards, honest ICM status)
- Offline end-to-end check (zero external CDN URLs and host-level egress capture) before milestone commits.
- Optional online TomTom MCP check (`https://mcp.tomtom.com/maps?apps=false` with `TOMTOM_API_KEY` from `.env`) only when explicitly permitted and terms are verified.

## Output Template
Matches root `AGENTS.md`:
`Scope | Files changed | Tests | Risks | STOP / CONTINUE needed`
