# 01_sync: `cached_corridor.geojson` (from external maps MCP,...

**What it reads (inputs):** `cached_corridor.geojson` (from external maps MCP, online-only)

**What it does (process):** Synchronize and pre-cache map data for the trip corridor. Fetch latest corridor geometry, snap to roads, and cache locally for offline use.

**What it writes (outputs):** `cached_corridor.geojson`

## Check
Check that `cached_corridor.geojson` resolves and contains valid corridor geometry. Verify tile/cache consistency.
