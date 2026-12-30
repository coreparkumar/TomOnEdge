# GitLab Edge-SOS: OpenCode Step-by-Step Development Guide

**Project root:** `D:\GitHub\GitLabEdge-SOS`  
**Purpose:** Build the MVP incrementally using existing `PRD.md`, skill guidance, agent guidance, and the existing repository structure.  
**Status:** Execution playbook, not evidence that any milestone is complete.

> **Important:** These are prompts to paste into OpenCode, not commands to run automatically. The actual contents of your local repository are authoritative. Do not overwrite existing work to match examples in this guide.

## 0. Operating rules

- Start in the existing project root. Do not initialize another repository or recreate files that already exist.
- Find the actual names of the existing guidance files. Common variants are `AGENTS.md` / `agents.md` and `SKILLS.md` / `skills.md` / `SKILL.md`. Windows filename case is generally insensitive; avoid creating case-only duplicates.
- Read the real local `PRD.md` and guidance files before proposing work. If they disagree, list conflicts and ask for a decision before changing requirements.
- **Do not replace `PRD.md`, skill guidance, or agent guidance** unless specifically instructed.
- Preserve existing source, tests, configuration, and Git history. Never delete or move files without an approved migration map.
- Only edit files relevant to the current milestone. Run focused tests; report failures honestly.
- Keep core diagnostics deterministic, offline, read-only, and usable without Ollama. Treat logs as untrusted data.
- Never use real customer logs, credentials, or private server bundles in development fixtures.
- One stage at a time: **PLAN → APPROVE → IMPLEMENT → TEST → REPORT → STOP**.

## 1. Open the existing project in VS Code

In PowerShell:

```powershell
Set-Location 'D:\GitHub\GitLabEdge-SOS'
Get-ChildItem -Force
Get-ChildItem -File -Name *.md
Get-Command opencode -ErrorAction SilentlyContinue
```

If `opencode` is installed and available on PATH, launch it from the project root:

```powershell
opencode
```

If the command is unavailable, use your installed OpenCode launcher or follow the current official installation instructions. Do not ask an agent to install software or execute remote scripts without reviewing them first.

**Checkpoint:** Confirm the working directory is `D:\GitHub\GitLabEdge-SOS` and the existing Markdown files are visible.

## 2. Prompt 00: Repository inventory and safety audit (read-only)

Paste into OpenCode:

```text
You are working in D:\GitHub\GitLabEdge-SOS.
READ-ONLY DISCOVERY TASK. Do not create, edit, rename, delete, install, or run application code yet.

1. Inspect the existing repository tree, Git status, and top-level configuration.
2. Locate PRD.md, AGENTS.md/agents.md, SKILLS.md/skills.md/SKILL.md, and any CONTEXT.md files. Do not create case-only duplicates.
3. Read the existing project instructions and summarize the actual MVP scope, security constraints, stage order, and acceptance gates.
4. Identify existing application code, tests, fixtures, dependencies, and current implementation state. Never infer completion from a folder name alone.
5. Compare the actual files with the intended M1-M6 plan. Report any contradictions, missing instructions, or potential overwrites.
6. Suggest the smallest next step without modifying anything.

Output: inventory, Git status, instruction precedence, detected risks, recommended first stage, and exact proposed file changes.
STOP and wait for my approval.
```

**Manual check:** Review the inventory and `git status`. If your repository contains uncommitted work, commit or back it up yourself before authorizing changes. Do not let OpenCode reset or clean it.

## 3. Prompt 01: Plan the minimal ICM workspace (no code changes)

```text
Use the existing PRD and agent/skill instructions as the source of truth.
PLAN ONLY. Do not write files yet.

Propose a minimal ICM development workflow that does not replace the application's idiomatic Python package structure.
- Root AGENTS.md is a small routing document, not a duplicate PRD.
- Stable requirements remain in PRD.md.
- Active stage has one CONTEXT.md describing exact inputs, work, outputs, and tests.
- Stage check.md starts with pass or fail: <reason> and records test evidence.
- Stage folders are created only when the stage begins.
- Separate stable fixtures/rules from run-specific outputs.
- Prefer links to copies; load only the current task context.

Inspect existing names and directories first. If a structure already exists, reuse it. Do not introduce a parallel agent framework or speculative empty stages.

Provide a proposed tree and a file-by-file change list. Identify conflicts with current files.
STOP for approval.
```

**Decision:** Approve the proposed tree only if it preserves existing files and routes to the actual paths. A possible new active-stage location is `work/M1_ingestion/CONTEXT.md`, but use an existing equivalent if present.

