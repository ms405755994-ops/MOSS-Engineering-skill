# MOSS Skill Intelligence Monitor

MOSS Skill 在仓库层维护架构健康、开源情报和 Claude Code 差距证据。监控入口使用 Python 3.11.9 标准库与 Git，复用原打包入口、Marketplace 清单、工具锁和 Windows 安全扫描入口。

| 检查 | 证据与范围 |
| --- | --- |
| 模块完整性与职责 | 审计已登记的模块路径、职责所有者、规范文件的精确重复和打包镜像。打包器进一步检查资源链接和运行脚本依赖。季度人工复核职责的语义冲突。 |
| Skill 自动触发 | 校验 Codex 配置中的 `allow_implicit_invocation`。两端实际触发观察登记在宿主证据清单。 |
| Marketplace | 用 Git 读取已批准提交的 21 项路径，通过现有 `package_plugin.py --check` 核验真实安装目录。 |
| 依赖与版本 | 对比规范工具锁与打包副本，追踪四个现有组件的稳定 GitHub Release。工作流固定 Python 版本与 Action 提交。 |
| 测试与安全 | 基础检查包含既有回归套件。周、季度运行检查目录和 Git 历史的 Gitleaks 扫描；Semgrep 需要受信运行时及已批准规则。仅归档状态和计数。 |
| ChatGPT 与 Codex 协作 | 维护双宿主同一任务交接、继承批准范围、恢复任务和冲突证据。没有已审回执的覆盖面为 UNVERIFIED。 |
| XMJY 项目记忆 | 当前仓库有通用记忆及交接指南。XMJY 评估分为范围确认、隔离实测及验收登记，进展见 [改进待办](IMPROVEMENT_BACKLOG.md)。 |

`host-evidence.json` 三个条目初始为空。部署方审查原始事件并确认项目身份、仓库绑定和数据范围后，将脱敏回执放在 `host-receipts/`，填写 `head`、仓库相对 `path`、`sha256` 和 `status`（PASS 或 FAIL）。回执要注明两端宿主、版本、任务及运行标识，并列出每项观测及证据引用。监控校验回执摘要，检测受测 Skill、Marketplace 和规范脚本是否已变化。

## 定时与手动运行

| GitHub Actions | 触发 | 上海时间 |
| --- | --- | --- |
| MOSS health audit | 分支推送、Pull Request、手动 | 每次触发 |
| MOSS upstream and security watch | `17 0 * * 1` | 每周一 08:17 |
| MOSS Claude Code benchmark report | `29 0 3 * *` | 每月 3 日 08:29，汇总上月 |
| MOSS upstream and security watch · 季度 | `41 0 5 1,4,7,10 *` | 每季度首月 5 日 08:41，审计当前源码并汇总前三个月实测 |

GitHub 在默认分支调度 cron。公开仓库 60 天无活动可能暂停定时任务。首次启用由仓库维护者审查后将工作流纳入默认分支，在 Actions 手动触发三种工作流并检查产物。季度模式可用上游工作流的 `quarterly` 输入手动触发。[GitHub 定时任务说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

在仓库根目录用 PowerShell 本地运行。输出父目录需在检出之外。三种默认任务无需配置 GitHub Secrets。周报优先使用 Actions 自带的短期只读令牌读取公共元数据。若令牌权限不足，监控回到公开请求。遇到限流会保留部分报告，并等待下一次运行重新采集。[GitHub REST 限流说明](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

```powershell
python -B architecture-intelligence/monitor.py basic --run-tests --output "$env:TEMP/moss-intelligence"
python -B architecture-intelligence/monitor.py weekly --run-tests --output "$env:TEMP/moss-intelligence"
python -B architecture-intelligence/monitor.py benchmark --period 2026-12 --output "$env:TEMP/moss-intelligence"
python -B architecture-intelligence/monitor.py quarterly --run-tests --output "$env:TEMP/moss-intelligence"
```

周与季度 CI 根据规范锁下载 Windows x64 Gitleaks，校验压缩包和二进制摘要，再调用现有 PowerShell 扫描入口。本地运行可用 `--tool-root` 指定已核验的工具根目录。Semgrep 如有单独批准的本地规则及受信运行时，传入 `--semgrep-rules` 和所需的 `--semgrep-runtime-sha256`。GitHub 托管运行器默认会报告 Semgrep BLOCKED。自定义规则和原始扫描结果保留在批准范围。

## 维护与失败处理

- 每次审计输出 Markdown、JSON 和 SHA256SUMS。GitHub 产物以运行号和尝试号命名，保留期配置为 90 天，实际受仓库策略约束。维护者在到期前将脱敏季度证据纳入 [审计历史](AUDIT_HISTORY.md)。
- Marketplace、审计完整性、必需 Gitleaks 范围或回归失败时标红，并在报告产出后返回非零。API 不可用时保存部分报告和失败原因。模型凭证缺失或无配对结果时保留 UNVERIFIED。相同运行尝试会拒绝覆盖，重试使用新的尝试号。
- 扫描重大问题或发现架构改进点时，从 `review-drafts.md` 取出相关段落并附审核过的证据。用户批准后，维护者可以用 GitHub UI 或 `gh issue create --body-file <已批准草案>` 创建 Issue。涉及架构变更时，以经审批的独立分支提交最小补丁，再用 `gh pr create --draft --body-file <已批准草案>` 提交评审。维护者单独批准组件替换、正式 Skill 行为变更、合并和发布。
- 定期复核 Action 固定提交、工具锁、监测候选、许可证以及平台支持。仓库工作流只有 `contents: read`，checkout 禁止持久化凭证。基准报告仅使用仓库里已审查的记录。
