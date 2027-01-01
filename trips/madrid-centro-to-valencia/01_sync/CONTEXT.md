# 01_sync (ONLINE ONLY, license-gated, P1)

**Network entitlement:** Online only with explicit permission and verified TomTom terms (`OFFLINE_EDGE` blocks sync).

**What it reads (inputs):** External TomTom Maps MCP / approved APIs via `_shared/scripts/sync_corridor.py` (or labeled synthetic fixtures from `tomtom_adapter.py` when offline / terms unverified).

**What it does (process):** Synchronize and normalize corridor geometry and EV chargers with source, timestamp, license decision, and retention rule.

**What it writes (outputs):** `cached_corridor.geojson` and updated stage status in `../CATALOG.md`.

## Check
Verify `cached_corridor.geojson` is valid GeoJSON with non-empty `features`, explicit provenance/synthetic marker, and matching `CATALOG.md` checksum.
