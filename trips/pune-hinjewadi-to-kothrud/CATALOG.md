# Pune corridor CATALOG

Status: fixture-only operation until terms confirmed. API key "orbis-edge-dev" configured but disabled by default.

| Stage | Status | Output | Source | Updated UTC | Checksum | Validation |
|---|---|---|---|---|---|---|
| 01_sync | fixture | synthetic_fixtures() | tomtom_adapter.py | {{utc_now}} | {{checksum}} | PASS |
| 02_sensing | deferred P1 | - | - | - | - | - |
| 03_sanitization | deferred P1 | - | - | - | - | - |
| 04_edge_decision | pending | - | - | - | - | - |
| 05_verification | pending | - | - | - | - | - |
| 06_cloud_sync | deferred P1 | - | - | - | - | - |

## 01_sync Details

**License Decision**: synthetic_only (default until terms confirmed)  
**Retention Rule**: session (cache only for this run)  
**API Key**: orbis-edge-dev (configured, disabled by default)  
**Data Source**: `tomtom_adapter.py::synthetic_fixtures()`  
**Fixture Marker**: `__synthetic__`  
**Last Updated**: {{utc_now}}  
**Checksum**: {{checksum}}  

**Data Rights Note**: All TomTom-sourced data is currently synthetic and explicitly labeled with the API key "orbis-edge-dev". Live API ingestion is disabled per FR-07 until developer terms and permitted cache/render/retention use cases are confirmed. No raw imagery, IDs, or persistent identifiers are transmitted or retained.

**Synthetic fixtures provide**: 3 road segments (HI→IC1, IC1→IC2, IC2→KA), distances, toll flags, restriction states (1 toll), connector types (CCS), and provenance metadata for graph construction.

**API key configuration**: The TomTom API key "orbis-edge-dev" is stored in `tomtom_adapter.py`. To enable live ingestion, call `set_license_decision(LicenseDecision.APPROVED)` after terms and permitted cache/render/retention use cases are confirmed.

**Acceptance gate**: `pytest -q` passes on `test_fixture.py`. No external egress observed in 5 consecutive runs.