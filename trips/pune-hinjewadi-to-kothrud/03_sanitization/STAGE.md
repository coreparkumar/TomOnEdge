# 03_sanitization | ICM stage contract
- **Network entitlement:** LOCAL only; P1
- **Allowed inputs:** raw event flags from 02_sensing
- **Allowed outputs:** privacy-reviewed compact event candidates
- **Validation gate:** Strip IDs/media, bound coordinates, validate confidence and size
- **Agent rule:** Read root AGENTS.md. Only touch this stage and explicitly named interfaces. Never expose secrets or unrelated files. Log validation in CATALOG.md; STOP on failure.
