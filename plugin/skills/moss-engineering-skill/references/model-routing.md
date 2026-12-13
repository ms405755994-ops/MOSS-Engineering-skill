# Model routing

Read and apply this policy before issuing any Codex execution instructions. Start each instruction set with the recommended model, recommended reasoning effort, task difficulty, backup model, selection basis, upgrade condition, and switch condition. If the task is outside the MOSS applicability gate, answer directly.

## Verify what the host offers

- Use the current host picker or supported model catalog. Confirm model IDs, selectable effort and host support for changes. Hidden entries and names from prior chats do not establish availability. Assign capability tiers using the current host's documented capabilities or clearly record the judgment used.
- When there is no verified catalog, record UNVERIFIED for the model and effort and ask the user to verify their picker. Use an available equivalent if a preferred model is absent. If there is no eligible model and effort, record BLOCKED for the recommendation and identify the missing capability.
- Record which model and effort execute each phase only when the host supplies evidence. Where authorized and supported, perform a switch using the host's actual controls. Otherwise give the exact manual step, and wait for confirmation before crediting a new model. A recommendation, comparison simulation or new conversation alone does not prove a switch.

| Task difficulty | Initial choice |
|---|---|
| Simple, explicit changes | Economical available model, usually Medium. |
| Regular coding | Available GPT-6.2 class model or current equivalent, Medium. Evaluate the actual catalog each time. |
| Complex or cross-module coding | High with a model suited to the codebase. |
| Architecture, difficult bugs or system analysis | Strong model at High. Use XHigh when the work requires it and the host offers it. |
| Security audit, architecture decision or final acceptance | Strong model at High or XHigh. Seek independent review with a different available model where practical and authorized. |

For delegated work, choose by the subtask's difficulty and record the actual model and effort. Reuse valid evidence and the single approved task record. Avoid repeating plans, reads, reviews and tests whose evidence still matches the current scope and fingerprint.

## Escalation and transfer

1. On the first failure, keep the command, exit code, error log, fingerprint and test result. Locate root cause with systematic debugging and a falsifiable hypothesis.
2. After two consecutive diagnostic attempts with no evidence-backed progress, stop repeating attempts. Filter the current catalog for task capability and supported effort first. Prefer a confirmed different model family in a fresh context. If no qualified different family is available, use another qualified model in the same family, another qualified model with unconfirmed family, or a fresh context with greater supported effort where appropriate. Mark family independence UNVERIFIED when the host cannot establish it. Report the actual model where observable.
3. After three cumulative failed fixes, stop further speculative modifications and write a failure analysis covering the approved requirement, architecture, dependencies and baseline assumptions. When an architecture change is needed, wait for approval. A model switch or a fresh context preserves the cumulative repair count. Both failure and stall counters must be non-negative integers. Reject invalid handover counters explicitly before routing or recording another outcome.
4. Transfer project ID, repository and worktree, HEAD, task and original approved requirements, current source state, actual logs, attempted approaches, ruled-out causes and approaches, test results, evidence fingerprint, cumulative failed fixes, consecutive stalls, model/effort record, reason for switching and the precise unresolved question. Check continuity before acting. Use the transferred evidence to exclude failed approaches and treat earlier hypotheses as hypotheses until independently supported.

See the [optional routing helper source](../../../../scripts/model_routing.py) (`../scripts/model_routing.py` in the installed bundle). It accepts a host-verified catalog and durable progress as JSON, and computes a recommendation locally. Host selection and switch evidence come from the host.

## Task assessment and API dispatch

1. ChatGPT, Codex or a human analyzes the task and the available source evidence. Supply eight scores with rationale for complexity, code-change size, cross-module dependencies, architecture, security, migration, uncertainty and tests. Score zero for no material impact, one for a contained concern, two for a cross-cutting concern and three for major impact.
2. The [task assessment source](../../../../scripts/task_scan.py) validates those structured scores and calculates LOW, MEDIUM, HIGH or CRITICAL with fixed rules. A major architecture, security or migration risk is CRITICAL. The helper operates on supplied facts and does not scan source.
3. Recommend from the currently verified model catalog and supported effort levels. The host controls actual selection. Keep recommendations, execution observations and any switch evidence separate. When input scores or the catalog are unavailable, avoid unverified claims.

The [dispatch source](../../../../scripts/model_dispatch.py) accepts explicitly authorized, deadline-aware API adapters. A fallback attempt records invocation of a backup deployment. A fallback success requires that backup to finish within both deadlines. API retries, bounded fallbacks and cooldowns leave the current host model and durable engineering progress unchanged. Preserve progress when changing contexts. An unchanged verified diagnostic fingerprint counts as a stall. After two stalls, reassess independently. After three failed fixes, stop trial modifications.

LLMRouter informed the design only. LiteLLM status is LITELLM_ADAPTER_INTERFACE_ONLY. An approved future integration can wrap an installed SDK in a Deployment.invoke implementation that enforces transport deadlines, maps provider errors and retry-after into machine classifications, and loads credentials outside this project. Set retry and fallback ownership in one layer to avoid duplicate attempts. A future integration must prove real calls and failure paths independently. The current helper has no SDK dependency or provider credentials.

<!-- Installed resource routes checked by the packager.
[Installed bundle route](../scripts/model_routing.py)
[Installed bundle route](../scripts/task_scan.py)
[Installed bundle route](../scripts/model_dispatch.py)
-->
