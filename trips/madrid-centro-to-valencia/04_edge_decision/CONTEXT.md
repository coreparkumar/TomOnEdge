# 04_edge_decision: `clean_deltas/` (from stage 03), local SLM (Ollama...

**What it reads (inputs):** `clean_deltas/` (from stage 03), local SLM (Ollama qwen2.5:3b or phi-3.5)

**What it does (process):** Offline edge decision: ingest sanitized deltas, run local SLM for intent prediction, generate reroutes. SLA: < 200 ms TTFT. Zero network access.

**What it writes (outputs):** `reroutes/trip_ev_reroute.md`

## Check
Check that reroute output passes fast-loop validation. Verify < 200ms TTFT. Confirm zero external network access.
