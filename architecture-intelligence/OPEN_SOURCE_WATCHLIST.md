# 开源情报监测

[候选登记](watchlist.json)维护官方地址、社区采用线索、成熟度证据、MOSS 功能重叠、潜在收益以及成本和风险。每周报告追加 GitHub 许可元数据、最近推送、归档状态、正式发布、Fork、Star 和开放 Issue／PR 数，并保存来源端点与查询状态。[首次快照索引](AUDIT_HISTORY.md)

| 调查范围 | 跟进内容 |
| --- | --- |
| Anthropic | 官方 Skills、官方 Plugins 目录及 Claude Code |
| OpenAI 与规范 | Codex、Skills 目录和 Agent Skills 规范 |
| Google、Microsoft、GitHub | Gemini CLI、VS Code、GitHub Agentic Workflows |
| 工程与规格 | BMAD、OpenSpec、Superpowers |
| Agent Harness | OpenHands、OpenCode |
| 安全、提示词、评估、记忆 | Gitleaks、Semgrep、Promptfoo、Letta |

每周还按 Agent Skills、静态分析和 Agent 记忆主题查询 GitHub，取近 30 天更新、非归档和非 Fork 的候选。每类最多纳入一项作为调查线索。发布者身份和成熟度由维护者独立查证。API 限流、迁移、未发布与未识别许可在报告中显式保留。无稳定 GitHub Release 的项目还需核对官方发行渠道。

晋级评审时检查官方仓库和组件级许可证、发布记录和维护窗口、可确认的下游采用、构建和测试覆盖、安全问题处理与发布溯源。用同任务或同范围小实验验证集成收益和回滚成本。Star 和 Fork 是采用线索。稳定性判断需记录维护、质量或独立集成证据。

监测进程只读取 GitHub 元数据。JSON 字段进入报告前按类型和长度约束，仓库内容、说明、评论和发布正文不作为执行输入。正式组件的替换按审批决策执行。
