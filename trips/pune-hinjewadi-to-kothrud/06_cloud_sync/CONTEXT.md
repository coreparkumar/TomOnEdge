# 06_cloud_sync: `clean_deltas/` (from stage 03), `outbox/`...

**What it reads (inputs):** `clean_deltas/` (from stage 03), `outbox/`

**What it does (process):** Cloud sync outbox: push only verified ~200B JSON deltas from outbox. Reconnect only. Never push raw video/images.

**What it writes (outputs):** Verified deltas uploaded to cloud; `outbox/` cleared of processed items

## Check
Check that only verified deltas were pushed. Confirm no raw video/images left device. Verify outbox state.
