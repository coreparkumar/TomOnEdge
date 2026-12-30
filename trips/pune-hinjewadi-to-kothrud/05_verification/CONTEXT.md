# 05_verification: `reroutes/` (from stage 04), `_tools/validate_delt...

**What it reads (inputs):** `reroutes/` (from stage 04), `_tools/validate_delta.py`

**What it does (process):** Verify edge decisions: run validate_delta.py on reroutes, check against consistency checks. Produce validation report.

**What it writes (outputs):** `validation_report.md`

## Check
Check that `validation_report.md` first line is `pass` or `fail: <why>`. If fail, stop pipeline.
