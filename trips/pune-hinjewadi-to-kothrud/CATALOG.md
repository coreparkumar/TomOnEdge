# pune-hinjewadi-to-kothrud | CATALOG

Generated deterministically by `_shared/scripts/build_catalog.py` at `2027-01-01T03:30:53Z`.
License default: `synthetic_only` until third-party terms are verified. API key env var: `TOMTOM_API_KEY` (never logged).

| Stage | Status | Output | Updated UTC | Checksum | Validation |
|---|---|---|---|---|---|
| 01_sync | fixture | `cached_corridor.geojson` (9 features, 5682 B) | 2027-01-01T03:30:53Z | `e72a797b133f335c` | PASS (synthetic GeoJSON) |
| 02_sensing | deferred P1 | `raw_events/` (0 files, 0 B) | 2027-01-01T03:30:53Z | - | - |
| 03_sanitization | deferred P1 | `clean_deltas/` (0 files, 0 B) | 2027-01-01T03:30:53Z | - | - |
| 04_edge_decision | deterministic API | `_synthetic_fixture.py` + `reroutes/` (0 files, 0 B) | 2027-01-01T03:30:53Z | `4f811572b45117a2` | See `test_fixture.py` / `test_app.py` |
| 05_verification | PASS | `validation_report.md` (192 B) | 2027-01-01T03:30:53Z | `6f638877f489e3b8` | `pass` |
| 06_cloud_sync | deferred P1 | `outbox/` (0 files, 0 B) | 2027-01-01T03:30:53Z | - | - |
