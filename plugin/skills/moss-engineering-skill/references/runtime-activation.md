# Runtime activation and evidence

Use the same evidence contract in ChatGPT and Codex. Apply the main Skill's applicability gate first. For an engineering task on which MOSS participates, put the start panel before the first substantive answer. If the task is unrelated, skip the engineering workflow and the panel. An unloaded Skill cannot reliably display its own absence.

## Presentation

Render the title MOSS-Engineering-skill 运行状态, followed by host, observed version, invocation, main Skill, rule application, actual resources, rule-to-action pairs, each upstream tool, and evidence state. ChatGPT uses Markdown. Codex uses plain text with the same fields. Do not render a version inferred from the requested release or the filename.

- Start: use a compact panel with one row per tool. List actual resources and actions, and use UNVERIFIED for unavailable evidence.
- Update: show the panel again only when a displayed state, resource, applied action or tool result changes. Keep the prior panel digest in current context if the helper is used.
- End: show the detailed panel, including activation event and evidence references, individual resource source and version, rule IDs with concrete actions, separate tool version and task execution evidence, and run/project/task/worktree/HEAD/fingerprint context when known. Keep this in the conversation by default.

## Evidence and host boundaries

| Dimension | Evidence required |
|---|---|
| AUTO | A current-turn host event explicitly selecting MOSS automatically. Do not infer `AUTO` from `allow_implicit_invocation`, cache or manifest presence, model choice, generic hooks or an active read. |
| EXPLICIT | Current-turn host selection or host-parsed skill reference. Quoted examples, plain mentions and prompt text alone leave invocation UNVERIFIED. |
| LOADED | Actual successful MOSS main SKILL.md body delivery or read this run. Record the version and resource path where observable and distinguish host body delivery from active reads. Conflicting positive and negative records or a conflicting known version leave loading UNVERIFIED. |
| NOT LOADED | Explicit current-turn negative host evidence for MOSS. Missing events and file existence alone leave loading UNVERIFIED. |
| APPLIED | The main Skill is LOADED and a specific rule is tied to a concrete current-run action or decision and a traceable reference. Reading or paraphrasing a rule leaves application UNVERIFIED. |
| AVAILABLE · NOT EXECUTED | Confirmed availability and current-run evidence that the task operation did not execute. Failure to observe execution alone leaves it UNVERIFIED. |
| TOOL EXECUTED · PASS / FAIL | Observed task operation and supported result. An observed execution with unknown outcome is TOOL EXECUTED · UNVERIFIED. A version probe is not a task execution. Command text, an attempt that never started and an installation are not execution evidence. |
| BLOCKED | Required tool unavailable or a confirmed unmet prerequisite prevented the operation from running. Include the reason when supplied. |

For ChatGPT, use current host-provided selections, explicit body/load evidence and current tool results. Discovery only establishes availability. Where the interface does not expose automatic selection or negative load evidence, report UNVERIFIED and show verified dimensions independently.

For Codex, use current structured selections and actual completed tool results. Prompt-submit, post-tool and stop are lifecycle evidence only. Tool call status and a structured exit code can support task results when correlated with the operation. Missing exit codes remain missing. Hooks require separate trust and authorization. The portable Skill does not depend on hooks or a separate App Server client.

## Identity, scope and evidence state

- Record the private ID from the approved toolchain lock, plugin and Skill names `moss-engineering-skill`, and the qualified Skill ID `moss-engineering-skill:moss-engineering-skill`. Require a verified host-to-canonical mapping when native IDs differ. A path ending in SKILL.md carries no identity on its own.
- Match the trusted resource root plus the exact member `skills/moss-engineering-skill/SKILL.md`. Compare the actual read body SHA-256 to the independently approved inventory. For other members match the role and exact relative path under references, templates or scripts. Resolve Windows separators and host resource locators only under the mapped root. Use the installed manifest or host registry for the actual numeric version. Report missing or conflicting metadata as UNVERIFIED. Do not infer the version from a request, path or prior session.
- Distinguish installed content from a local candidate. A successful verified local read may say LOADED only with the label 本地候选 ZIP · 主动读取. Invocation remains UNVERIFIED. A read establishes neither host delivery nor a rule action.
- Use TRACEABLE only after resolving the original observation, comparing its independent digest, type, content, lifetime and complete owner context, and checking for omitted or contradictory observations. Use REFERENCED for pointers whose originals are unavailable or unconfirmed. Use UNVERIFIED for absent evidence or missing required identity context. Resolve each dimension separately. One valid item cannot validate another. Treat an unreadable, changed or expired source as insufficient.
- A prior panel, test fixture, local simulation, generic lifecycle event or status label is never proof of current host activity. Label simulations in the panel and summary. Keep live acceptance UNVERIFIED until tested on each host.

## Host adapters

ChatGPT can use a visible structured selection, a successful current resource read or a tool result with established provenance. Do not assume access to scheduler logs or administrator analytics. A text mention, including a quoted command, cannot establish EXPLICIT. Keep the invocation unknown when selection is hidden.

