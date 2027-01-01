# 05_verification (ZERO NETWORK, P1)

**Network entitlement:** Zero external egress.

**What it reads (inputs):** Route/reroute outputs from `../04_edge_decision/` and `_shared/scripts/validate_delta.py`.

**What it does (process):** Validate graph topology, battery reserve, restrictions, schema, freshness, and delta byte budget (target `<= 500 B`). Produce validation report and record PASS/FAIL evidence in `../CATALOG.md`.

**What it writes (outputs):** `validation_report.md`.

## Check
First line of `validation_report.md` must be `pass` or `fail: <why>`. If `fail`, stop pipeline.
