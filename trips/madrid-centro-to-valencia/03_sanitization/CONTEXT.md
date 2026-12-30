# 03_sanitization: `raw_events/` (from stage 02), `_tools/scrub_and_e...

**What it reads (inputs):** `raw_events/` (from stage 02), `_tools/scrub_and_encode.py`

**What it does (process):** GDPR sanitization: strip PII, apply OpenLR-style anonymization, delta-encode events. Run scrub_and_encode.py to produce ~200B JSON deltas.

**What it writes (outputs):** Anonymized ~200B OpenLR-style JSON deltas in `clean_deltas/`

## Check
Check that `clean_deltas/` contains valid OpenLR-style JSON. Verify no raw PII remains. Run `python -I _tools/quotes.py` if applicable.
