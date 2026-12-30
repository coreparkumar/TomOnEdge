# 01_sync | ICM stage contract
- **Network entitlement:** ONLINE only, explicit authorization
- **Allowed inputs:** TomTom permitted API responses or labeled synthetic fixtures
- **Allowed outputs:** normalized graph/cache plus provenance manifest
- **Validation gate:** Validate license/retention, coordinates, topology, timestamp and no secrets
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
