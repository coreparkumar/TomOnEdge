# AGENTS.md | Orbis-Edge global agent contract
Applies to all coding agents and subdirectories unless a narrower `STAGE.md` adds restrictions.

## Mission
Implement PRD.md incrementally as a simulation-only, local-first navigation research MVP. Optimize for small, auditable changes and low token usage.

## Before every change
1. Read PRD.md, this file, `.agent/skills/orbis-edge/SKILL.md`, active stage `STAGE.md`, and `CATALOG.md`.
2. Inspect current git diff and relevant tests; propose one small patch and exact files.
3. Do not proceed past an exit gate without user `CONTINUE`.

## Immutable boundaries
- No secrets in prompts, commits or logs; use `.env` and redaction.
- No raw dashcam images, license plates, faces or persistent vehicle identifiers in cloud sync.
- `OFFLINE_EDGE` means **zero external egress**, including browser assets, Ollama downloads, telemetry and third-party SDKs; localhost is allowed.
- LLM extracts intent only. Deterministic routing and battery/safety validation cannot be bypassed.
- Reject unknown or stale road constraints; mark all guidance simulation-only.
- Never modify unrelated files or delete user data. Do not silently install packages or make network calls.
- Verify data rights before caching or distributing TomTom content. Synthetic fixtures must be labeled.
- No official TomTom hazard-upload integration without verified documentation and permission.

## Stage access
`01_sync`: online only with permission; writes normalized cache and manifest.
`02_sensing`: local authorized video only (P1); raw events never leave stage.
`03_sanitization`: local privacy filter (P1); approved events only.
`04_edge_decision`: no external network; reads sanitized cache and vehicle context; outputs intent + route candidate.
`05_verification`: no external network; validates topology, battery, restrictions, schema and freshness.
`06_cloud_sync`: online only, approved payloads, demo endpoint only (P1).

## Engineering workflow
- Keep tool calls minimal and stage-scoped; prefer Python utilities over LLM computation.
- Define typed contracts and tests before integration.
- Run focused tests then regression suite; record actual measurements, not estimates.
- Update CATALOG.md only for validated stage outputs.
- End every step with `Scope | Files changed | Tests | Risks | STOP`, and wait for CONTINUE.
