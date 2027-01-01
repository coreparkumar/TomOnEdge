# 04_edge_decision (ZERO NETWORK, P1)

**Network entitlement:** Zero external egress (`localhost` Ollama allowed; `_shared/device_map.json` excluded from prompts).

**What it reads (inputs):** Local fixture/cache and `../../00_vehicle_context/` (plus optional local Ollama `OLLAMA_MODEL`, default `qwen2.5:7b` for intent extraction only). P1 adds `../03_sanitization/clean_deltas/`.

**What it does (process):** Parse constrained intent (with deterministic fallback) and compute deterministic EV route candidates enforcing 20% minimum reserve, connector match, toll preference, and restriction checks.

**What it writes (outputs):** Route candidate JSON (and optional P1 reroute artifact under `reroutes/`).

## Check
Confirm deterministic validation cannot be bypassed, all guidance is marked `simulation_only: true`, unknown/stale data fails closed, and zero external egress occurs.
