# PRD: GitLab Edge-SOS

**Offline, Evidence-Driven Diagnostics for Self-Managed GitLab**  
**Author:** Paritosh Kumar  
**Version:** 1.2 | **Status:** Proposed MVP  
**Audience:** GitLab administrators, support engineers, open-source reviewers

## 1. Summary

GitLab Edge-SOS is a local-first, read-only tool that imports exported GitLab logs, normalizes events, correlates related errors, and produces evidence-linked diagnostic findings and sanitized incident reports. The MVP operates without internet access or an AI model. Optional Ollama explanations come later.

This is an independent open-source experiment, not an official GitLab product. Validate overlap with existing GitLab support utilities before claiming a feature gap.

## 2. Problem and User Story

Troubleshooting self-managed GitLab incidents may require manually comparing NGINX, Puma, and Rails logs across timestamps, services, and correlation identifiers. Exported logs can contain sensitive information.

**User story:** As a self-managed GitLab administrator or support engineer, I want to inspect an authorized diagnostic bundle locally, trace each finding to its original evidence, and export a reviewed, sanitized report.

## 3. Principles

1. Evidence first: every finding links to source file, line/record, timestamp where available, and rule ID.
2. Deterministic by default: no LLM dependency for parsing, rules, correlation, or export.
3. Read-only: do not change source logs, server configuration, or services.
4. Local-first: no external APIs, telemetry, or remote processing.
5. Honest uncertainty: distinguish observed symptoms from hypotheses and never claim unproven root causes.
6. Testability: versioned rules, synthetic fixtures, repeatable results, explicit failure modes.

## 4. MVP Scope

### In scope
- Import an explicitly selected local directory or supported archive of exported logs.
- Parse documented sample formats for NGINX, Puma, and GitLab Rails; warn about unsupported variants.
- Normalize timestamp, timezone, service, severity, message, signature, correlation ID, and source reference.
- Group recurring signatures; correlate by shared IDs and bounded timestamp windows.
- Apply versioned deterministic rules, starting with an HTTP 502 incident scenario.
- Show searchable/filterable events and findings in a localhost-only web UI.
- Preview and export allowlisted, redacted Markdown and JSON summaries.
- Work without a model or outbound networking.

### Deferred
- Ollama SLM explanations and offline troubleshooting-document retrieval.
- Read-only `gitlab-ctl status` and host-metric collection on servers.
- Sidekiq, Gitaly, Redis, and PostgreSQL parsers.
- ChatOps/Zendesk integrations, automated ticket creation, and richer incident timelines.

### Excluded
- Live production agent or monitoring service; automatic remediation; model-generated command execution; public-facing UI; guaranteed root-cause identification; claims of perfect redaction.

## 5. Workflow

1. **Import:** Validate selected files, archive entries, file limits, and permissions.
2. **Parse:** Stream supported formats and count malformed/unsupported records.
3. **Normalize:** Store structured events with durable source references.
4. **Correlate:** Group signatures; distinguish ID-based matches from time-only proximity.
5. **Diagnose:** Apply rules that emit evidence, severity, hypotheses, and investigation steps.
6. **Review:** Browse findings and supporting records; select content for export.
7. **Export:** Apply field allowlist and redaction, scan final output, request confirmation, save locally.

## 6. Functional Requirements and Acceptance Tests

| ID | Requirement | Acceptance condition |
|---|---|---|
| FR-01 | Safe ingestion | Valid fixture imports; unsafe or corrupt archives fail clearly. |
| FR-02 | Structured parsing | Golden fixture fields match expected normalized values. |
| FR-03 | Error visibility | Malformed lines and unknown formats are counted, not silently lost. |
| FR-04 | Correlation | Shared-ID and time-window associations are labeled separately. |
| FR-05 | Evidence-linked findings | Each finding includes rule version and valid source event IDs. |
| FR-06 | Searchable UI | Filter by time, service, severity, and signature; open source evidence. |
| FR-07 | Sanitized export | Only approved fields appear; seeded synthetic secrets do not. |
| FR-08 | Offline operation | Core workflow passes with outbound network blocked. |
| FR-09 | Reproducibility | Identical fixture and rule version produce equivalent findings. |

## 7. Data Contracts

Example normalized event (synthetic):

```json
{
  "event_id": "evt-42",
  "source_file": "nginx/error.log",
  "source_line": 81,
  "timestamp_utc": "2026-01-01T10:00:00Z",
  "service": "nginx",
  "severity": "error",
  "signature": "upstream_connection_failure",
  "correlation_id": null,
  "message_redacted": "upstream connection failed to [HOST]"
}
```

Example finding (synthetic):

```json
{
  "finding_id": "finding-502-01",
  "rule_id": "HTTP_502_UPSTREAM_V1",
  "classification": "observed_symptom",
  "severity": "high",
  "evidence_event_ids": ["evt-42"],
  "hypothesis": "Upstream service availability warrants investigation",
  "limitation": "Temporal association does not prove root cause",
  "suggested_checks": ["Review Puma health", "Inspect related Rails errors"]
}
```

## 8. Technical Architecture

**Stack:** Python, FastAPI, SQLite, pytest, lightweight HTML/JavaScript UI. Use streaming parsers and indexed queries before introducing vector databases or agent frameworks.