In Codex, UserPromptSubmit observes submission, PostToolUse observes a tool lifecycle event including possible failure, and Stop marks a stopping point. None proves Skill selection or a rule decision. Bind a structured Skill selection to its actual thread and turn. Verify content delivery separately. Even implicit-use telemetry may reflect a file read or shell heuristic. Never map it directly to AUTO. Hooks and telemetry require separate authorization and trust review. Never enable them from this Skill.

## Optional verifier

The [runtime evidence helper source](../../../../scripts/runtime_evidence.py) (`../scripts/runtime_evidence.py` in the installed bundle) uses UTF-8 JSON. Stdin contains claims only. The default CLI never grants positive states from those claims alone. `--panel` emits text only. `--simulation` accepts a synthetic claim and fixture envelope for labeled replay only. The helper writes no logs and discovers no host data on its own. On a host without Python, use the same checks against original resources and event results. Degrade unresolved dimensions.

- Keep schema_version 1. task_kind engineering enables the panel. Other classified tasks suppress it and discard participation evidence. Omission preserves a legacy JSON summary without a panel. Use phase start, update or end. For an unchanged same-run update, previous_panel contains run_id and panel_digest. A display digest is only for suppressing duplicates.
- Use fresh, non-sensitive, opaque run_id, session_id and turn_id. Include platform (chatgpt or codex), project_id, task_id and moss_version. Bind worktree, head and fingerprint when known. A known unborn HEAD uses null. Use safe aliases for host IDs containing personal or unsupported characters. Never copy secrets into identifiers.
- Every event carries the parent run_id, current_turn true, observed true and a unique opaque evidence_ref. Include the four identity fields plugin_id, plugin_name, skill_id and skill_name plus version and origin for invocation, resource, negative and rule events. Mark origin installed only when independently confirmed. Missing required fields prevent promotion.
- Invocation uses mode, source and event_type. Only an actual host automatic selection can map to host_event / skill_auto_selected. Map verified explicit selections or parsed references to skill_explicitly_selected or skill_reference_parsed. These labels are normalized event types, without any assumption that native hooks use these names.
- skill.resources contains role, path, canonical_path, body_sha256, read_success and source (host_load_event or active_resource_read). A negative host event uses skill.negative_evidence with source host_event and event_type skill_not_loaded. rule_application entries need rule_id and action_id tied to the actual decision. Emit APPLIED only after verifying the main read and that decision.
- Each tool has name, required and availability. Keep availability_evidence and version_probe separate from execution. Require a task action and an observed result, with exit_code when known. Use no_execution_evidence with no_task_execution or blocked_evidence with prerequisite_blocked and reason_id when applicable. Bind the tool name and requirement to the original. Report unresolved conflicts as UNVERIFIED.

### Python integration boundary

Only a trusted in-process adapter with independent access to current originals may call `normalize(claim, source=...)` for live verification. Never construct the trusted source from the claim, copied history, synthetic events or caller-provided URLs. A digest checks integrity against its pin. The trusted collector must establish authenticity and completeness. This release includes no automatic native host collector.

1. Supply `EvidenceSource(kind, scope, package, pins, fetch, binding=...)`. The kind must match the actual platform. Establish the current scope from the host. Supply package identity fields, version, version_source, origin, root and independently verified member digests. Load the private deployment binding through the [identity helper source](../../../../scripts/plugin_identity.py) with an independently approved file SHA-256. The sidecar provides the expected platform-specific plugin ID. It supplies no host events. A missing or conflicting binding, or a missing reliable package catalog, precludes live verification.
2. Provide pins keyed by opaque reference for all relevant records in this turn and operation. fetch resolves each ID to the original sanitized JSON bytes from the trusted adapter. No paths from claims are opened. Each record has source equal to kind, scope, kind of observation, event, observed_at and expires_at in integer Unix seconds. The event must match the cited observation exactly. Observation kinds are invocation, resource, negative, rule and `tool/<lowercase name>/<event field>/<required 0 or 1>`. Original availability and execution records must agree. Never derive pins from untrusted submissions.
3. For authorized local inspection, `read_candidate(path, expected_sha256, current)` takes a separate trusted archive pin and current context. It checks manifest, lock, front matter and body in the pinned ZIP and returns a claim and local source. Verification reopens the archive and checks for changes. Its read receipt expires in ten minutes. It cannot establish host selection, installation, tool use or rule application.
4. Exclude full commands, raw prompts, transcripts, credentials, personal details and tool output. Store only the minimum allowlisted observations when explicitly authorized. Never persist a host log by default.
5. Pass task facts and the current trusted catalog as Python keyword arguments for recommendations. An actual model requires a current `model` event with source `host_event` and type `host_model_observed`. A host switch needs a separately pinned `model_switch` event with prior and resulting models, or an explicit unchanged observation. Missing evidence yields UNVERIFIED. Simulated records leave the actual model field unverified.
6. API fallback observations use a separately pinned `api_dispatch` event with source `api_adapter`, type `api_dispatch_outcome`, and the Boolean fields `fallback_attempted` and `fallback_succeeded`. A true success requires a true attempt. This reports API adapter activity, separate from host model control. Omit unsupported claims and show UNVERIFIED.

<!-- Installed resource routes checked by the packager.
[Installed bundle route](../scripts/runtime_evidence.py)
[Installed bundle route](../scripts/plugin_identity.py)
-->
