# 审计历史

每条归档保留源提交、上海日期、运行编号、输入摘要及报告校验清单。手动复跑用新的运行目录。外部元数据反映该次采集时点。

| 上海日期 | 运行 | 归档 |
| --- | --- | --- |
| 2026-12-18 21:49 | 首次完整架构审计 · `20261218T134905Z-519cc6e09e42` · 源提交 `e163ade60512de4cbbae27f2d320480769c9faa4` | [审计报告](archive/2026-12-18-first-audit/report.md) · [JSON](archive/2026-12-18-first-audit/report.json) · [审批草案](archive/2026-12-18-first-audit/review-drafts.md) · [SHA-256 清单](archive/2026-12-18-first-audit/SHA256SUMS) |

本次输入 SHA-256 为 `2142cede8bea4fb3c125eedbebf3e3c514f0bb101d88732e8abfb525588fc6cd`，采集前后匹配。Marketplace 的 21 项载荷、160 项既有回归、职责核对、工具锁和 Gitleaks 两个范围通过。

18 个固定项目均取得维护及正式发布端点结果，另有 3 项公开候选等待人工评审。OpenSpec 和 Semgrep 的正式 GitHub Release 与当前锁不同，已进入审批草案。ChatGPT × Codex 交接、双宿主自动触发、XMJY 与 Claude Code 真实任务均为 UNVERIFIED。Semgrep 周期扫描需获批本地规则。

工作流、测试和降级验证见 [测试报告](TEST_REPORT.md)。
