# MOSS Skill Intelligence Monitor

模式 · quarterly
运行 · 20261218T134905Z-519cc6e09e42，2026-12-18T13:49:05+00:00
Git HEAD · e163ade60512de4cbbae27f2d320480769c9faa4
输入摘要 · 2142cede8bea4fb3c125eedbebf3e3c514f0bb101d88732e8abfb525588fc6cd
采集前后输入一致 · True

## 架构健康

| 检查 | 状态 | 证据 |
| --- | --- | --- |
| Marketplace | PASS | Canonical packager accepted all 21 approved payload paths. |
| 职责与重复 | PASS | 已核对职责登记、文件及打包镜像；语义重叠仍需架构评审。 |
| 触发配置 | PASS | 仓库声明 allow_implicit_invocation: true。 |
| 工具锁 | PASS | openspec 2.3.0, superpowers 7.1.0, gitleaks 8.30.1, semgrep 1.189.0 |
| XMJY 项目记忆 | UNVERIFIED | 缺少当前提交的经审查宿主证据。 |
| ChatGPT × Codex 交接 | UNVERIFIED | 缺少当前提交的经审查宿主证据。 |
| 双宿主触发实测 | UNVERIFIED | 缺少当前提交的经审查宿主证据。 |
| 现有回归测试 | PASS | 160 项 |

## 安全扫描

| 检查 | 状态 | 证据 |
| --- | --- | --- |
| Gitleaks / directory | PASS | 发现 0 项 |
| Gitleaks / git-history | PASS | 发现 0 项 |
| Semgrep / local-rules | BLOCKED | 缺少受信工具、运行时或获批本地规则。 |

## 开源情报

元数据来自 GitHub 公共接口。Fork 和 Star 是采用线索，成熟度还需维护、许可、测试和实际集成证据。

### [anthropics/skills](https://github.com/anthropics/skills)

