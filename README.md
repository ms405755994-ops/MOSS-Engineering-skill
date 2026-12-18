# MOSS Skill

A portable software-engineering Agent Skill for Codex and supported ChatGPT desktop workflows. MOSS guides project context, requirements, architecture, implementation, debugging, verification, security review, and handover.

## Install from the GitHub plugin marketplace

MOSS is distributed through this repository's Git-backed plugin marketplace. Each user adds the public repository to their own Codex environment; no MOSS account, API key, or access to the maintainer's OpenAI account is required.

### Add the marketplace from Codex CLI

Run these commands in a terminal:

```bash
codex plugin marketplace add ms405755994-ops/MOSS-Engineering-skill --ref main --sparse .agents/plugins --sparse plugin
codex plugin marketplace list
```

This registers and tracks the Git-backed marketplace source. To install the plugin, open the supported ChatGPT desktop app / Work mode or Codex in the ChatGPT desktop app, restart the app if needed, open the Plugins Directory, choose **MOSS Engineering**, and install **MOSS Engineering Skill**.

To refresh or remove the marketplace later:

```bash
codex plugin marketplace upgrade moss-engineering
codex plugin marketplace remove moss-engineering
```

### Add it as a repository marketplace in the desktop app

Clone this repository and open the repository folder in ChatGPT desktop Work mode or in Codex within the ChatGPT desktop app. Restart the desktop app, open the Plugins Directory, choose **MOSS Engineering**, and install **MOSS Engineering Skill**.

The repository marketplace is a user-added Git source. It is not an entry in the universal public Plugins Directory shared by ChatGPT and Codex. Availability of repo marketplaces depends on the client surface and version. The universal directory is a separate publication and review process.

See [installation details](docs/INSTALLATION.md), [privacy policy](PRIVACY.md), and [support / issue tracker](https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues).

### One-click Windows install / update

Windows users can download and run [`scripts/install-moss.cmd`](https://raw.githubusercontent.com/ms405755994-ops/MOSS-Engineering-skill/main/scripts/install-moss.cmd). It detects an existing MOSS marketplace, refreshes it from GitHub, installs or refreshes the plugin, and verifies the installed version.

- Choose the default profile for a normal single-profile Codex installation.
- Choose the custom `CODEX_HOME` option for a separate Codex profile or dual-account setup.
- The script scopes CLI operations to the selected `CODEX_HOME` for that process only. It does not edit system/user environment variables, copy authentication data, close Codex windows, or modify another profile.
- If the selected profile's Codex configuration cannot be loaded, the script stops without trying to repair it.
- Start a new Codex session (or restart the selected desktop app when convenient) after a successful update.

Command-line usage for a known profile:

```cmd
install-moss.cmd --home "C:\\full\\path\\to\\CODEX_HOME"
```

## Source and release layout

- This directory is the canonical source and the public Git repository.
- `plugin/` contains the portable plugin manifest and the single packaged skill.
- `.agents/plugins/marketplace.json` declares the Git-backed repository marketplace.
- `docs/` records project decisions, optional tool pins, and distribution procedures.
- `scripts/` contains local packaging, evidence, and test helpers.
- [`architecture-intelligence/`](architecture-intelligence/ARCHITECTURE_HEALTH.md) monitors architecture health, upstream projects, and benchmark evidence through GitHub Actions.
- `dist/` contains generated candidates and detached test evidence. `backups/` contains the original P0 backup. Both are excluded from Git.
- The sibling `MOSS-Engineering-skill-plugin` directory is the preserved 0.1.0 export. Future exports are generated from this repository.

## Local development

Run from the source root in PowerShell. The helpers use Python 3.11+ standard library and Git. The local worktree test uses Git with `worktree add --orphan` support. Building to a new path uses a same-directory hard link to publish the completed ZIP without replacing existing data.

```powershell
python -B scripts/package_plugin.py --check
python -B -m unittest discover -s scripts -p 'test_*.py' -v
python -B scripts/package_plugin.py
```

The build writes to `dist/moss-engineering-skill-<version>.zip`. Repeating the build produces the same bytes for the same source files. An existing different archive is rejected. For an independent rebuild, pass `--output` with a new ZIP path.

The packager includes the canonical QA scripts, optional model routing helper and toolchain lock under the Skill's scripts directory. On any Windows computer with PowerShell 7, run the packaged validator to discover approved tools. An explicit tool root and Codex home can be supplied for custom installs. See [portable setup](docs/INSTALLATION.md) and the [model policy](MODEL_ROUTING_POLICY.md).

Capture worktree evidence before and after testing. Supply a stable project ID, task ID, and an approval reference identifying the current approved target revision. Attach the JSON to the handover and use `check` to compare it when resuming. The fingerprint covers Git-visible changes. Evidence outputs are kept outside this coverage in the ignored `dist/` directory. Record ignored test inputs separately when relevant.

```powershell
python -B scripts/project_evidence.py snapshot --project-id MOSS-Engineering-skill --task-id P0-R1 --approved-target 0.1.1-P0-R1 | Set-Content -LiteralPath dist/p0-r1-handover.json -Encoding utf8NoBOM
python -B scripts/project_evidence.py check --project-id MOSS-Engineering-skill --task-id P0-R1 --approved-target 0.1.1-P0-R1 --handover dist/p0-r1-handover.json
```

The second command uses the applicable handover JSON. For P0-R1, the completed run stores its before and after snapshots in `dist/P0_R1_EVIDENCE.json`.

## Status and boundaries

The GitHub repository is public and distributed under the MIT License. The repository-scoped marketplace is configured for self-service installation. Actual installation and runtime acceptance in Codex and ChatGPT desktop remain **UNVERIFIED** until tested in those host clients. Publication to the universal public Plugins Directory is a separate process and is not claimed by this repository marketplace.

The core skill uses approved project files and works without OpenSpec, Superpowers, Gitleaks or Semgrep. Optional automation is detected and version-checked for the current task. Missing automation is BLOCKED. The plugin does not silently install optional third-party tools.
