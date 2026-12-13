# Engineering acceptance report

- Project ID and repository path:
- Worktree path:
- Task or change ID:
- Approved target and approval reference:
- Branch and HEAD:
- Fingerprint before tests:
- Fingerprint after tests and at acceptance:
- Overall status (PASS / FAIL / BLOCKED / UNVERIFIED):

Record PASS only when all required acceptance checks have observed evidence for the candidate and final state. Give each missing prerequisite BLOCKED, each check without sufficient evidence UNVERIFIED, and each observed failure FAIL.

## Requirements and scope

## Runtime activation and evidence

- Runtime evidence reference:
- Session ID / turn ID / run ID / platform / MOSS version and version source:
- Evidence state (TRACEABLE / REFERENCED / UNVERIFIED), verified source, expiry and unresolved references:
- Resource origin (installed or local candidate), plugin and Skill IDs, canonical member and verified body SHA-256:
- Simulation or actual observation, including any gaps in host visibility:
- Invocation mode (AUTO / EXPLICIT / UNVERIFIED) and host evidence reference:
- Main Skill state (LOADED / NOT LOADED / UNVERIFIED), resource URI and read source:
- References, templates, and scripts actually read:
- Rule application (APPLIED / UNVERIFIED), concrete decision/action and evidence reference:
- Upstream tools (version probe, availability, execution state, result, exit code, evidence reference):
- Evidence ownership (project ID, task ID, worktree, HEAD, fingerprint):
- Privacy review (no raw prompts, secrets, or full tool output):

## Verification

| Check | Static, simulated, or real runtime | Command and exit code | Evidence and scope | Status |
|---|---|---|---|---|

## Detailed runtime panel

Include the final panel and its current run ID, observed version, resource reads, applied rules, and each upstream task execution or skipped state. Cite only sanitized evidence references. Label host gaps separately from simulated panel tests.

## Stale evidence and retests

## Risks, gaps, and final decision
