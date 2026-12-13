# Privacy Policy

**Effective date:** 14 December 2026

This policy applies to **MOSS-Engineering-skill (MOSS)**, including the source code, Skill instructions, scripts, documentation, and downloadable packages published in this repository.

**Maintainer:** The owner of this public repository, `ms405755994-ops`  
**Support and privacy questions:** [GitHub Issues](https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues)

## 1. What MOSS is

MOSS is a software-engineering Agent Skill and a set of optional helper scripts for use with AI coding hosts such as ChatGPT and Codex. It is distributed as files. The project does not operate a hosted application, user-account service, or MOSS-operated backend for receiving project data.

## 2. Information that may be processed

MOSS does not ask users to provide personal data for an account or profile, and the project does not independently collect personal data through a telemetry service.

When you choose to use MOSS, the AI host or local tools may process information you provide or make available for the task, including:

- prompts and instructions, which may contain names, contact details, account handles, or other personal information you choose to include;
- source code, project documents, requirements, repository metadata, commit history, and author names or email addresses;
- command output, test results, security-scan findings, diagnostic logs, and handover records, which may contain identifiers or other personal information if present in the underlying project; and
- project or task identifiers that you choose to create.

The purposes are to provide the requested engineering workflow, inspect and modify the project within the scope you authorize, run selected local checks, and produce task reports or handovers.

## 3. How information is shared and who receives it

The MOSS source and packaged Skill do not include a MOSS-operated telemetry endpoint, analytics service, advertising tracker, or central storage service. MOSS does not automatically send your prompts, source code, project files, credentials, or local reports to the repository maintainer.

Information may be processed by other services only as part of the host or tools you choose to use:

- **AI hosts:** ChatGPT, Codex, or another AI host receives the prompts and files you submit or authorize it to access. Its processing is governed by that provider's terms, settings, and privacy policy.
- **GitHub:** GitHub receives repository activity and any issues, comments, or attachments you voluntarily submit. Public repository content and public issues may be visible to anyone.
- **Optional third-party tools:** If you separately install or invoke tools such as OpenSpec, Superpowers, Gitleaks, or Semgrep, those tools may process the files and data in the scope you select. Their behavior, including any network communication, is governed by their own software, configuration, and policies.
- **Optional API adapters and model providers:** The model-dispatch helper can invoke an adapter that you explicitly provide and configure. That adapter may send the request data it receives to an external model provider. The adapter, provider, endpoint, and credentials are outside the MOSS package and are your responsibility to review and authorize.

The MOSS project maintainer is not a recipient of your local project data unless you voluntarily share it, for example by opening a public issue or sending information through another channel.

## 4. Public repository and support requests

The source repository is public. Anything you commit, publish in a release, or post in a GitHub Issue may be visible to the public and may be copied or indexed by others. GitHub processes repository and issue activity under its own policies, including its [Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

Do not post passwords, API keys, access tokens, private source code, personal information, or unredacted logs in public issues. Share only the minimum sanitized information needed to describe a problem.

## 5. Retention

- **MOSS project services:** The project does not receive or store your prompts, source code, local reports, or other task data through a MOSS-operated collection service. No project-side retention period applies to data that the project does not receive.
- **Local files and reports:** Files and reports created by local tools remain in the locations selected by you or by the host until you or the relevant software deletes or overwrites them. MOSS does not set a separate deletion schedule.
- **AI hosts, GitHub, optional tools, and model providers:** These services may retain information under their own policies, settings, and retention schedules. MOSS does not control those periods; review the applicable provider documentation before sharing information.

## 6. Your choices and controls

You can control what you provide to MOSS and its host or tools. In particular, you can:

- avoid including personal or confidential information, or redact it before submitting prompts, files, logs, or issues;
- limit the files and folders made available to the AI host or local tools;
- choose whether to install or invoke optional third-party tools or configure an external API adapter;
- delete local reports and generated files from the locations where they were saved; and
- manage or remove information you posted to GitHub using the controls GitHub provides, subject to GitHub's policies and technical limitations.

You can also review the privacy and data controls offered by your AI host and any optional third-party provider.

## 7. Security

Use MOSS with the least permissions necessary. Review commands and proposed changes before execution, keep credentials out of prompts and project files, and authorize external tools or API adapters only when you understand what information they may receive. No software or transmission method can be guaranteed completely secure.

## 8. Changes to this policy

This policy may be updated when the MOSS project or its data-handling behavior changes. The effective date at the top will be revised when a new version is published. The current version is the one in this repository's default branch.

## 9. Contact

For questions about this policy or the MOSS project, open an issue at:

[https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues](https://github.com/ms405755994-ops/MOSS-Engineering-skill/issues)
