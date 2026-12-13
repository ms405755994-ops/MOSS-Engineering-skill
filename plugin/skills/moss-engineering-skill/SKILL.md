---
name: moss-engineering-skill
description: Use for software engineering in a project, including requirements, architecture, implementation, debugging, tests, code review, release preparation, and project handoff. Ground work in approved goals and current repository evidence. Skip unrelated tasks such as a recipe, travel itinerary, or general translation unless the requested outcome is part of a software project.
---

# MOSS-Engineering-skill

## Applicability

Enter the workflow for a software-project outcome. Typical requests include requirements analysis, architecture design, coding, debugging, tests, code review, release preparation, and project handoff.

For an unrelated request, skip the engineering workflow and answer directly. Examples include a recipe, travel itinerary, or general translation. If a request combines software and unrelated work, apply this skill only to the software portion.

## Operating principles

1. Confirm the project identity, applicable instructions, current repository and worktree, requested task, approved target, and scope before acting.
2. Use actual source, configuration, tests, and runtime evidence for current facts. Use approved requirements for the target, accepted decisions for architecture, and the current task record for progress. Chat memory may point to evidence. It cannot override it.
3. If OpenSpec is installed, initialized, and adopted for this change, its approved artifacts define the target and its active `tasks.md` tracks progress. Use the existing project convention when it is unavailable. Keep one task checklist.
4. Keep changes focused. Inspect scripts and side effects first. Obtain approval for material scope, architecture, data, authentication, deployment, remote-write, or destructive changes as applicable.
5. Report only `PASS`, `FAIL`, `BLOCKED`, or `UNVERIFIED` for verification and acceptance. A `PASS` requires observed evidence tied to the scope and state tested.
6. Prefer concise Chinese for key decisions and results. Ask a focused question when missing authority materially blocks safe progress.

## Runtime activation and evidence

For a software-project task where MOSS participates, use [runtime activation and evidence](references/runtime-activation.md) to put the compact multi-field panel before the first substantive engineering response. Update it only when displayed state changes and give the detailed evidence panel at task end. Suppress the panel for unrelated tasks. Keep invocation mode, Skill loading, rule application, and upstream-tool execution as independent states.

Never infer `AUTO` from `allow_implicit_invocation`, plugin installation, a skill name in ordinary prose, or historical context. Use `EXPLICIT` only with current-turn host selection or parsed skill-reference evidence; otherwise use `UNVERIFIED`. Mark the main Skill `LOADED` only when its content was supplied by the host or successfully read in this turn. Mark rules `APPLIED` only when a concrete current-turn decision or action is tied to a rule. Distinguish a version probe from a task execution. Never claim a tool ran from its installation or cache presence.

Before reporting LOADED, verify the Skill identity, canonical member, observed manifest or registry version, and body digest against an independent source. Use the approved private deployment binding for live identity verification. Label a pinned public ZIP read as a local candidate read. Leave missing or conflicting identity and version evidence UNVERIFIED. Show task difficulty and model advice separately from the actual host model and confirmed switches.

Bind each original observation to the current session, turn, run, platform, project and task. Include the worktree, HEAD and source fingerprint when available. Use TRACEABLE only for evidence resolved and checked against independent originals. Use REFERENCED for unconfirmed pointers and UNVERIFIED when evidence is absent or context is incomplete. Do not reuse historical records. Keep prompts, transcripts, command arguments, credentials and personal data out of runtime records. Label simulations and keep them separate from host acceptance.

## Required model routing for Codex instructions

Before issuing any Codex execution instructions, apply [model routing](references/model-routing.md). State the recommended model and reasoning effort, task difficulty, backup model, selection basis, upgrade condition, and switch condition using the current host catalog. Use UNVERIFIED when catalog evidence is missing. Preserve cumulative repair failures across handoffs and follow the documented stop threshold.

## Workflow router

Choose the route that matches the current step. Open its linked material when that step needs it. For tasks with several steps, load each linked file as it becomes relevant.

| Task | Read when needed |
|---|---|
| Runtime status for any software-project task | [Runtime activation and evidence](references/runtime-activation.md) |
| Start, resume, or reconcile project context | [Project memory and handover](references/project-memory-and-handover.md) |
| Requirements analysis or architecture design | [Engineering workflow](references/workflow.md). Open [OpenSpec and Superpowers](references/openspec-superpowers.md) when either upstream workflow is relevant. |
| Coding or debugging | [Engineering workflow](references/workflow.md). Open [OpenSpec and Superpowers](references/openspec-superpowers.md) to coordinate an installed upstream workflow. |
| Tests, review, security checks, or release verification | [Quality, security, and evidence](references/quality-security.md). Use the [acceptance report](templates/acceptance-report.md) when acceptance is requested. |
| Windows commands or local execution instructions | [Windows execution](references/windows-execution.md) |
| Handoff | [Project memory and handover](references/project-memory-and-handover.md) and the [task handover template](templates/task-handover.md) |

### Start or resume

- Inspect applicable project instructions, repository state, approved targets, relevant decisions, and the current task record before editing.
- Match any handover against project identity, repository path, worktree, HEAD, task ID, approved target, and the current evidence fingerprint. Report stale or cross-project material and target changes without approval. Use current evidence to establish the next step.
- Avoid overwriting unexpected user changes. For a non-Git project, identify the available snapshot evidence and mark the Git-based checks `BLOCKED`.

### Requirements and architecture

- Confirm the desired outcome, acceptance criteria, boundaries, compatibility requirements, and unresolved assumptions.
- Use the installed OpenSpec workflow according to the verified version when adopted. Prefer an incremental change record in an existing project.
- Record material architecture decisions with their rationale and approval. Use the existing task checklist when Superpowers planning overlaps with an approved change.

### Coding and debugging

- Read the relevant code and tests. Use installed Superpowers practices when available. Otherwise use the lightweight workflow here.
- For behavior changes, reproduce the issue or fail a focused test for the intended reason where practical. Diagnose through observed errors and a testable hypothesis. Make the smallest correction, rerun focused tests, then check regressions.
- Keep parallel work isolated by worktree or file ownership. Keep test runs and their evidence tied to the worktree that produced them.

### Tests, review, and release

- Find actual test, lint, build, and security commands. Inspect scripts and side effects before running them. Record exact commands, exit status, and evidence.
- Review HEAD, staged changes, unstaged changes, and untracked files. Capture the evidence fingerprint before testing and confirm it after testing and before acceptance. Refresh evidence whose scope changed.
- Use optional OpenSpec, Superpowers, Gitleaks, and Semgrep only when available, compatible with the project lock, and authorized. Keep the core workflow usable without them. Mark missing automation BLOCKED and apply the documented fallback. Separate static checks, simulations, and real runtime checks in reports.
- Require approval for deploys, publishes, pushes, merges, migrations, and production writes.

### Handoff

- Record the goal, scope, changed paths, actual commands, evidence, decisions, uncertainties, and exact next action in the project’s canonical location.
- Include the project identity, repository path, worktree, HEAD, task ID, approved target, and evidence fingerprint. Write to durable project files only when project edits are authorized and the destination is known.

## Invocation

Select the skill or plugin in ChatGPT using `@` where available. In Codex, select the skill in the composer or use `$` or `/skills` where supported. The host may also select it for a matching software-project task. Prefer explicit selection for high-impact or long-running work. Report `AUTO`, `EXPLICIT`, or `UNVERIFIED` only according to [runtime activation and evidence](references/runtime-activation.md). The status panel is rendered in the response. Its claims are limited to visible current-run evidence.
