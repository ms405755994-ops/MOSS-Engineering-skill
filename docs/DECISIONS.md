# Project decisions

## D001 - One skill as the product

MOSS-Engineering-skill is one primary Agent Skill. It coordinates upstream tools rather than becoming a standalone software platform.

## D002 - Portable plugin distribution

Package the skill inside a portable plugin so the same installable workflow can be used through the universal ChatGPT/Codex plugin directory. Keep the skill source in this project folder.

## D003 - Upstream tools are dependencies, not copied code

Use OpenSpec and Superpowers from their official sources when installed. Do not fork/copy their source content into this project. Provide fallback practices when a dependency is absent.

## D004 - Project files are durable memory

Use repository documentation and handover records as the source of durable project context; do not rely on chat memory alone.

## D005 - Safe by default

Read before write; inspect commands before execution; require approval for production, database writes, external APIs, deployment, remote Git changes, and destructive operations.

## D006 - One release source

Maintain this complete project directory as the sole source. Build candidate archives from the portable `plugin/` directory. Preserve the historical sibling export. Reconcile cloud metadata as parsed JSON and package skill content using exact file comparisons.

## D007 - Optional QA inside the candidate

The release uses the canonical local runner sources and version lock as packaged resources. MOSS owns project scope and orchestration. OpenSpec is the single task authority when adopted, Superpowers owns execution practices, and scanners report findings on an approved scope. Hosts can use the core Skill with the entire optional toolchain missing.

## D008 - Model routing and repair continuity

Use the current host catalog and a task-appropriate effort. Persist diagnostic evidence, ruled-out approaches and cumulative failed fixes with the project task. Keep model selection advice, actual host invocation and independent review evidence distinct.
