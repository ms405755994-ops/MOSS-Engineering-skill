# Privacy Policy

**Effective date:** 14 December 2026

This policy applies to **MOSS-Engineering-skill (MOSS)**, including the source code, Skill instructions, scripts, documentation, and downloadable packages published in this repository.

**Maintainer:** The owner of this public repository, `ms405755994-ops`  
**Support and privacy questions:** [GitHub Issues](https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues)

## 1. What MOSS is

MOSS is a software-engineering Agent Skill and a set of optional local helper scripts for use with AI coding hosts such as ChatGPT and Codex. It is distributed as files. The project does not operate a hosted application, user-account service, or MOSS-operated backend for receiving project data.

## 2. Information handled when you use MOSS

Depending on the task and the host or tools you choose, the workflow may read or process:

- prompts and instructions you provide;
- source code, project files, requirements, repository metadata, and change history;
- command output, test results, security-scan findings, and diagnostic logs; and
- project/task identifiers and handover or verification records that you choose to create.

This information is processed in the AI host or on the computer where you run the relevant tools. Local helper scripts may read files within the scope you specify and write reports or evidence to the locations you select.

## 3. Collection and transmission by the MOSS project

The MOSS source and packaged Skill do not include a MOSS-operated telemetry endpoint, analytics service, advertising tracker, or central storage service. MOSS does not automatically send your prompts, source code, project files, credentials, or local reports to the repository maintainer.

There are important exceptions under your control:

- **AI hosts:** When you use MOSS through ChatGPT, Codex, or another host, that service processes information according to its own terms, settings, and privacy policy.
- **Optional third-party tools:** You may separately install or invoke tools such as OpenSpec, Superpowers, Gitleaks, or Semgrep. Their behavior, including any network communication, is governed by their own software, configuration, and policies. MOSS does not operate or control those services.
- **Optional API adapters:** The model-dispatch helper can invoke an adapter that you explicitly provide and configure. That adapter may send the request data it receives to an external model provider. The adapter, provider, endpoint, and credentials are outside the MOSS package and are your responsibility to review and authorize.

## 4. Public repository and support requests

The source repository is public. Anything you commit, publish in a release, or post in a GitHub Issue may be visible to the public and may be copied or indexed by others. GitHub processes repository and issue activity under its own policies, including its [Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

Do not post passwords, API keys, access tokens, private source code, personal information, or unredacted logs in public issues. Share only the minimum sanitized information needed to describe a problem.

## 5. Use, sharing, and retention

The MOSS project does not receive or retain your local project data through an automatic collection service. Files and reports created by local tools remain in the locations selected by you or by the host. Their retention and deletion are under your control, subject to the behavior of your operating system and other software.

ChatGPT, Codex, GitHub, model providers, and optional third-party tools may separately collect, process, retain, or disclose information under their own policies and settings. Review those policies before sending them sensitive information. MOSS does not control their data practices.

## 6. Security

Use MOSS with the least permissions necessary. Review commands and proposed changes before execution, keep credentials out of prompts and project files, and authorize external tools or API adapters only when you understand what information they may receive. No software or transmission method can be guaranteed completely secure.

## 7. Changes to this policy

This policy may be updated when the MOSS project or its data-handling behavior changes. The effective date at the top will be revised when a new version is published. The current version is the one in this repository's default branch.

## 8. Contact

For questions about this policy or the MOSS project, open an issue at:

[https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues](https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues)
