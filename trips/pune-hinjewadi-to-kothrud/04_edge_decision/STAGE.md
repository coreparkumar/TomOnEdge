# 04_edge_decision | ICM stage contract
- **Network entitlement:** OFFLINE, localhost Ollama permitted
- **Allowed inputs:** vehicle state, cached graph, validated intent
- **Allowed outputs:** route candidates and timing
- **Validation gate:** Strict JSON intent, deterministic graph search, no external requests
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
