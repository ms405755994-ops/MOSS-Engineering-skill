# Private plugin release and packaging

> **Historical reference only.** This document records the legacy private cloud release and its provenance. It is not the current public installation path. For the GitHub repository marketplace, use [Installation and invocation](INSTALLATION.md).

## Existing cloud release

- Plugin slug: `moss-engineering-skill`
- Current version checked: `0.1.0`
- Visibility and scope: PRIVATE / USER
- The plugin URL, plugin ID, and release IDs are retained in the local archive.

P0-R1 compared the 11 files returned by the current release file API against the pre-change local source ZIP and the Codex cache. The attachment API separately listed a current 0.1.0 under the same plugin ID. The APIs expose different release identifiers.

## Metadata provenance

- **PASS.** The preserved 0.1.0 source root manifest supplied the schema, name, version, and description. The cloud root adds an `author` object. All four shared values match. The cloud and cache root manifests are byte-identical.
- **PASS.** The additional `.codex-plugin/plugin.json` is present in the cloud distribution and Codex cache. Its name, version, and description match the portable manifest. Its author mirrors the cloud root author, and `skills: "./skills"` resolves to the packaged skill directory. Cloud and cache compatibility manifests compare equal as parsed JSON. Key order and trailing newlines may differ.
- **PASS.** The 9 files under `skills/` match across local 0.1.0, cloud 0.1.0, and Codex cache byte for byte.
- **UNVERIFIED.** The two additions above are attributable to the released package variant. The original submission archive and publishing trace are unavailable here, so the exact build step that inserted them and the source of the author values remain unverified. The manifest differences can be checked independently of that provenance.

## Candidate packaging

The 0.1.1 source uses the portable root `plugin.json` and `skills/` layout. The author identity and compatibility overlay from the older remote artifact are not copied into candidate source. If a later private upload produces host metadata, record any added fields and reconcile shared JSON values semantically and skill files by exact content before accepting the release.

See [OpenAI's plugin structure](https://developers.openai.com/plugins/build/plugins#plugin-structure), [installation and invocation](INSTALLATION.md), and [the P0-R1 comparison](history/P0_R1_REPORT.sanitized.md).
