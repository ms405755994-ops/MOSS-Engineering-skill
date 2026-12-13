# MOSS P2 集成报告

日期为 2026-12-12（Asia/Shanghai）。工程源为 `<项目根目录>`，源版本 0.1.1，目标为 0.1.2。当前配置档为 Codex secondary。

**总体状态 BLOCKED。** OpenSpec 已在本项目实际接通。Codex 官方市场显示 Superpowers 已安装，secondary 本地缓存的官方插件清单声明 7.1.0，用户要求固定 7.0.2。确认冲突后停止；未把 7.1.0 用作验收替代，也未执行其技能测试。

## 1. 安全基线

- **PASS**。读取 README、项目状态、P0-R1 报告、P1-R2 环境报告、上游清单和决策记录。以源清单和主技能定位唯一工程目录，旧导出仍是独立产物。
- **PASS**。Git 位于 `main`，HEAD 尚未建立。验证前 23 个未跟踪源文件已记录。按要求未建立提交、推送或修改 Git 全局配置。
- **PASS**。修改前将工作区原有 38 个文件归档，含旧导出、0.1.1 产物、既有备份和本地 Git 元数据。逐项校验 ZIP 条目的 SHA-256；OpenSpec 初始化后复核原有文件均保持原样。
- **PASS**。0.1.1 候选 ZIP 的 SHA-256 仍为 `9cb634684e9ce4bf4f3990af3fd81dafb8294b68073ff2279f48f1c7c0ecee5d`。secondary 的 `config.toml` 核验前后 SHA-256 均为 `f8d98431e6073f80bf500dd3e791f70e7f15ea188eee6dcba99bc12515d0fbd9`。全程使用桌面配套 Codex 二进制绝对路径，未调用裸命令。

基线归档 SHA-256 为 `3af1f47eaf07da973c510cb78718bc583667681d6f4002be1c57630fff80b2e5`。基线备份（本地路径：`backups/P2-before-0.1.2.zip`） · 原始文件校验清单（本地路径：`backups/P2_BASELINE_SHA256.txt`）

## 2. OpenSpec 2.3.0

| 检查 | 状态 | 实际证据 |
|---|---|---|
| 官方安装 | PASS | 检视官方 PowerShell 安装脚本，确认它会写用户 PATH。选用官方文档的手动安装，从 v2.3.0 Release 下载 Windows x64 ZIP，独立核对官方 SHA256SUMS、发布资产摘要和下载文件。程序安装在 `%LOCALAPPDATA%\MOSS-Engineering-tools\openspec`，未更改用户 PATH 或 PowerShell Profile。 |
| CLI 版本 | PASS | `openspec.exe version` 退出码 0，返回 `OpenSpec 2.3.0 (standalone)`。 |
| 项目级初始化 | PASS | 在规范源执行 `openspec.exe init --scope project --tools codex`，退出码 0。生成 `openspec/config.yaml`、空规格与归档骨架，以及 7 个项目级技能，包含 router。未初始化业务项目或全局技能。 |
| CLI 校验 | PASS | `openspec.exe validate --all --no-interactive --json` 退出码 0，识别本工程为根，返回 0 个规格及变更。 |
| 实质规格校验 | UNVERIFIED | 该命令本次没有项目规格或变更作为输入。 |
| Codex 发现并真实调用 | PASS | 指定 secondary，使用桌面配套 `codex.exe` 做发现检查及独立只读调用。诊断输出包含 router 路径。以 `$openspec` 触发的只读执行记录了读取项目 `.agents/skills/openspec/SKILL.md` 的命令和退出码 0，答复按 router 正确选出 `openspec-explore`。 |
| 进阶 verify 技能 | UNVERIFIED | 本次按指定 init 命令使用默认 core，CLI 提示 verify 属于可选扩展；未调整全局 profile。 |

ZIP SHA-256 为 `82d1488b41f59c0dbbe512e1bd0ace92d35907a15275e8d9544f1d39db9c5f87`，独立二进制 SHA-256 为 `998738547190fb2fc786a8d5db67a5e34108ddb947d35b078458859fb56404eb`。第一次取官方校验表时 PowerShell 将其响应作为字节数组返回，修正文本解码后核对成功；在确认校验值前未执行安装。后续通过已记录的绝对路径调用 CLI。[官方安装文档](https://openspec.dev/docs/installation#download-by-hand) · [v2.3.0 Release](https://github.com/Fission-AI/OpenSpec/releases/tag/v2.3.0) · 项目 router（本地路径：`.agents/skills/openspec/SKILL.md`）

## 3. Superpowers 版本冲突

**FAIL**。用户固定目标 7.0.2，官方 Marketplace 缓存的 `.codex-plugin/plugin.json` 声明 7.1.0，清单 SHA-256 为 `9d0eb24b35fd14329834a9159365aee32654176de30f78016aa0a85898c7d9b2`。官方目录查询返回已安装。六个指定技能文件均存在于 7.1.0 缓存；7.0.2 的安装、发现和实际调用仍为 **BLOCKED**。本轮没有发起安装或替换。缓存是在 Codex 验证后观察到的，具体同步触发原因未单独核实。

在 secondary 的 Codex 桌面端打开 **Plugins → 搜索 Superpowers → 打开官方条目**，查看是否有选择历史发布的入口。仅在能确认 7.0.2 时选择该版本并按界面提示确认。如果界面只提供当前版本或没有可确认的版本选择，保持现有安装，待复核决定是否调整固定版本。本轮使用的 computer-use 技能禁止自动操控 ChatGPT/Codex 桌面应用，界面操作需由用户完成。[上游 Codex 桌面指引](https://github.com/obra/superpowers/blob/v7.0.2/README.md#codex-app) · [官方插件指南](https://learn.chatgpt.com/docs/plugins)

## 4. 剩余验收与交付

| 项目 | 状态 | 范围 |
|---|---|---|
| Gitleaks 8.30.1 | UNVERIFIED | 官方 Windows x64 ZIP 资产摘要匹配指定 SHA-256。尚未下载、安装或执行 `version`、`dir`、`git`；工程 HEAD 尚未建立。 |
| Semgrep CE 1.189.0 | UNVERIFIED | 已确认 PyPI 提供 Windows x64 wheel，Python 3.11.9 实测可用。尚未建独立 venv 或做本地规则与样本检测。 |
| 自动化 QA、TDD、样本、报告与旧证据失效回归 | BLOCKED | 停止于 Superpowers 版本门槛。两个 PowerShell 脚本尚未创建，MOSS 流程规范尚未更新。 |
| 0.1.2 候选与两次构建 | BLOCKED | 未升级源清单，未生成候选或输出候选哈希。 |
| 云端、账号配置、业务项目 | PASS | 未改动云端私有插件及其 ID，未提交、推送或更改业务项目。 |

当前交付为本阶段报告、带四态的阶段工具锁和原始运行证据。等待 ChatGPT 独立复核。[阶段工具锁](../P2_TOOLCHAIN_LOCK.yaml) · 运行证据（本地路径：`dist/P2_EVIDENCE.json`）
