# Optional upstream components

MOSS core instructions work without local tools. The approved optional pins and acceptance scopes are recorded in [P2_TOOLCHAIN_LOCK.yaml](P2_TOOLCHAIN_LOCK.yaml). P2-R3/R4 introduced verified Windows scanner entries and approved Superpowers 7.1.0 for the isolated acceptance scope. Tool installation still requires explicit authorization.

| Component | Approved optional pin | License | Platform, dependencies, and official sources | Integration in MOSS |
|---|---|---|---|---|
| OpenSpec | `v2.3.0` | MIT | Node.js >=22.20.0. Direct npm dependencies include `skills`, `yaml`, and `zod`. Upstream supports Codex via Agent Skills and documents Windows project installations. [Release](https://github.com/Fission-AI/OpenSpec/releases/tag/v2.3.0), [license](https://github.com/Fission-AI/OpenSpec/blob/v2.3.0/LICENSE), [package metadata](https://github.com/Fission-AI/OpenSpec/blob/v2.3.0/package.json), [supported tools](https://openspec.dev/docs/supported-tools) | PASS for the project-scoped Windows standalone CLI and the P2-R2 synthetic change lifecycle. |
| Superpowers | `v7.1.0` | MIT | Upstream documents Codex desktop and CLI installation. Individual skills depend on the host's available tools. [Release](https://github.com/obra/superpowers/releases/tag/v7.1.0), [license](https://github.com/obra/superpowers/blob/v7.1.0/LICENSE), [host support](https://github.com/obra/superpowers/blob/v7.1.0/README.md#installation) | PASS for the P2-R2 isolated Windows host acceptance. Automatic selection in the online host remains UNVERIFIED. |
| Gitleaks | `v8.30.1` | MIT | Windows x86, x64, and ARM64 binaries are offered. Source builds use the Go 1.24.11 version declared in `go.mod`. [Release and assets](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1), [license](https://github.com/gitleaks/gitleaks/blob/v8.30.1/LICENSE), [Go dependencies](https://github.com/gitleaks/gitleaks/blob/v8.30.1/go.mod) | PASS for Windows x64 synthetic directory and Git-history scans with full redaction. |
| Semgrep Community Edition | `v1.189.0` | LGPL-2.1-or-later | Python >=3.10. Upstream lists Linux, supported macOS platforms, and Windows (Beta). Review any selected rule set independently when one is adopted. [Release](https://github.com/semgrep/semgrep/releases/tag/v1.189.0), [license and Python dependencies](https://github.com/semgrep/semgrep/blob/v1.189.0/cli/pyproject.toml), [platform requirements](https://docs.semgrep.dev/prerequisites) | PASS for Windows x64 Python 3.11 local-rule synthetic tests. Cloud and registry behavior remain UNVERIFIED. |

Record an exact tested version, installation source, platform, and test evidence before changing any runtime status to PASS.

## Portable integration

The packaged toolchain validator reports discovery, exact version, executable or manifest path, SHA-256 and source status. A matching Superpowers manifest leaves current host invocation UNVERIFIED until a host observation is available. For Semgrep, SourceStatus checks the official wheel. InstallStatus checks the approved SHA-256 of the Windows venv and launch chain. ExecutionStatus reports the actual version invocation after installation validation. Each venv location may require its own reviewed runtime SHA-256. The P2-R3/R4 receipt and runtime observations apply to that specific installation.

Use [portable setup](INSTALLATION.md) for authorized installation and fallbacks. New pins require reviewed provenance and runtime evidence. The [historical Superpowers lock](history/P2_TOOLCHAIN_LOCK.7.0.2.yaml) remains available for audit.
