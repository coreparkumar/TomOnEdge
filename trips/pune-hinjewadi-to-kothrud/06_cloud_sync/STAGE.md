# 06_cloud_sync | ICM stage contract
- **Network entitlement:** ONLINE only after approval; P1
- **Allowed inputs:** approved sanitized outbox entries
- **Allowed outputs:** demo endpoint delivery receipts
- **Validation gate:** No real TomTom hazard upload; retry idempotently and retain audit trail
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