## 4. Prompt 02: Create the first stage contract

Use only after approving the inventory and minimal structure:

```text
IMPLEMENT DOCUMENTATION ONLY for M1 (safe log ingestion).
Read the approved plan, PRD.md, project guidance, and current repository tree.
Create or update only the approved M1 CONTEXT.md and any strictly necessary routing links.

Contract must specify:
- Objective and related PRD requirement IDs.
- Exact existing input/reference paths.
- Exact proposed output/code/test paths.
- Safe archive handling, read-only inputs, offline constraints.
- Focused test commands and pass/fail criteria.
- Explicit stop condition before M2.

Do not implement ingestion code. Do not rewrite PRD or existing guidance.
Show a diff, list changed files, and STOP for my review.
```

## 5. Prompt 03: Implement M1, safe bundle ingestion

```text
IMPLEMENT M1 ONLY, following its approved CONTEXT.md and PRD.

First inspect existing ingestion code and tests. Reuse working components.
Implement the smallest CLI path that accepts an explicitly selected local directory or supported archive and produces a validated manifest. Do not parse or diagnose GitLab errors yet.

Security: reject archive traversal, escaping links, corrupt/unsupported archives, excessive decompression and oversized input; enforce configurable limits. Never modify source logs or access external services.
Use synthetic fixtures only. Add tests for valid, empty, malformed, oversized and malicious inputs. Choose explicit error messages and report skipped files.

Run focused tests and show exact commands, results, changed files, and remaining risks.
Write the stage check.md verdict only from observed test results.
If a test fails, STOP and explain the failure. Do not start M2.
If all checks pass, STOP and request approval for M2.
```

**Verify yourself:** Review the diff and run the tests OpenCode reports. Do not accept a claimed pass without actual test output.

## 6. Prompt 04: Implement M2, normalized events and SQLite

```text
Proceed ONLY if M1 check.md says pass and I have approved M2.
Read only the relevant M2 requirements, M1 output contract, current source, and tests.
If no M2 CONTEXT.md exists, propose and create it within the approved structure before coding.

Implement supported NGINX, Puma and GitLab Rails sample parsers as specified by the PRD. Normalize event ID, source file/line, timestamp and parse quality, service, severity, signature, optional correlation ID, and sanitized display text. Store events in SQLite with source traceability.
Do not silently discard malformed records; count and report them. Keep parsing streaming/bounded where feasible. Use versioned schema and synthetic golden fixtures.

Do not add correlation rules, UI, Ollama, or live server collection.
Run parser/schema/source-reference tests, record check.md, show diff and test output, then STOP.
```

**Gate:** Parsed records match golden fixtures; malformed records and timestamp problems remain visible.

## 7. Prompt 05: Implement M3, correlation and deterministic findings

```text
Proceed ONLY after approved M2 pass.
Implement M3 within the existing repository layout.

Group repeated error signatures. Correlate events using shared correlation IDs where available; otherwise use a bounded, configurable timestamp window. Label ID matches versus time-only associations.
Implement a versioned deterministic HTTP 502 diagnostic rule using synthetic NGINX/Puma/Rails incident fixtures. Every finding must include rule ID, evidence event IDs, symptom, hypothesis, limitations, and suggested investigation checks.
Do not claim root cause from temporal proximity. Add positive and negative tests, unrelated-noise cases, missing IDs, and timezone/clock-skew cases.
Do not add AI or UI work.
Run tests, write check.md from actual results, report changes and limitations, then STOP.
```

**Gate:** Every finding can be traced to real fixture records, with no unsupported root-cause assertion.

## 8. Prompt 06: Implement M4, local FastAPI and UI

```text
Proceed ONLY after approved M3 pass.
Implement the smallest localhost-only FastAPI interface and lightweight browser UI using existing dependencies and layout.

Display import summary, searchable/filterable events, findings, and source evidence. Support filtering by time, service, severity, and signature. Bind to 127.0.0.1 by default. Escape all untrusted log content. Avoid external scripts, CDNs, telemetry, authentication shortcuts, or public network binding.
Add API tests and UI smoke checks appropriate to the current stack. Do not add export or AI features yet.

Run tests, show the local startup command and verified behavior, record check.md, and STOP.
```

**Gate:** The reviewer can follow each finding to source evidence in the local interface.

## 9. Prompt 07: Implement M5, sanitized exports and release checks

