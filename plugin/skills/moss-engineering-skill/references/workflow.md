# Engineering workflow reference

## Standard change lifecycle

1. Context discovery: repository, instructions, Git state, status, architecture, decisions, active change.
2. Requirements: user outcome, scope, non-goals, acceptance criteria, constraints.
3. Design: impacted modules, API/data compatibility, risks, rollback, cross-repository contracts if relevant.
4. Task breakdown: small verifiable tasks, dependencies, tests, approval points.
5. Implementation: minimal change, tests first where practical, no unrelated refactoring.
6. Verification: focused tests, regression tests, lint/type/build as safe and authorized.
7. Review: full diff, security, data handling, error paths, compatibility.
8. Handover: evidence, status, open risks, next step.

## Tool responsibilities

- MOSS coordinates project identity, memory, flow, model selection, evidence and handoff.
- OpenSpec owns approved requirements, specification, architecture, change lifecycle and the single task checklist when adopted.
- Superpowers executes the approved tasks through coding, TDD, root-cause analysis and code review.
- Gitleaks detects secrets. Semgrep performs static security checks. Use each as optional, report-only automation.
- Keep the existing approved requirement, design and task record. With an adopted active OpenSpec change, update only its tasks.md for progress. When OpenSpec is unavailable, reuse the project's existing approved record. When Superpowers is unavailable, apply the basic development, debugging and test stages above.
- Apply [model routing](model-routing.md) before Codex execution instructions and when a failure requires escalation.

## Decision record

For each material decision record: date, decision, rationale, alternatives considered, impact, owner/approval, and superseded decision (if any).

## Status vocabulary

- PASS: executed and supported by evidence.
- FAIL: executed and failed.
- BLOCKED: cannot proceed due to a dependency, permission, or safety boundary.
- UNVERIFIED: not checked or evidence insufficient.

Record an omitted check and its reason as UNVERIFIED, or BLOCKED when a prerequisite prevents running it.
