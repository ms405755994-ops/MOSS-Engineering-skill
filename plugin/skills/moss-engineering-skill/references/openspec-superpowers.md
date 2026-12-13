# OpenSpec and Superpowers integration

## Responsibility boundary

- OpenSpec owns the change record: proposal, specifications, design, task checklist, validation and archive, when installed and adopted by the project.
- Superpowers owns execution practices: test-driven development, systematic debugging, code review and disciplined implementation, when installed.
- MOSS coordinates identity, memory, routing, evidence and handoff. If Superpowers is unavailable, use the core MOSS development, debugging and test workflow.

## Avoid duplicate planning

When an active OpenSpec change exists:
- Use its proposal/specs/design/tasks as the single planning source.
- Do not create a parallel brainstorming/design/implementation plan in Superpowers.
- Use Superpowers implementation/debug/review practices against the approved tasks.
- Update the authoritative OpenSpec task status and archive only according to project policy.

When OpenSpec is not installed:
- Use the project's existing issue/spec/plan convention.
- If no convention exists, create one concise task plan only after approval.
- State clearly that the OpenSpec integration is unavailable; do not fabricate OpenSpec artifacts.

## Installation and version policy

- Run the bundled [toolchain validator source](../../../../scripts/validate-toolchain.ps1) (`../scripts/validate-toolchain.ps1` in the installed bundle) on Windows using the local install or authorized discovery scope. Confirm actual Superpowers skills and invocation in the host; a matching cache manifest alone leaves invocation UNVERIFIED. A missing automation capability is BLOCKED.
- Read current upstream installation instructions.
- Do not install tools automatically without explicit user approval.
- Prefer a tested/pinned version in project setup records.
- Re-run compatibility checks before upgrading.

Upstream references:
- OpenSpec: https://github.com/Fission-AI/OpenSpec
- OpenSpec supported tools: https://openspec.dev/docs/supported-tools
- Superpowers: https://github.com/obra/superpowers

<!-- Installed resource routes checked by the packager.
[Installed bundle route](../scripts/validate-toolchain.ps1)
-->
