# Installation and invocation

MOSS is available from the public GitHub repository as a Git-backed plugin marketplace. This route does not require the maintainer to publish through the universal OpenAI Plugins Directory.

## Register the marketplace from Codex CLI

Requirements: a current Codex CLI version that supports plugin marketplaces and the `codex plugin marketplace` command.

1. Add the repository marketplace:

   ```bash
   codex plugin marketplace add ms405755994-ops/MOSS-Engineering-skill --ref main --sparse .agents/plugins --sparse plugin
   ```

2. Confirm that Codex has registered the marketplace:

   ```bash
   codex plugin marketplace list
   ```

3. The command registers and tracks the Git-backed source. Use the supported ChatGPT desktop app / Work mode or Codex in the ChatGPT desktop app to install and test the local plugin:
   - Open or restart the desktop app.
   - Open the Plugins Directory.
   - Choose **MOSS Engineering**.
   - Select **MOSS Engineering Skill** and choose **Install plugin**.
   - Start a new conversation or Codex session before testing.

### Refresh or remove

```bash
codex plugin marketplace upgrade moss-engineering
codex plugin marketplace remove moss-engineering
```

## Repository-scoped installation in ChatGPT desktop / Codex desktop

The desktop app can read a repository-scoped marketplace at `.agents/plugins/marketplace.json`.

1. Clone the public repository:

   ```bash
   git clone https://github.com/ms405755994-ops/MOSS-Engineering-skill.git
   ```

2. Open the cloned repository folder in ChatGPT desktop Work mode or in Codex within the ChatGPT desktop app.
3. Restart the desktop app if the marketplace source is not yet listed.
4. Open the Plugins Directory, choose **MOSS Engineering**, and install **MOSS Engineering Skill**.
5. Start a new conversation or Codex session before testing.

Marketplace support and visibility can vary by client surface and version. This repository marketplace is a user-added Git source, not a listing in the universal public Plugins Directory. It should not be expected to appear automatically in ChatGPT web or in every account's global plugin search.

## One-click Windows install / update

Download and run [`scripts/install-moss.cmd`](https://raw.githubusercontent.com/ms405755994-ops/MOSS-Engineering-skill/main/scripts/install-moss.cmd).

The script is intended for Windows 10/11 with Git for Windows and a Codex CLI that supports `codex plugin` and `codex plugin marketplace`.

1. Run the CMD file.
2. Select the default Codex profile for a normal single-profile installation, or choose the custom `CODEX_HOME` option for a separate profile / dual-account setup.
3. Confirm the displayed target path.
4. The script registers the marketplace if missing, upgrades the Git-backed marketplace, runs `codex plugin add moss-engineering-skill@moss-engineering`, and verifies the installed plugin via `codex plugin list --json`.
5. Start a new Codex session or restart the selected desktop app when convenient.

The script uses a process-local `CODEX_HOME` override and restores the caller's environment when it exits. It does not write user or machine environment variables, copy or alter `auth.json`, edit another profile, close running Codex windows, or change the Codex desktop Electron data directory. If the selected profile's configuration cannot be loaded (for example, because the installed CLI rejects a setting), the script stops and reports the error; it does not rewrite `config.toml`.

For automation with a known profile, run:

```cmd
install-moss.cmd --home "C:\\full\\path\\to\\CODEX_HOME"
```

## Direct Agent Skill installation (fallback)

If a user's Codex client supports Agent Skills but not plugin marketplaces, install the Skill folder directly:

- User-wide installation: copy `plugin/skills/moss-engineering-skill/` into `~/.agents/skills/moss-engineering-skill/`.
- Project-only installation: copy it into `.agents/skills/moss-engineering-skill/` in the target repository.

Start a new agent session after copying the folder. This fallback installs the Agent Skill, not the plugin marketplace entry.

## Security and optional tools

MOSS has no MOSS-operated login service or hosted backend. Users install from the public repository and run the Skill in their own host and project environment. Review the [privacy policy](../PRIVACY.md) before use.

The core Skill remains usable with zero optional tools. OpenSpec, Superpowers, Gitleaks, and Semgrep are not silently installed by the plugin. Follow [UPSTREAMS.md](UPSTREAMS.md) and the [toolchain lock](P2_TOOLCHAIN_LOCK.yaml) before any separately authorized installation.

## Portable Windows QA

1. Use PowerShell 7 to run the QA scripts from the installed Skill's scripts folder or from the development repository's scripts folder. The Skill links to the shipped copies and the adjacent version lock.
2. Run validate-toolchain.ps1 with -AsJson. The default independent tool directory sits under LOCALAPPDATA, and Superpowers discovery uses the active CODEX_HOME cache. Use -ToolRoot and -CodexHome to select alternatives. Use -UsePath only to opt in to native executable discovery on the current process PATH.
3. Review [the upstream list](UPSTREAMS.md) and [the version lock](P2_TOOLCHAIN_LOCK.yaml) before an authorized install. Use the upstream standalone Windows OpenSpec binary, the official host Superpowers marketplace, the Windows x64 Gitleaks release and a dedicated Semgrep Windows venv. Verify release hashes and the installed version. Retain the official Semgrep wheel at the venv root. Separately verify and approve the runtime fingerprint for that installation. Compare installed payloads with independently verified wheels and inspect installer-generated launchers and interpreter binding before enrolling. Run the toolchain validator to observe the runtime SHA-256 and compare it with independently reviewed evidence. Supply the approved digest with -SemgrepRuntimeSHA256 to both entry points when using a different install. Keep approved digests outside the venv. Moving a venv can leave absolute launcher bindings to the old folder. Provision a venv for the new location before approving its digest.
4. Run run-security-scan.ps1 with an explicit project root, stable project ID, approved scope, a new report directory outside the project, and an approved local rule file. Opt in to Git history separately. Keep the resulting report local.

The core Skill remains usable with zero tools. Reuse approved project requirements and tasks when OpenSpec is missing. Use the core MOSS workflow when Superpowers is missing. Missing security scanners render the corresponding scan BLOCKED.
