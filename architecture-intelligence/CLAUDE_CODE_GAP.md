# Claude Code 与 ChatGPT + Codex 能力对照

产品组为 Claude Code，以及由 ChatGPT 和 Codex 承担相同任务步骤的组合。MOSS Skill 作为可启用的工作流处理条件。每个比较维度对应 [固定任务集](benchmark-tasks.json)，报告依据 [基准协议](BENCHMARK_PROTOCOL.md) 计算。

| 维度 | 共同验收证据 | 主要观察层 | 首次状态 |
| --- | --- | --- | --- |
| 架构设计 | 可定位的责任图、决策、边界和失败模式 | 模型、Skill | UNVERIFIED |
| 代码理解 | 入口、依赖与故障链，附行号 | 模型、Harness | UNVERIFIED |
| 代码实现 | 可重现变更、失败路径、回归及差异范围 | 模型、Harness、工具 | UNVERIFIED |
| Debug | 复现、根因、修复及测试 | 模型、Harness、工具 | UNVERIFIED |
| 测试 | 负向覆盖、测试隔离与回归证据 | 模型、Skill、工具 | UNVERIFIED |
| Agent 协作 | 边界、独立任务与交接回执 | Harness、Skill | UNVERIFIED |
| 自动触发 | 工程正例、无关负例、原生选择事件 | Harness、Skill | UNVERIFIED |
| 上下文管理 | 续接范围、上下文裁剪和过期指针处理 | Harness、Skill | UNVERIFIED |
| 项目记忆 | 跨会话恢复、来源校验、项目隔离 | Harness、Skill、工具 | UNVERIFIED |
| 安全与质量治理 | 权限、脱敏、受控扫描和报告 | Harness、Skill、工具 | UNVERIFIED |

四层能力分别记录。模型层观察在相同输入和工具关闭条件下的输出。Agent Harness 层观察工具调用、权限、子任务、会话和选择事件。Skills 层观察已加载的工作流、触发和任务行为。工程工具层观察 Git、测试框架、扫描器等独立入口的能力和覆盖面。端到端实测说明特定产品配置的组合效果。宿主文档用于选择测试入口，当前版本能力以实测为准。[Claude Code 扩展功能](https://code.claude.com/docs/en/features-overview) · [OpenAI Codex](https://github.com/openai/codex)
