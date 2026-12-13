# Quality, security, and evidence

## Preflight before commands

Before running any script, test, build, migration, or tool command:
1. Read the exact command and the referenced script/configuration.
2. Identify network access, database access, filesystem writes/deletes, service restarts, cloud actions, and credential use.
3. Classify the command: LOCAL_ONLY_CANDIDATE, MOCK_REQUIRED, MANUAL_APPROVAL_REQUIRED, or UNVERIFIED.
4. Run only if safe and authorized.

## Diff coverage

Review:
- `git diff` (unstaged tracked changes)
- `git diff --cached` (staged tracked changes)
- untracked paths and their content hashes
- repository status and HEAD

Fingerprint HEAD (or null for an unborn HEAD), staged diff, unstaged diff, and sorted untracked paths with the SHA-256 of each file's contents. Use a deterministic encoding and a binary-capable diff. Include an untracked symlink as its path and link target digest. Capture the fingerprint immediately before tests, after tests, and at acceptance. Treat changed fingerprints as stale evidence, mark affected checks UNVERIFIED, and rerun them. Record the worktree and test environment with the result. Document any ignored paths used as inputs and fingerprint them separately when relevant.

## Minimum quality checks

Choose checks based on project stack and actual scripts:
- Unit tests
- Integration tests (isolated/mock environment)
- Type checking
- Lint/format check
- Build
- Regression tests
- Dependency/security scan
- Secret scan

Do not require irrelevant checks. Document why a check is omitted.

## Security checks

- Never print or paste secret values. Redact tokens, keys, passwords, cookies, private URLs, and personal data from logs.
- Inspect `.env*` key names only when necessary; do not output values.
- Treat database writes, migrations, authentication/authorization changes, production configuration, deployments, remote pushes, and destructive file operations as approval-gated.
- Gitleaks can help detect secrets; Semgrep can perform static analysis. Neither alone proves the application secure.
- Review SQL writes and database permissions in context. A textual scan is a warning aid, not a complete semantic proof.
- Review lockfile changes; require a reason and approval where project policy demands it.

## Reports

A validation report may always describe results, including failures and omissions.
Use PASS, FAIL, BLOCKED, or UNVERIFIED for every verification result. Record PASS for acceptance only when all required checks have evidence tied to the final state.
A failure report should preserve the failure, evidence, scope, and next safe diagnostic step.

## Optional Windows scan entry points

Resolve the [toolchain validator source](../../../../scripts/validate-toolchain.ps1) (`../scripts/validate-toolchain.ps1` in the installed bundle), [report-only scanner source](../../../../scripts/run-security-scan.ps1) (`../scripts/run-security-scan.ps1` in the installed bundle) and [toolchain lock source](../../../../docs/P2_TOOLCHAIN_LOCK.yaml) (`../scripts/P2_TOOLCHAIN_LOCK.yaml` in the installed bundle) relative to this skill. Use PowerShell 7. In the development repository, find the same scripts under the root scripts directory and the lock under docs. They work independently of the host's plugin path.

Check versions and provenance before a scan. The [Semgrep runtime integrity helper source](../../../../scripts/semgrep-integrity.ps1) (`../scripts/semgrep-integrity.ps1` in the installed bundle) checks the Windows venv contents, console launcher bindings and the selected Python executable, standard library and DLLs against an approved runtime SHA-256. The validator independently checks the official wheel SHA-256 and probes the actual executable only after both gates pass. Treat missing evidence as BLOCKED and a verified mismatch as FAIL for the scan. Track newly provisioned installations with their separately reviewed runtime SHA-256. Keep this approved digest outside the installation that it attests. Never approve a digest merely because the validator observed it. The approved Windows base runtime and OS remain prerequisites. Use the current worktree as ProjectRoot, the approved durable ProjectId, an explicit authorized ScanRoot inside that project and a new ReportDirectory outside the project. Pass only an approved local rule file as SemgrepRules. Request Git history separately. The runner pins audited history to the confirmed HEAD, uses complete Gitleaks redaction, and uses local Semgrep CE with metrics and automatic repair disabled. The scripts do not install dependencies, hooks, or publish anything. Keep the reports local. Raw scanner output, matches and source lines are excluded from the normalized report.

A clean scan for the actual scope is PASS. Findings and scanner errors both produce FAIL with distinct outcomes. Missing tools, rules or Git prerequisites are BLOCKED. Incomplete coverage and changed scan inputs are UNVERIFIED. A completed scan with findings records usable diagnostics and a failed acceptance check. Overall project safety requires separate evidence and review.

Use the basic MOSS workflow with any or all tools missing. Continue authorized manual review and leave the affected automation BLOCKED.

<!-- Installed resource routes checked by the packager.
[Installed bundle route](../scripts/validate-toolchain.ps1)
[Installed bundle route](../scripts/run-security-scan.ps1)
[Installed bundle route](../scripts/P2_TOOLCHAIN_LOCK.yaml)
[Installed bundle route](../scripts/semgrep-integrity.ps1)
-->
