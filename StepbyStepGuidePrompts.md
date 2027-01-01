# Orbis-Edge Lite | Step-by-step agent prompts
Use with OpenCode or another coding agent in VS Code. Run **one prompt at a time**. After each step: inspect diff, run tests, record results, and type CONTINUE only after PASS. Never alter unrelated working code. Read root `AGENTS.md`, current `STAGE.md` and `CATALOG.md` first. Stop when inputs or licenses are uncertain.

## Prompt 0: Audit and plan only
> Inspect the repository without editing. Read PRD.md, AGENTS.md, the skill file and stage contracts. Report existing files, missing prerequisites, API/licensing assumptions, and smallest next patch. Do not execute network calls. STOP with a checklist.
**Gate:** clear scope and no files changed.

## Prompt 1: Scaffold and fixture
> Create only missing folders and minimal Python/FastAPI/pytest files. Implement a local synthetic Pune-like graph fixture explicitly marked synthetic, simulated EV profile, and health endpoint. Never overwrite existing files. Add .gitignore for .env, logs, cache and video. Write focused tests. STOP after showing diff and commands.
**Gate:** `pytest -q` passes, no secrets committed.

## Prompt 2: Online sync boundary (`01_sync`)
> Implement an interface for permitted TomTom API retrieval and a fixture-only adapter. Record data source, timestamp, license decision and retention rule. Keep live adapter disabled until credentials and terms are confirmed. Convert valid road data to nodes/edges with topology checks, not just a polyline. Update CATALOG.md. STOP.
**Gate:** fixture import and graph integrity tests pass.

## Prompt 3: Deterministic route engine (`04_edge_decision`, `05_verification`)
> Implement Dijkstra/A* on local graph; filter toll edges and incompatible connectors; estimate battery use from configured consumption and distance; enforce 20% reserve; reject missing or stale critical data. Return a typed reason for failure. Do not call Ollama or internet. STOP.
**Gate:** tests for reachable, disconnected, toll-only, low battery, unknown consumption and wrong connector pass.

## Prompt 4: Offline intent parser
> Add an Ollama adapter for qwen2.5:7b with strict JSON schema, allowlisted intents, timeouts, output validation and deterministic fallback form. The model must never generate route geometry or override the validator. Measure TTFT separately from total time. STOP.
**Gate:** invalid output and timeout tests pass without unsafe routes.

## Prompt 5: UI and network mode
> Build a simple MapLibre frontend with simulation label, route polyline, data age, charger details, online/offline toggle and local telemetry. Ensure no external fonts, scripts, tiles or analytics are fetched in OFFLINE_EDGE. Implement backend outbound guard plus independent network isolation test instructions. STOP.
**Gate:** no UI crash and no observed external egress for five offline prompts.

## Prompt 6: Benchmarks and resilience
> Add reproducible benchmark scripts for p50/p95 end-to-end latency, TTFT, peak RAM/VRAM, cache load and egress. Do not hard-code success numbers. Test reconnect, corrupted cache, missing Ollama and empty graph. Generate benchmarks/RESULTS.md from measured output. STOP.
**Gate:** reproducible results with machine/environment and failures documented.

## Prompt 7: Packaging
> Update README with tested Windows commands, architecture, demo script, known limitations, licensing/privacy notes and measured results. Do not claim TomTom affiliation or production navigation safety. Produce a 2-minute demo checklist and clean git diff. STOP.
**Gate:** fresh checkout setup and tests pass.

## P1 only after P0 passes
> Add local ONNX detection on authorized/synthetic clips, stage-local raw event storage, privacy validation, <250-byte target event payload, queued outbox, manual approval and demo-only sync. No real TomTom hazard ingestion without a verified endpoint. STOP after unit/privacy tests.

## Standard agent response format
`Scope | Files changed | Commands run | Tests PASS/FAIL | Measured values | Risks | STOP / awaiting CONTINUE`
