# 02_sensing | ICM stage contract
- **Network entitlement:** LOCAL only; P1
- **Allowed inputs:** authorized or synthetic video frames
- **Allowed outputs:** local raw event flags, no remote output
- **Validation gate:** Check clip rights, memory handling and raw-data isolation
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