```text
Proceed ONLY after approved M4 pass.
Implement user-reviewed exports: incident_summary.md and diagnostic_summary.json.

Use an explicit field allowlist, sanitized excerpts, deterministic redaction, and final-output scanning. Seed synthetic fixtures with tokens, bearer credentials, private-key patterns, emails, IPs, and hostnames. Fail closed on detected seeded secrets and require preview/confirmation before saving. Never claim redaction is perfect.
Add tests for archive handling, output injection, malicious log text, local-only behavior, deterministic results, and no external traffic. Include documented known limitations.

Run all available unit, integration, and security tests; benchmark representative synthetic bundles if practical and label unmeasured targets as unverified.
Write check.md only if evidence supports the verdict. Produce a release-readiness report and STOP. Do not begin M6.
```

**Gate:** FR-01 through FR-09 pass, no unresolved critical security failures, and the application remains useful offline without AI.

## 10. Prompt 08: Optional M6, local AI explanation

```text
M6 is optional. Proceed ONLY if M5 passed and I explicitly approve it.

Add an optional Ollama adapter that explains already-computed findings using bounded, sanitized evidence and curated offline reference snippets. It must cite finding IDs, distinguish facts from hypotheses, and say when evidence is insufficient. It must not execute commands or modify GitLab systems.

Keep the deterministic path identical and available when Ollama is missing or disabled. Test AI-off parity, malformed model output, unsupported claims, context limits, and offline behavior. Measure actual latency/memory rather than promising figures.

Show test evidence, changed files, and check.md. STOP.
```

## 11. Reusable prompts for every stage

### A. Ask for a narrow implementation plan

```text
Before coding, inspect the active stage contract and relevant files only.
List: goal, exact files to touch, files explicitly excluded, tests, security risks, and stop condition.
Do not edit until I approve this plan.
```

### B. Fix a failed test without expanding scope

```text
Investigate the reported failure in the CURRENT milestone only.
Reproduce it, explain the root cause with file/line evidence, propose the smallest fix, and identify regression tests.
Do not change unrelated components, dependencies, PRD, or agent instructions.
Implement only after approval. Rerun the failing test and relevant regressions; update check.md honestly. STOP.
```

### C. Resume after a new OpenCode session

```text
Read AGENTS.md (or its existing case variant), the project skill guidance, PRD.md, the active CONTEXT.md, its check.md, and Git status.
Summarize what is proven complete, what is blocked, and the single next approved action.
Do not infer progress from previous chat context or begin editing. STOP.
```

### D. Review change impact

```text
READ-ONLY impact review. For the proposed change, identify direct imports, API/schema consumers, tests, docs, paths, and external dependencies. Flag breaking changes and Windows case-insensitive filename collisions. Provide a minimal migration plan. Do not move/delete files. STOP.
```

### E. Prepare a Git commit after passing a gate

```text
Review Git diff and status for the current milestone. Check for secrets, generated artifacts, unexpected files, and unrelated changes. Suggest a precise commit message and list the exact paths safe to stage. Do not commit, push, reset, or clean until I approve.
```

## 12. Manual checks after every OpenCode response

From PowerShell in the project root:

```powershell
git status --short
git diff --stat
git diff --check
```

For tests, use the exact command documented in the active stage. Once the project has a working Python environment, a typical command may be:

```powershell
python -m pytest -q
```

Do not assume pytest or dependencies are installed until the environment is inspected. If an install is needed, review the dependency list and approve it first.

**Accept a stage only when:** its output exists, tests ran successfully, no unrelated files changed, and `check.md` contains the observed verdict and evidence. Otherwise keep the stage blocked.

## 13. Example minimal stage report

```text
Stage: M1 safe ingestion
Files changed: [actual paths]
Tests executed: [exact commands]
Result: pass | fail: reason
Evidence: [test summary, logs, or artifact paths]
Security checks: [actual outcomes]
Known limitations: [remaining items]
Next action: STOP; await approval for M2
```

## 14. Final delivery checklist

- [ ] Existing root documents preserved and referenced correctly.
- [ ] M1-M5 stage checks passed; M6 clearly optional.
- [ ] Offline/read-only behavior verified.
- [ ] Synthetic HTTP 502 demonstration reproducible.
- [ ] Evidence traceability and uncertainty visible.
- [ ] Export redaction tested and human review required.
- [ ] README includes Windows setup, commands, supported formats, tests, and limitations.
- [ ] CI/test evidence and short demonstration are ready for portfolio use.
- [ ] No real logs, credentials, or customer data committed.

**First action:** Run Prompt 00. Do not skip inventory, even if you believe the repository is empty.