```text
gitlab-edge-sos/
  PRD.md
  README.md
  pyproject.toml
  src/edge_sos/
    cli.py
    ingest/       # safe bundle handling
    parsers/      # nginx, puma, rails
    normalize/    # event schema and timestamps
    correlate/    # signatures and event relationships
    rules/        # versioned deterministic diagnostics
    storage/      # SQLite and evidence references
    privacy/      # export allowlist, redaction, audit
    reports/      # Markdown and JSON
    api/          # localhost FastAPI
  ui/
  tests/
    fixtures/synthetic/
    unit/
    integration/
    security/
  docs/
    supported-formats.md
    architecture.md
    limitations.md
```

The earlier Folder-Agent ICM layout can inform organization, but no agent runtime or stage-specific model prompt is required for MVP.

## 9. Security Requirements

- Bind HTTP service to `127.0.0.1` by default.
- Reject archive traversal, escaping symlinks, decompression bombs, unsupported files, and oversized records.
- Apply configurable memory, file, and processing limits; clearly report partial results.
- Do not modify original inputs; use restricted local working directories.
- Treat log contents as untrusted text; HTML-escape displayed values and never execute embedded instructions.
- Exclude raw logs from export by default; use an explicit field allowlist and redacted excerpts.
- Test token, bearer credential, private-key, email, IP, and hostname redaction with seeded synthetic cases.
- Audit the final export, fail closed on detected test secrets, and require human review; do not promise zero leakage.
- Provide local working-data deletion and documented retention behavior.
- Verify offline operation using a network-blocked test; deployment-specific air-gap claims require separate validation.

## 10. First Demo: HTTP 502 Incident

Use **synthetic** NGINX, Puma, and Rails fixtures containing 502 responses, upstream errors, and unrelated noise.

The demonstration must show:
1. Import and counts of parsed, skipped, and malformed records.
2. Recurring error signatures and timestamp correlation.
3. A finding linked to exact source records.
4. An explicit distinction between symptom and hypothesized cause.
5. Reviewed, redacted `incident_summary.md` and `diagnostic_summary.json` exports.
6. Equivalent deterministic output when outbound networking is disabled.

## 11. Evaluation and Release Gates

| Dimension | Test approach |
|---|---|
| Correctness | Golden parser fixtures and labeled positive/negative incident cases; report precision, recall, false positives. |
| Correlation | Matching/missing IDs, clock skew, timezone differences, unrelated concurrent failures. |
| Performance | Benchmark 100 MB, 500 MB, and 1 GB synthetic bundles where hardware allows; report time and peak RAM. |
| Privacy | Seed synthetic secrets, scan final exports, and manually inspect samples. |
| Reliability | Empty bundles, malformed JSON, corrupt archives, long lines, interrupted runs. |
| Offline | Block outbound network during import, analysis, UI, and export. |
| Repeatability | Compare repeated runs after excluding documented variable metadata. |

**MVP release gate:** FR-01 through FR-09 pass; no unresolved critical security test failures; supported formats and known limitations are documented. Performance targets are not promised until benchmarked.

## 12. Incremental Milestones

| Stage | Deliverable | Stop/continue condition |
|---|---|---|
| M1 | CLI and safe ingestion | Valid, invalid, and malicious fixture tests pass. |
| M2 | Normalized events and SQLite | Timestamp and source-reference tests pass. |
| M3 | Signature grouping and 502 rules | Labeled incident tests pass. |
| M4 | FastAPI and local UI | Findings can be traced to source evidence. |
| M5 | Sanitized export and offline validation | Security, privacy, and repeatability gates pass; MVP candidate. |
| M6 (optional) | Local AI explanations | Start only after M5; cite finding IDs and handle insufficient evidence. |

Each milestone is a narrowly scoped change. Preserve unrelated working code and run tests before continuing.

## 13. Optional Edge AI (Post-MVP)

Use Ollama and a small local model only to explain deterministic findings. Provide bounded, sanitized evidence and curated offline documentation snippets, not raw bundles. Require finding-ID references, clearly marked uncertainty, and no executable remediation. Measure actual inference latency and memory on target hardware. If the model is disabled, core diagnostics remain functional.

## 14. Open Questions

- Which GitLab versions and exact log schemas are supported initially?
- How does this differ from current maintained GitLab diagnostic utilities?
- What retention and permission policy is appropriate for imported bundles?
- Which packaging path is easiest to reproduce: `pipx`, container, or standalone binary?
- Which safely redistributable fixtures are available beyond synthetic examples?

## 15. Portfolio Delivery

Publish a reproducible GitHub repository, tests/CI, synthetic fixtures, quickstart, architecture, security limitations, and a short HTTP 502 walkthrough. Describe Edge-SOS as an independent experiment inspired by GitLab support workflows, not an endorsed GitLab product. Write a grounded project blog covering what was attempted, tested, learned, and left unfinished.

## 16. Revision Summary

This revision prioritizes offline workstation analysis, deterministic diagnostics, evidence traceability, and testable security. It defers live server collection, RAG, SLM inference, and integrations. It replaces unverified memory/latency/payload-reduction and zero-leakage promises with measured evaluation criteria.
