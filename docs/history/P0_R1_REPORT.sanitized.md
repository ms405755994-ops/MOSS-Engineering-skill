# P0-R1 基础缺陷修复报告

- 项目与任务为 MOSS-Engineering-skill / P0-R1，日期为 2026-12-12（Asia/Shanghai）。
- 源码仓库和当前工作树均为 `<项目根目录>`。
- 本地分支为 `main`，HEAD 为 `null`。已批准目标为用户指示的 0.1.1 基础缺陷修复。
- **PASS** 本地候选工程修复、打包和隔离验证。**UNVERIFIED** ChatGPT 与 Codex 真实候选调用及正式发布验收。

## 1. 工程版本与交付

| 状态 | 结果 |
|---|---|
| PASS | 在编辑前备份两个目录的全部 27 个文件。ZIP 内每项均与 [原始文件 SHA-256 清单](../../P0_BASELINE_SHA256.txt) 匹配。保留原独立导出目录，10 个文件与备份一致。 |
| PASS | 在完整工程目录初始化独立本地 Git 仓库，主分支为 `main`，无远端。唯一源码位于该工程目录。候选从 `plugin/` 生成，生成件和备份放在本地 Git 忽略目录中。 |
| BLOCKED | 首次提交缺少已配置作者身份。仓库保留未提交和未暂存状态。 |
| PASS | 0.1.1 候选 ZIP（本地路径：`dist/moss-engineering-skill-0.1.1.zip`） 包含根清单和一个主技能的 10 个文件。重复构建内容相同，已有不同文件会被拒绝覆盖。 |

| 文件 | SHA-256 |
|---|---|
| 原始备份 ZIP（本地路径：`backups/P0-before-R1.zip`） | `300cc4da62e1675ccfa46aaa29ba3de371a9c5533378ee394a1d25e93f8798d4` |
| 0.1.1 候选 ZIP（本地路径：`dist/moss-engineering-skill-0.1.1.zip`） | `9cb634684e9ce4bf4f3990af3fd81dafb8294b68073ff2279f48f1c7c0ecee5d` |

## 2. 云端 0.1.0 发布对账

查询目标为私有 USER 插件 `<私有插件 ID>`，文件接口返回当前版本 `0.1.0`，发布文件齐全。相对路径如下。

| 云端文件 | 状态 | 与原本地源码及 Codex 缓存比较 |
|---|---|---|
| `plugin.json` | PASS | 共有字段语义一致。云端增加 `author`，与缓存字节一致。 |
| `.codex-plugin/plugin.json` | PASS | 原本地无此文件。云端和缓存解析后的 JSON 完全一致。共享标识与根清单一致。作者与云端根清单一致，兼容技能路径解析为 `./skills`。 |
| `skills/moss-engineering-skill/SKILL.md` | PASS | 源码、云端、缓存三方字节一致。 |
| `skills/moss-engineering-skill/agents/openai.yaml` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/references/openspec-superpowers.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/references/project-memory-and-handover.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/references/quality-security.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/references/windows-execution.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/references/workflow.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/templates/acceptance-report.md` | PASS | 三方字节一致。 |
| `skills/moss-engineering-skill/templates/task-handover.md` | PASS | 三方字节一致。 |

**UNVERIFIED**。原始上传档案及发布过程记录不可用。证据将 `author` 和兼容清单定位为云端发布包相比本地快照的元数据增项，无法确定具体生成步骤或作者资料注入来源。0.1.1 候选使用规范的便携根清单，后续私有发布如产生额外元数据，按相同方法对账。[清单来源记录](../PLUGIN_INSTALL.md) · [OpenAI 打包规范](https://developers.openai.com/plugins/build/plugins#plugin-structure)

## 3. 主 Skill、项目记忆与验收

- **PASS**。[主技能](../../plugin/skills/moss-engineering-skill/SKILL.md)明确引用 5 份参考资料和 2 份模板。需求、架构、编码、调试、测试、Windows 执行和交接进入相应路由，并在相关步骤加载资料。无关请求有明确跳过规则。
- **PASS**。[项目记忆规则](../../plugin/skills/moss-engineering-skill/references/project-memory-and-handover.md)明确当前事实、已批准目标、架构决策、任务进度、测试证据和历史交接各自的来源。聊天记忆只能提供查找线索。项目或工作树不匹配、过期证据、缺少审批的目标变化均有处理规则。
- **PASS**。[交接模板](../../plugin/skills/moss-engineering-skill/templates/task-handover.md)绑定项目身份、仓库路径、工作树、HEAD、任务 ID、获批目标和证据指纹。本地辅助脚本覆盖 HEAD、暂存二进制差异、未暂存二进制差异、排序后的未跟踪路径及其 SHA-256。Git 忽略路径中的实际测试输入需单独记录。
- **PASS**。[验收模板](../../plugin/skills/moss-engineering-skill/templates/acceptance-report.md)和[项目状态](../../PROJECT_STATUS.md)统一使用 PASS、FAIL、BLOCKED、UNVERIFIED。测试状态区分静态检查、隔离样例和真实宿主。

## 4. 开源组件准备

**PASS**。已记录 OpenSpec `v2.3.0`、Superpowers `v7.0.2`、Gitleaks `v8.30.1`、Semgrep CE `v1.189.0` 的官方来源、许可证、候选版本和平台依赖。**UNVERIFIED** 四项组件的项目运行兼容性。MOSS 继续仅作私有使用。[上游组件清单](../UPSTREAMS.md)

## 5. 验证与交接

本轮在 Windows PowerShell、Python 3.11.9、Git 2.53.0.windows.2 下运行。实际命令、退出码、输出、验证前后指纹和范围见 本地运行证据（本地路径：`dist/P0_R1_EVIDENCE.json`）。

| 类型 | 状态 | 检查 |
|---|---|---|
| 静态 | PASS | 便携根清单通过 Agent Plugins 1.0.0 官方 Schema。主技能 7 个相对链接均解析，破损链接和无效清单的负例被拒绝。 |
| 本地构建 | PASS | 独立输出路径重复构建，ZIP 字节、文件清单和内容一致。重复写相同输出可安全重试，不同内容保留原文件。 |
| 隔离 Git 样例 | PASS | 同名项目和同任务 ID 的不同仓库、同仓库的不同工作树均被拒绝接续。陈旧 HEAD 模拟、未批准目标差异和缺失身份字段被识别。 |
| 隔离 Git 样例 | PASS | 暂存修改、未暂存修改、未跟踪文件改名及内容变化均影响指纹。测试后文件变化使既有验证回到 UNVERIFIED。 |
| 模拟任务路由 | PASS | 两个工程正例和三个非工程负例符合主技能的显式示例。该模拟采用文档示例匹配，宿主选技能行为仍待实测。 |
| 真实宿主 | UNVERIFIED | ChatGPT Chat／Work 和 Codex 桌面／CLI 的 0.1.1 显式调用、隐式命中、负例退出和参考资料加载。 |

首次隔离测试有两个路由负例因测试提取规则包含额外词句而失败，已修正提取规则，最终 10 项全部通过。Git 的 HEAD 差异用隔离样例模拟，真实项目仓库保持未提交。

下一步由 ChatGPT 独立复核 ZIP、源文件和本地证据，并为获准后的真实宿主验证准备相同候选版本。当前阶段停在本地候选。云端插件保持 0.1.0，未发生远端推送、全局配置变更或上游安装。DeepSeek V4 Pro 在本会话不可调用，兼容性判断使用官方规范和三方实包交叉复核。
