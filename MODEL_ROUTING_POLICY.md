# MOSS model routing policy

The packaged [model routing reference](plugin/skills/moss-engineering-skill/references/model-routing.md) defines the required fields, verified catalog, effort levels, evidence and escalation thresholds. The [main Skill](plugin/skills/moss-engineering-skill/SKILL.md) requires this policy before issuing Codex execution instructions. Preserve the repair count and the rationale across contexts using the [handover template](plugin/skills/moss-engineering-skill/templates/task-handover.md).

The optional [routing helper](scripts/model_routing.py) reads JSON from standard input. Supply difficulty (simple, regular, complex, architecture or critical), a verified catalog of id, tier and efforts records, and relevant progress and host capability flags. Supply family metadata only when confirmed. Once two diagnoses stall, the helper prioritizes a capable different family before a same-family model. It preserves the established effort and ability floor and can fall back to a fresh context. Provide null when the catalog cannot be confirmed. The helper returns a recommendation and action. A host observation is required to claim an actual invocation or switch.

1. Analyze the task and repository evidence in ChatGPT, Codex or a human review. Record a rationale and a 0–3 score for each of the eight task dimensions.
2. Pass those scores to the [structured task assessment](scripts/task_scan.py). MOSS validates the input and calculates LOW, MEDIUM, HIGH or CRITICAL using fixed decision rules. The helper takes structured input and does not scan a repository.
3. Use the current host model catalog for model and effort recommendations. The host decides the actual model. Record actual execution only when the host supplies credible evidence.

Use the [API dispatch helper](scripts/model_dispatch.py) only with an authorized deadline-aware adapter. Its fallback-attempt and fallback-success results describe distinct API adapter events. API failure handling leaves the current Codex session and the engineering repair count unchanged.

Restart a diagnostic streak only when new evidence advances the diagnosis. Keep the cumulative failure count for the same approved task through every context change. Both counters must be non-negative integers when present. The helper rejects negative, fractional, Boolean and string values. Store ruled-out approaches by stable identifiers so a new context can reject repeats.
