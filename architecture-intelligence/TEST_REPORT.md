# MOSS Skill Intelligence Monitor 测试报告

验证环境为 Windows、PowerShell 7、Python 3.11.9 和 Git。测试覆盖本地实现及工作流静态检查。GitHub 托管运行器需在集成分支获批后完成首次端到端验收。

| 项目 | 状态 | 实测证据 |
| --- | --- | --- |
| 既有 MOSS 回归 | PASS | 监控通过原 `unittest discover -s scripts -p test_*.py` 入口执行，160 项。 |
| 监控回归 | PASS | `python -B -m unittest discover -s architecture-intelligence -p 'test_*.py' -v`，12 项。 |
| Marketplace 安装载荷 | PASS | `python -B scripts/package_plugin.py --check` 验证 21 项。Git 比对确认发布载荷、打包入口、原脚本和既有规范文档的文件内容与批准基线一致。 |
| 工作流语法 | PASS | 官方发布并经 SHA-256 校验的 actionlint 1.7.12 扫描三份工作流，退出 0。 |
| 调度与权限 | PASS | 静态校验周、月、季度 cron、分支 push 和 PR 入口、`contents: read`、固定 Action 提交和禁用 checkout 持久化凭证。 |
| Gitleaks 获取和扫描 | PASS | 使用规范锁验证下载的 ZIP 和二进制，获批版本 8.30.1。目录与 Git 历史扫描各 0 项发现。 |
| Semgrep 周期扫描 | BLOCKED | 当前无获批规则集用于该仓库的周期扫描。既有回归用例保留其原局部验证范围。 |
| 报告生成与故障留档 | PASS | 本地季度 CLI 产生 Markdown、JSON、审批草案和 SHA-256 清单。故障用例提供非零退出及失败报告，API 限流保留候选和已观察字段。 |
| 外部数据边界 | PASS | 单元测试覆盖公开候选过滤、凭证从拒绝请求降级、限制端点及外部文本剔除。 |
| 幂等与历史 | PASS | 同一运行号和尝试号拒绝覆盖；新尝试保留两份独立报告。原始报告由索引记录其运行头和摘要。 |
| 无模型凭证 | PASS | 独立 benchmark CLI 正常生成报告。十项任务没有配对实测、没有输出推算成绩。 |
| 双宿主、XMJY 与云端宿主 | UNVERIFIED | 缺经核验的当次运行回执。 |
| Claude Code 实测 | UNVERIFIED | 零实测记录。等待针对模型访问、预算和任务数据范围的独立批准。 |

定位运行提交和产物摘要见 [审计历史](AUDIT_HISTORY.md)。
