# Project status

- Project ID is MOSS-Engineering-skill.
- Current target is the 0.1.5 candidate for public identity separation and model routing. Historical 0.1.4-R2, R3 and R4 evidence remains local. The 0.1.5 handover is in the ignored candidate directory.
- The GitHub repository is Public and contains the MIT License. The repository-scoped Git-backed marketplace is defined at `.agents/plugins/marketplace.json`; its plugin entry uses `source: local` and `path: ./plugin` because the package is in the same repository. See [installation instructions](docs/INSTALLATION.md).
- Codex / ChatGPT desktop marketplace installation and runtime acceptance remain **UNVERIFIED** until tested in those host clients. Universal public Plugins Directory publication remains a separate process and is not claimed by the repository marketplace.
- R2 local acceptance（本地归档，未公开） records final tests, checksums, host limitations and rollback. Cloud publication and real dual-host R2 validation remain UNVERIFIED.
- Codex host supplied the 0.1.3 cache used as the feature baseline. Cloud release state was not rechecked for this task.
- The local development checkout was previously observed with an unborn HEAD; the public GitHub remote has a published `main` branch.

| Check | Status | Evidence |
|---|---|---|
| 0.1.3 host baseline and pre-change source | PASS | Exact backups and SHA-256 in the 0.1.4 release evidence. |
| 0.1.4 local panel and package | PASS | [Local test report](docs/0.1.4_RUNTIME_TEST_REPORT.md) and candidate checksums（本地归档，未公开）. |
| 0.1.4 real ChatGPT and Codex invocation | UNVERIFIED | [Host compatibility and AUTO limitations](docs/0.1.4_HOST_COMPATIBILITY.md). |
| P0 and P2 baseline preservation | PASS | Original 27- and 38-file backups, file manifests and archived 0.1.1 SHA-256. |
| Optional Windows tools and official pins | PASS | [Toolchain lock](docs/P2_TOOLCHAIN_LOCK.yaml), historical accepted scopes and current R5 tool discovery. |
| Model routing and continuity | PASS | [Policy](MODEL_ROUTING_POLICY.md), verified catalog discovery and simulated behavioral tests. |
| Report-only QA and portability | PASS | Native packaged entry-point checks with temporary fixtures. |
| Revised local 0.1.2 candidate build | PASS | [P2-R7 report](docs/P2_R7_REMEDIATION_REPORT.md) and R7 SHA-256 manifest（本地归档，未公开）. |
| Original local 0.1.2 candidate preserved | PASS | [P2-R6 report](docs/P2_R6_RELEASE_CANDIDATE_REPORT.md) and R6 SHA-256 manifest（本地归档，未公开）. |
| GitHub repository visibility and MIT license | PASS | Public repository and root [LICENSE](LICENSE). |
| Git-backed repository marketplace manifest | PASS | [.agents/plugins/marketplace.json](.agents/plugins/marketplace.json). |
| Codex / ChatGPT desktop marketplace installation | UNVERIFIED | Requires a user-side test in a supported host client. |
| Universal public Plugins Directory publication | BLOCKED | Separate publisher verification and review are required. |
| Git history on local development checkout | BLOCKED | Historical local checkout had an unborn HEAD; the GitHub remote has published history. |
| 0.1.2 model switch and dual-host invocation | UNVERIFIED | Candidate host tests and independent review remain pending. |
| Formal cloud release acceptance | UNVERIFIED | Independent review and separate authorization are required. |

Historical P0 evidence lives in [P0_R1_REPORT.md](docs/history/P0_R1_REPORT.sanitized.md). Review [P2-R5 integration](docs/P2_R5_FINAL_INTEGRATION_REPORT.md) and detached evidence（本地归档，未公开） for the candidate.
