# Installation and invocation

The current formal private version is 0.1.1. The 0.1.2 ZIP in dist is a local candidate. Record the actual version loaded for any future authorized host test. The P0 installation notes preserve the historical 0.1.0 release evidence.

## ChatGPT

1. After approval to use the candidate, open the appropriate private plugin entry in the same authorized account.
2. Install or enable it where required and start a fresh chat.
3. Use the `@` picker to select the plugin or the skill where exposed. Record the selected item.
4. Supply files through an authorized surface. Run an implicit positive and a negative control in separate fresh conversations.

## Codex

1. After approval to use the candidate, select the appropriate private plugin source in Codex desktop or use `/plugins` in Codex CLI.
2. Start a fresh session. Select the skill in the desktop composer or use `$` or `/skills` where supported in CLI.
3. For a separate filesystem-skill test, use an authorized isolated project's `.agents/skills/moss-engineering-skill/` path. Record that method separately from plugin loading.
4. Record the selected skill, version, loaded resource evidence, and results for explicit, implicit positive, and negative cases.

Optional tools are documented in [UPSTREAMS.md](UPSTREAMS.md). The plugin package does not install them.

## Portable Windows QA

1. Use PowerShell 7 to run the QA scripts from the installed Skill's scripts folder or from the development repository's scripts folder. The Skill links to the shipped copies and the adjacent version lock.
2. Run validate-toolchain.ps1 with -AsJson. The default independent tool directory sits under LOCALAPPDATA, and Superpowers discovery uses the active CODEX_HOME cache. Use -ToolRoot and -CodexHome to select alternatives. Use -UsePath only to opt in to native executable discovery on the current process PATH.
3. Review [the upstream list](UPSTREAMS.md) and [the version lock](P2_TOOLCHAIN_LOCK.yaml) before an authorized install. Use the upstream standalone Windows OpenSpec binary, the official host Superpowers marketplace, the Windows x64 Gitleaks release and a dedicated Semgrep Windows venv. Verify release hashes and the installed version. Retain the official Semgrep wheel at the venv root. Separately verify and approve the runtime fingerprint for that installation. Compare installed payloads with independently verified wheels and inspect installer-generated launchers and interpreter binding before enrolling. Run the toolchain validator to observe the runtime SHA-256 and compare it with independently reviewed evidence. Supply the approved digest with -SemgrepRuntimeSHA256 to both entry points when using a different install. Keep approved digests outside the venv. Moving a venv can leave absolute launcher bindings to the old folder. Provision a venv for the new location before approving its digest.
4. Run run-security-scan.ps1 with an explicit project root, stable project ID, approved scope, a new report directory outside the project, and an approved local rule file. Opt in to Git history separately. Keep the resulting report local.

The core Skill remains usable with zero tools. Reuse approved project requirements and tasks when OpenSpec is missing. Use the core MOSS workflow when Superpowers is missing. Missing security scanners render the corresponding scan BLOCKED.