- 分类与审查状态 · Skills / CANDIDATE
- 许可 · UNVERIFIED。最近推送 · 2026-12-17T21:38:31Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · 官方示例及安装指南；Fork 24498，Star 209268。
- 成熟度 · 示例主线可追踪，逐项许可与宿主兼容性待查。
- 重叠 · Skill 结构与编写指导。集成收益 · 参考可移植性验证方法。
- 迁移成本与风险 · 低；不同素材可能有独立许可。
- [元数据](https://api.github.com/repos/anthropics/skills) · [正式发布端点](https://api.github.com/repos/anthropics/skills/releases/latest)

### [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official)

- 分类与审查状态 · Plugins / CANDIDATE
- 许可 · Apache-2.0。最近推送 · 2026-12-18T06:00:16Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · Anthropic 维护的官方插件目录；Fork 5350，Star 50148。
- 成熟度 · 目录有官方维护方，条目质量和授权逐项评估。
- 重叠 · Marketplace 元数据。集成收益 · 比较目录清单及第三方审核流程。
- 迁移成本与风险 · 低；目录和各插件许可需分别审查。
- [元数据](https://api.github.com/repos/anthropics/claude-plugins-official) · [正式发布端点](https://api.github.com/repos/anthropics/claude-plugins-official/releases/latest)

### [anthropics/claude-code](https://github.com/anthropics/claude-code)

- 分类与审查状态 · Agent Harness / CANDIDATE
- 许可 · UNVERIFIED。最近推送 · 2026-12-18T09:05:31Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v2.1.352 / 2026-12-17T18:35:15Z（observed）。
- 采用线索 · 官方文档与支持渠道；Fork 24775，Star 159571。
- 成熟度 · 官方产品及版本渠道，具体功能依宿主与权限。
- 重叠 · 工程执行与自动触发。集成收益 · 建立真实对照、验证上下文续接。
- 迁移成本与风险 · 高；仓库许可不能代表整个产品或服务。
- [元数据](https://api.github.com/repos/anthropics/claude-code) · [正式发布端点](https://api.github.com/repos/anthropics/claude-code/releases/latest)

### [openai/codex](https://github.com/openai/codex)

- 分类与审查状态 · Agent Harness / CANDIDATE
- 许可 · Apache-2.0。最近推送 · 2026-12-18T13:33:14Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · rust-v0.179.0 / 2026-12-17T22:51:58Z（observed）。
- 采用线索 · 官方 CLI、桌面和云端文档；Fork 21989，Star 139035。
- 成熟度 · 多宿主且有发行渠道，验收按版本及宿主区分。
- 重叠 · MOSS 当前宿主。集成收益 · 核验触发、交接及权限证据。
- 迁移成本与风险 · 中；CLI 事件不可外推到所有宿主。
- [元数据](https://api.github.com/repos/openai/codex) · [正式发布端点](https://api.github.com/repos/openai/codex/releases/latest)

### [openai/skills](https://github.com/openai/skills)

- 分类与审查状态 · Skills / CANDIDATE
- 许可 · UNVERIFIED。最近推送 · 2026-10-28T17:31:41Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · OpenAI 官方 Codex 技能目录；Fork 2180，Star 30459。
- 成熟度 · 目录可用于安装研究，单项运行需要复核。
- 重叠 · 触发与任务规范。集成收益 · 对照参考结构和安装边界。
- 迁移成本与风险 · 低；逐项许可及工具权限。
- [元数据](https://api.github.com/repos/openai/skills) · [正式发布端点](https://api.github.com/repos/openai/skills/releases/latest)

### [agentskills/agentskills](https://github.com/agentskills/agentskills)

- 分类与审查状态 · Agent Skills 标准 / CANDIDATE
- 许可 · Apache-2.0。最近推送 · 2026-11-04T19:47:27Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · 官方规范与生态页；Fork 2118，Star 28242。
- 成熟度 · 有公开规范及参考实现，版本与兼容性需固定。
- 重叠 · SKILL.md 与资源布局。集成收益 · 作为跨宿主静态一致性参考。
- 迁移成本与风险 · 低；宿主特有元数据仍需测试。
- [元数据](https://api.github.com/repos/agentskills/agentskills) · [正式发布端点](https://api.github.com/repos/agentskills/agentskills/releases/latest)

### [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli)

- 分类与审查状态 · Google Gemini / CANDIDATE
- 许可 · Apache-2.0。最近推送 · 2026-12-18T01:11:32Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v0.74.1 / 2026-12-17T20:49:21Z（observed）。
- 采用线索 · Google 维护的公开 CLI 与文档；Fork 15175，Star 110054。
- 成熟度 · 公开发行渠道，当前服务及迁移政策需复核。
- 重叠 · 工程 Harness、上下文与扩展。集成收益 · 对照权限和技能迁移成本。
- 迁移成本与风险 · 高；依赖认证、模型与宿主生命周期。
- [元数据](https://api.github.com/repos/google-gemini/gemini-cli) · [正式发布端点](https://api.github.com/repos/google-gemini/gemini-cli/releases/latest)

### [microsoft/vscode](https://github.com/microsoft/vscode)

- 分类与审查状态 · Microsoft 工具 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T13:50:30Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · 1.151.0 / 2026-12-15T13:29:50Z（observed）。
- 采用线索 · 微软发布和扩展生态文档；Fork 43448，Star 194529。
- 成熟度 · 公开发布、测试、维护与扩展文档。
- 重叠 · 编辑器及 Agent 接入。集成收益 · 参考扩展隔离和工程可观测性。
- 迁移成本与风险 · 中；发行版与 Code OSS 许可边界。
- [元数据](https://api.github.com/repos/microsoft/vscode) · [正式发布端点](https://api.github.com/repos/microsoft/vscode/releases/latest)

### [github/gh-aw](https://github.com/github/gh-aw)

- 分类与审查状态 · GitHub 工程工具 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T13:48:13Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v1.4.8 / 2026-12-05T05:27:31Z（observed）。
- 采用线索 · GitHub 官方项目文档；Fork 675，Star 5857。
- 成熟度 · 公开自动化文档，单项目权限模式待验证。
- 重叠 · 自动报告及审批。集成收益 · 参考受控 GitHub 建议发布。
- 迁移成本与风险 · 中；工作流权限和执行成本。
- [元数据](https://api.github.com/repos/github/gh-aw) · [正式发布端点](https://api.github.com/repos/github/gh-aw/releases/latest)

### [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD)

- 分类与审查状态 · 架构与需求 / CANDIDATE
- 许可 · UNVERIFIED。最近推送 · 2026-12-18T13:11:59Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v7.2.1 / 2026-12-07T02:39:26Z（observed）。
- 采用线索 · 官方安装与社区入口；Fork 6287，Star 56980。
- 成熟度 · 流程及版本可审，需本地对照。
- 重叠 · 需求、架构、Agent 协作。集成收益 · 抽取需求评审验收指标。
- 迁移成本与风险 · 中；迁移角色流程，可能重复职责。
- [元数据](https://api.github.com/repos/bmad-code-org/BMAD-METHOD) · [正式发布端点](https://api.github.com/repos/bmad-code-org/BMAD-METHOD/releases/latest)

### [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)

- 分类与审查状态 · 架构与规格 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-17T17:00:57Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v2.4.1 / 2026-12-12T21:02:50Z（observed）。
- 采用线索 · 公开支持工具文档；Fork 5299，Star 77362。
- 成熟度 · MOSS 锁版本已有隔离验收。
- 重叠 · 规格、变更与任务清单。集成收益 · 保留现有职责，关注兼容和修复。
- 迁移成本与风险 · 中；现有任务与规格迁移。
- MOSS 批准锁定 · 2.3.0 / REVIEW。
- [元数据](https://api.github.com/repos/Fission-AI/OpenSpec) · [正式发布端点](https://api.github.com/repos/Fission-AI/OpenSpec/releases/latest)

### [obra/superpowers](https://github.com/obra/superpowers)

- 分类与审查状态 · 工程执行 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T01:26:20Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v7.1.0 / 2026-12-12T00:03:32Z（observed）。
- 采用线索 · 公开插件安装文档；Fork 30283，Star 340173。
- 成熟度 · MOSS 锁版本已有隔离验收。
- 重叠 · 计划、TDD、调试及验收。集成收益 · 监测宿主支持和工作流回归。
- 迁移成本与风险 · 中；自动调用行为和兼容变化。
- MOSS 批准锁定 · 7.1.0 / MATCH。
- [元数据](https://api.github.com/repos/obra/superpowers) · [正式发布端点](https://api.github.com/repos/obra/superpowers/releases/latest)

### [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands)

- 分类与审查状态 · Agent Harness / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T13:50:27Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v1.55.0 / 2026-12-18T02:51:49Z（observed）。
- 采用线索 · 官方使用与部署文档；Fork 12886，Star 95824。
- 成熟度 · 有发行及部署文档，需实测隔离成本。
- 重叠 · 多步执行与任务记录。集成收益 · 学习可重复运行和隔离设计。
- 迁移成本与风险 · 高；运行资源与权限管理。
- [元数据](https://api.github.com/repos/OpenHands/OpenHands) · [正式发布端点](https://api.github.com/repos/OpenHands/OpenHands/releases/latest)

### [anomalyco/opencode](https://github.com/anomalyco/opencode)

- 分类与审查状态 · Agent Harness / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T13:50:04Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v2.6.4 / 2026-12-18T11:30:33Z（observed）。
- 采用线索 · 公开安装与使用文档；Fork 32180，Star 234106。
- 成熟度 · 版本、交付和测试可审，宿主兼容待验证。
- 重叠 · 工程 Harness 及工具接入。集成收益 · 对照跨提供商配置的可移植性。
- 迁移成本与风险 · 高；跨提供商兼容与凭证边界。
- [元数据](https://api.github.com/repos/anomalyco/opencode) · [正式发布端点](https://api.github.com/repos/anomalyco/opencode/releases/latest)

### [gitleaks/gitleaks](https://github.com/gitleaks/gitleaks)

- 分类与审查状态 · 安全扫描 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-09T04:11:55Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v8.30.1 / 2026-03-21T02:17:58Z（observed）。
- 采用线索 · 官方 CLI 和 CI 集成文档；Fork 2488，Star 31929。
- 成熟度 · MOSS 锁版本已有 Windows 验收。
- 重叠 · 现有密钥扫描。集成收益 · 关注规则兼容和漏报纠正。
- 迁移成本与风险 · 中；基线、忽略配置及二进制来源。
- MOSS 批准锁定 · 8.30.1 / MATCH。
- [元数据](https://api.github.com/repos/gitleaks/gitleaks) · [正式发布端点](https://api.github.com/repos/gitleaks/gitleaks/releases/latest)

### [semgrep/semgrep](https://github.com/semgrep/semgrep)

- 分类与审查状态 · 质量与安全 / CANDIDATE
- 许可 · LGPL-2.1。最近推送 · 2026-12-18T00:01:38Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · v1.190.0 / 2026-12-17T19:23:53Z（observed）。
- 采用线索 · 官方 OSS CLI 集成文档；Fork 1252，Star 18383。
- 成熟度 · MOSS 锁版本已验收本地规则限定范围。
- 重叠 · 现有规则扫描。集成收益 · 关注误报、性能和受信运行时。
- 迁移成本与风险 · 中；许可证、规则及安装环境。
- MOSS 批准锁定 · 1.189.0 / REVIEW。
- [元数据](https://api.github.com/repos/semgrep/semgrep) · [正式发布端点](https://api.github.com/repos/semgrep/semgrep/releases/latest)

### [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo)

- 分类与审查状态 · 测试与提示词 / CANDIDATE
- 许可 · MIT。最近推送 · 2026-12-18T06:32:02Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · 0.128.0 / 2026-12-13T07:33:50Z（observed）。
- 采用线索 · 官方评估与 CI 文档；Fork 3069，Star 28593。
- 成熟度 · 公开测试与版本渠道，MOSS 无实测。
- 重叠 · 基准数据和评分。集成收益 · 参考可重复对照以及预算控制。
- 迁移成本与风险 · 中；依赖、模型费用、数据出口。
- [元数据](https://api.github.com/repos/promptfoo/promptfoo) · [正式发布端点](https://api.github.com/repos/promptfoo/promptfoo/releases/latest)

### [letta-ai/letta](https://github.com/letta-ai/letta)

- 分类与审查状态 · 持久记忆 / CANDIDATE
- 许可 · Apache-2.0。最近推送 · 2026-10-18T22:28:04Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · 0.16.8 / 2026-05-14T17:14:24Z（observed）。
- 采用线索 · 官方自托管和 API 文档；Fork 2708，Star 25767。
- 成熟度 · 公开版本和运行文档，XMJY 适配待测。
- 重叠 · 项目记忆与交接。集成收益 · 对照记忆恢复、隔离和数据保留。
- 迁移成本与风险 · 高；访问范围、隐私、状态迁移及成本。
- [元数据](https://api.github.com/repos/letta-ai/letta) · [正式发布端点](https://api.github.com/repos/letta-ai/letta/releases/latest)

### [felipedolemos/preheat](https://github.com/felipedolemos/preheat)

- 分类与审查状态 · engineering / DISCOVERED
- 许可 · MIT。最近推送 · 2026-12-18T13:51:24Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · UNVERIFIED；Fork 0，Star 0。
- 成熟度 · UNVERIFIED。
- 重叠 · UNVERIFIED。集成收益 · UNVERIFIED。
- 迁移成本与风险 · UNVERIFIED。
- [元数据](https://api.github.com/repos/felipedolemos/preheat) · [正式发布端点](https://api.github.com/repos/felipedolemos/preheat/releases/latest)

### [harshhustle/strataview](https://github.com/harshhustle/strataview)

- 分类与审查状态 · quality / DISCOVERED
- 许可 · Apache-2.0。最近推送 · 2026-12-18T13:51:39Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · UNVERIFIED；Fork 0，Star 0。
- 成熟度 · UNVERIFIED。
- 重叠 · UNVERIFIED。集成收益 · UNVERIFIED。
- 迁移成本与风险 · UNVERIFIED。
- [元数据](https://api.github.com/repos/harshhustle/strataview) · [正式发布端点](https://api.github.com/repos/harshhustle/strataview/releases/latest)

### [jyswee/agenticmemory](https://github.com/jyswee/agenticmemory)

- 分类与审查状态 · memory / DISCOVERED
- 许可 · UNVERIFIED。最近推送 · 2026-12-18T13:49:47Z。归档 · False。元数据 · observed。
- 正式 GitHub Release · UNVERIFIED / UNVERIFIED（no-stable-github-release）。
- 采用线索 · UNVERIFIED；Fork 0，Star 1。
- 成熟度 · UNVERIFIED。
- 重叠 · UNVERIFIED。集成收益 · UNVERIFIED。
- 迁移成本与风险 · UNVERIFIED。
- [元数据](https://api.github.com/repos/jyswee/agenticmemory) · [正式发布端点](https://api.github.com/repos/jyswee/agenticmemory/releases/latest)

### 候选发现请求

| 范围 | 状态 | 来源 |
| --- | --- | --- |
| engineering | observed | https://api.github.com/search/repositories?q=topic%3Aagent-skills+archived%3Afalse+is%3Apublic+pushed%3A%3E%3D2026-11-18&amp;sort=updated&amp;per_page=5 |
| quality | observed | https://api.github.com/search/repositories?q=topic%3Astatic-analysis+archived%3Afalse+is%3Apublic+pushed%3A%3E%3D2026-11-18&amp;sort=updated&amp;per_page=5 |
| memory | observed | https://api.github.com/search/repositories?q=topic%3Aagent-memory+archived%3Afalse+is%3Apublic+pushed%3A%3E%3D2026-11-18&amp;sort=updated&amp;per_page=5 |
## Claude Code 差距证据

覆盖月份 · 2026-09, 2026-10, 2026-11｜状态 **UNVERIFIED**

PASS 表示存在通过记录校验的成对样本。成功率限列出的任务、层次和配置。

记录 0，未配对 0，无效记录 0，重复登记组 0。

| 任务 | 层次 | 产品 | 成对样本 | 完成成功率 | 质量均分 / 100 |
| --- | --- | --- | --- | --- | --- |
| architecture | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| architecture | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| understand | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| understand | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| implement | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| implement | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| debug | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| debug | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| test | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| test | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| agents | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| agents | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| activation | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| activation | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| context | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| context | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| memory | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| memory | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
| governance | UNVERIFIED | chatgpt-codex | 0 | UNVERIFIED | UNVERIFIED |
| governance | UNVERIFIED | claude-code | 0 | UNVERIFIED | UNVERIFIED |
