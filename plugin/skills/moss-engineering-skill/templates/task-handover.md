# Development handover

- Project ID:
- Canonical repository path:
- Current worktree path:
- Branch:
- HEAD (commit ID or `null` before the first commit):
- Task or change ID:
- Approved target and approval reference:
- Evidence SHA-256 fingerprint:
- Git snapshot JSON or other evidence location:
- Date, time, and timezone:
- Status (PASS / FAIL / BLOCKED / UNVERIFIED):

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

## Goal and acceptance criteria

## Current facts and source links

## Approved architecture decisions and constraints

## Current progress and changed files

## Commands, exit codes, and verification evidence

## Stale, blocked, or unverified items

## Model and diagnostic continuity

- Actual model IDs and reasoning effort by phase, with host evidence:
- Original requirement and current source state:
- Actual failure logs and test outcomes:
- Approaches attempted and ruled-out causes or approaches:
- Cumulative failed fixes:
- Consecutive diagnoses without progress:
- Reason for the switch or fresh context:
- Unresolved question for the next model:

## Runtime evidence continuity

Record the prior run ID, host and final panel evidence reference. When resuming, keep that panel historical and establish a fresh current run. Carry approved task identity and its fingerprint through the existing handover.

## Exact next action and required decisions
