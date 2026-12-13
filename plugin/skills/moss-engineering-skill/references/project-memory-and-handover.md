# Project memory and handover

## Sources by concern

| Concern | Authoritative source |
|---|---|
| Current facts | Current source, configuration, Git state, inspected tests, and observed runtime evidence from the identified project and worktree. |
| Approved target | Explicitly approved requirements, acceptance criteria, or the adopted OpenSpec change. Keep the approval or stable reference with the task. |
| Architecture decisions | Accepted ADRs, approved architecture documentation, or an approved OpenSpec design. Check decision status and supersession. |
| Current task progress | The active change's `tasks.md` when used, otherwise the project's agreed task record. Reconcile it with code and verification evidence. |
| Test evidence | Exact command, scope, environment, exit code, result, and fingerprint of the state tested. |
| Historical handover | A dated record of prior work, decisions, and next steps. Verify its identity and freshness against the current project before resuming. |

Current behavior and the approved target can differ during a change. Report each with its own source. Chat memory can suggest where to look and cannot override actual engineering evidence or authorize a new target.

## Start or resume

1. Confirm the canonical project ID, repository path, current worktree path, HEAD, task ID, and approved target. In a Git repository with no first commit, record HEAD as `null`.
2. Read applicable project rules, the approved target, accepted architecture decisions, and the active task record. Inspect staged, unstaged, and untracked state.
3. Compare handover identity before using its claims. Report cross-project, cross-repository, cross-worktree, and other-task materials. Equal task IDs alone establish no relationship. Pause resumption from that record until the mismatch is resolved.
4. Report any target change that lacks current approval. Keep the approved target and record the conflicting proposal with its source. Confirm a new target before rescoping the task.
5. Compare HEAD and the evidence fingerprint with current state. Mark prior evidence `UNVERIFIED` when either differs and reassess what needs retesting. If necessary Git evidence is unavailable, record the specific `BLOCKED` check.
6. Reject invented paths, interfaces, results and invocations. Verify model changes and tool use against real host evidence. Carry the task's progress, cumulative failed fixes and excluded approaches across model changes.
7. Summarize confirmed facts, changed state, the next incomplete step, and decisions still needed.

## End or hand off

1. Save the project ID, canonical repository path, current worktree path, branch, HEAD, task ID, approved target, and evidence fingerprint with the record.
2. Include changed files, actual commands and exit codes, test evidence and scope, decisions, approvals, risks, blocked or unverified checks, and the next exact action.
3. Include actual model and effort where verified, switch reason, cumulative failed fixes, consecutive stalled diagnoses, ruled-out approaches and the next model's specific question.
4. Use one existing canonical status or task record where authorized. Keep prior handovers dated. When a snapshot accompanies a handover, link it from the record.
