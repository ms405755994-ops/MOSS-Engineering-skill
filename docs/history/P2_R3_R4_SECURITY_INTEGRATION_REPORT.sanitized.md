# MOSS P2-R3/R4 安全工具接通报告

项目 `<项目根目录>`。日期 2026-12-12（Asia/Shanghai）。环境为 Windows x64、原生 PowerShell 和 Python 3.11.9。

**PASS**。Superpowers 正式锁已按批准更新为 7.1.0。Gitleaks 8.30.1、Semgrep CE 1.189.0 已在独立路径安装并完成虚构样本和可选扫描入口验收。范围为本地工程能力，不构成正式发布验收。

## 1. Superpowers 版本锁

**PASS**。正式目标由 7.0.2 调整为 **7.1.0**，上游 Commit 为 `522986dabe61efd8bee711a6ffe30df679cf6195`。沿用 P2-R1 来源审计和 P2-R2 在 Windows x64、Codex CLI 0.177.1 与 secondary 等字节副本中的真实运行证据。验收范围为隔离环境的显式调用、TDD、调试、直接审查、验证、工作树和 OpenSpec 单一任务清单。没有重新安装或重跑 Superpowers 验收。

**UNVERIFIED**。原 secondary 在线目录的自动选择、委派给子代理的审查、其他操作系统和远程分支策略。本轮能力探测确认匹配的 7.1.0 缓存清单，其静态发现不替代当前宿主调用证据。[正式版本锁](../P2_TOOLCHAIN_LOCK.yaml) · [上游 7.1.0](https://github.com/obra/superpowers/releases/tag/v7.1.0)

**PASS**。旧锁按原始字节归档，原 P2 冲突报告、证据及 0.1.1 ZIP 的 SHA-256 均与变更前相同。[旧版本锁](P2_TOOLCHAIN_LOCK.7.0.2.yaml) · [历史失败报告](P2_INTEGRATION_REPORT.sanitized.md) · 历史失败证据（本地路径：`dist/P2_EVIDENCE.json`）

## 2. Gitleaks 8.30.1

**PASS**。官方 Windows x64 ZIP 依据发布校验清单核验，下载 SHA-256 为 `d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e`。解包到 `%LOCALAPPDATA%/MOSS-Engineering-tools/gitleaks/8.30.1`，实际 `version` 返回 8.30.1，退出 0。可执行文件 SHA-256 为 `17157e2ee8b76fc8b1d8bee607a250e34b8a8023c8bc81822d4b5ee4d78fcb7c`。[Gitleaks 官方发布](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1)

| 测试 | 状态 | 实测 |
|---|---|---|
| 目录虚构密钥 | PASS | `dir --redact=100` 检出 1 条规则命中，退出 23。 |
| 正常文件负例 | PASS | 退出 0，JSON 为 0 条。 |
| 100% 脱敏 | PASS | JSON 的 `Secret` 和 `Match` 均为 `REDACTED`；原始合成字符串未出现在命令输出或交付证据中。 |
| 隔离 Git 历史 | PASS | 虚构样本提交后在第二个提交中移除。当前目录 0 条，指定当前 HEAD 的历史扫描在旧提交检出 1 条，退出 23。 |
| JSON | PASS | 实际解析目录正反例和历史结果，保留输出 SHA-256 及安全字段。 |

## 3. Semgrep CE 1.189.0

**PASS**。原生 Python 3.11.9 建立 `%LOCALAPPDATA%/MOSS-Engineering-tools/semgrep/1.189.0` 独立 venv。官方 PyPI Windows x64 wheel SHA-256 为 `407559c7eca3c2f543e3eb03def3fb5da8166a2e50f2f4015a84b175e28f5ab1`，先确认哈希再安装。实际返回版本 1.189.0。仅从 PyPI 安装 wheel 依赖，`pip check` 退出 0，完整 68 项安装来源和哈希已保存。[PyPI 发布](https://pypi.org/project/semgrep/1.189.0/)

| 测试 | 状态 | 实测 |
|---|---|---|
| 本地规则正例 | PASS | 虚构的 Python 调用开启 shell 选项，命中本地规则 1 条，`--error` 退出 1。 |
| 正常代码负例 | PASS | 扫描到 1 个有效文件，0 条命中，退出 0。 |
| JSON 和禁止自动修复 | PASS | 两份 JSON 可解析，没有规则执行错误。测试规则携带 fix，调用指定 `--no-autofix`，正反例源文件哈希均保持一致。 |
| 本地执行控制 | PASS | 仅传入磁盘规则，使用 CE、关闭 metrics 与版本检查，清除子进程账号 token，并用回环地址限定 App URL 和代理。扫描无账号登录或外部规则来源配置。 |
| 独立网络抓包和 Registry | UNVERIFIED | 本轮未开启 Registry、商业账户或云扫描，也未另做网络抓包鉴证。 |

## 4. 可选接线与端到端控例

**PASS**。基础 Skill 无本地工具强制依赖。在需要时调用 [工具链验证](../../scripts/validate-toolchain.ps1) 和 [REPORT_ONLY 扫描入口](../../scripts/run-security-scan.ps1)。前者核对四项锁定版本，后者要求显式目标与独立报告路径。扫描器只记录安全字段、命令、版本、退出码与 SHA-256。Semgrep 需要批准的本地规则。Git 历史需显式启用，并固定到扫描前确认的 HEAD。

| MOSS 入口控例 | 运行结果 | 验收 |
|---|---|---|
| Git 历史命中并含 Semgrep 正例 | FAIL，退出 1，分别检出 1 条 | PASS |
| 正常代码 | PASS，退出 0，无发现 | PASS |
| 两个扫描器缺失 | BLOCKED，退出 2 | PASS |
| 临时仓库尚无 HEAD | Git 历史 BLOCKED，退出 2，目录与 Semgrep 仍 PASS | PASS |
| 四项能力均缺失 | OpenSpec、Superpowers、Gitleaks、Semgrep 均 BLOCKED，无自动安装或调用 | PASS |

**PASS**。上述控例生成 JSON 和 Markdown，扫描范围的前后指纹一致。测试初版曾把 PATH 上多个 Git 解析结果合并成命令，改为选取明确的首个可执行文件后通过全部控例。MOSS 包结构校验与既有 10 项测试通过。本轮未构建发布包。

## 5. 保持边界与交付

- **PASS**。未扫描或修改业务项目。全局 PATH、Codex 账户配置、云端插件和私有插件 ID 均未变。安装只写独立工具目录，历史 Git 提交只建立在虚构样本仓库。
- **BLOCKED**。原生试验目录的递归清理请求被执行策略拒绝。未绕过策略，虚构样本目录保留在 `%TEMP%\moss-p2-r34-f8474c798c51436187149f3cea245b84`。目录中没有真实凭据或业务源码。
- **PASS**。证据 JSON SHA-256 为 `08c6350168bc28198fc395111ca038f6d0bfd25885148faa3f1b75e0bba790a3`，版本锁 SHA-256 为 `6daea211f7e4884ba21dec438d06c19c0d6e33ea6aa2295f531ee878b1db1887`。安全集成证据（本地路径：`dist/P2_R3_R4_SECURITY_EVIDENCE.json`）

工作到此停止，提交 ChatGPT 独立复核。
