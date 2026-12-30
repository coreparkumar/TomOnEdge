# 05_verification | ICM stage contract
- **Network entitlement:** OFFLINE
- **Allowed inputs:** route candidate, graph, battery and road constraints
- **Allowed outputs:** validated route or typed rejection
- **Validation gate:** Reachability, connector, toll, 20% reserve, stale/unknown-data fail closed
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
