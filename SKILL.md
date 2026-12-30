---
name: orbis-edge-icm
description: Stage-scoped, offline-safe implementation workflow for Orbis-Edge Lite using Folder-Agent ICM, FastAPI, local routing and Ollama.
---
# Orbis-Edge ICM skill

## Trigger
Use when implementing, debugging, testing or documenting the Orbis-Edge repository. This is a repository-local coding-agent skill, not an installed Copilot system skill.

## Procedure
1. Read `PRD.md`, root `AGENTS.md`, `StepbyStepGuidePrompts.md`, relevant `STAGE.md`, and trip `CATALOG.md`.
2. Identify active stage, permitted inputs/outputs and network entitlement.
3. Inspect git status; choose the smallest reversible patch.
4. Implement deterministic data processing and tests before model or UI integration.
5. Run stage acceptance tests, verify offline egress and record actual resource metrics where applicable.
6. Update `CATALOG.md` with output paths, timestamps, checksums and PASS/FAIL evidence.
7. Report concise diff summary, test evidence, limitations and STOP for user approval.

## Refusal / stop conditions
Missing source rights, missing graph topology, invalid battery assumptions, privacy uncertainty, unverified sync destination, unexpected network traffic, or failed safety tests. Do not claim successful benchmarks without measured logs.

## Output template
`Stage | Objective | Files changed | Tests | Measurements | Open risks | STOP / CONTINUE needed`
