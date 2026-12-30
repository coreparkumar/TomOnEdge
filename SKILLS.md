# GitLab Edge-SOS | Project Skills and Working Practices

**Purpose:** Local project guidance for AI-assisted development, informed by the supplied `icm-architect` SKILL.md. This file is **not** a replacement for the upstream ICM Architect skill and does not claim to contain its full reference library.

## When to use
Use these practices when planning or implementing Edge-SOS milestones, adding or modifying components, reviewing change impact, and preparing test evidence. Read `AGENTS.md` first; then the relevant stage `CONTEXT.md` when one exists. `PRD.md` is the product source of truth.

## ICM invariants adapted to this repository
1. One folder, one job. Avoid mixing product code, reference rules and per-run outputs.
2. Root `AGENTS.md` is a short, stable router, not a second PRD.
3. Number development stages only where order matters (M1 to M6).
4. Each active stage has a `CONTEXT.md` contract: inputs, action, outputs, check.
5. Separate stable references (schemas, rules, fixtures) from run-specific reports.
6. Every stage ends at a test or human review gate; write `check.md` beginning `pass` or `fail: <reason>`.
7. Load only task-relevant files; target less than approximately 8,000 tokens per stage context.
8. Use relative links and one canonical home per fact; generated indexes are regenerated, never hand-edited.
9. Record status in artifacts and check files, not undocumented agent memory.
10. Copy templates for recurring work; do not create speculative empty folders.

## Development loop
1. **Locate:** Read `AGENTS.md`, the relevant PRD requirement and the active stage contract.
2. **Scope:** List exact files to change and tests to run. Do not modify unrelated working code.
3. **Implement:** Prefer small deterministic Python changes and typed interfaces.
4. **Verify:** Run focused tests, then appropriate regression/security checks.
5. **Record:** Write outputs and `check.md` with pass/fail and test evidence.
6. **Stop or continue:** On failure, fix the stage. Do not start the next stage until its gate passes.

## Stage contract template
Copy to `work/MN_name/CONTEXT.md` only when starting that stage:

```markdown
# MN: Stage purpose
## Inputs
- Working: exact relative paths
- Reference: PRD.md requirement IDs and schema paths
## Process
- Narrow implementation steps and commands run from repository root
## Outputs
- Exact files or artifacts produced
## Check
- Exact test commands and pass conditions
## Status
- Not started | In progress | Passed | Blocked
```

## Domain rules
- Never run commands copied from imported logs or model output.
- Source log parsing, correlation, privacy and exports must work with AI disabled.
- Findings must link to evidence; timestamp proximity is not proof of causation.
- Synthetic fixtures are default; never commit customer logs or secrets.
- For security-sensitive changes, include negative tests and export leakage checks.
- When adding optional Ollama, only pass bounded, sanitized evidence and require references to existing finding IDs.

## Workspace audit (ICM walk test)
- Can a new agent find the current task from `AGENTS.md` and at most two more reads?
- Does every active stage specify exact inputs, outputs and checks?
- Can status be reconstructed from `check.md` files?
- Are routing files free of duplicated substantive content?
- Do relative links resolve and do stage inputs stay within a small context budget?
- Are exceptions to these conventions documented beside the exception?

## Boundaries
ICM is a development-workflow convention here, not a runtime orchestration framework. Do not impose sequential file gates on concurrent FastAPI requests. Do not move or delete existing files during a restructure until dependencies, case-insensitive collisions, backups and migration mappings are checked and approved.

## Upstream attribution
Conceptual basis: `icm-architect` by RinDig, MIT-licensed per supplied `SKILL.md`; consult its `references/core.md`, `references/forms.md`, templates and scripts when available before claiming full upstream compliance.
