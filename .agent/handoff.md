# Handoff

## 2026-12-03 — Phase 5 验收关闭，0.1.1 安装包发布并接入官网（当前续做入口）

- P1–P10 全部关闭（见 eval P 表）。P1：necto 新账户首次因 PowerPoint 从未启动报 -9074；owner 判定真实用户必然已装并用过 PowerPoint，不属于产品前提，README 不加说明。P4：owner 记得卸载后演示文件仍在；代码核实 `Uninstall.command` 只删除 `~/Library/Application Support/PresentationDirector` 与 PD 注册，不碰 `Documents/Presentation Director`，判 PASS，不再让 owner 去核对。P2 Necto 侧栏 GUI 按 owner 决定不做。
- 发布物＝已实机验收的两份 ZIP，不重建：macOS arm64 `29f45c7b…`（necto 账户双击安装/卸载验收那份）、Windows x64 `9b3ca59c…`（HP 验收那份）。Windows 包内 `engine/render_check.py` 早于 R2 诊断修改，R2 只走 Mac 分支，Windows 行为相同。Mac 包内 uv Python 运行时残留构建前缀 `/Users/zengtao/.local/share/uv/...`（`_sysconfigdata`、`libpython`），只暴露账户名，未改以免破坏已验收产物。
- 只有 Apple Silicon Mac 和 Windows x64 两个包，没有 Intel Mac 版。
- 已发布：GitHub Release `installer-v0.1.1`（公开下载两包 SHA-256 复核一致）。nectohq.com 中英文 PD 页加 Mac/Windows 下载按钮、中文 Windows 说明页换 0.1.1 链接与校验值；frank stage `pd-installer-0.1.1-20261203T131315Z`，回滚 stage `system-control-copy-20261201T124156Z`，公网 7/7 PASS，Chrome 截图渲染正常。中文页仍标“测试版”，未改。
- 12-03 owner 要求：不用“测试版”字样、不让用户去 GitHub 下载。两包改为官网自托管 `https://nectohq.com/products/presentation-director/PresentationDirector-{macOS-arm64,win-x64}-0.1.1.zip`（Caddy 的 `/download/` 只放行固定 Necto 文件，首次放那里 404 已自动回滚）；中文 Windows 说明页移到 `/cn/products/presentation-director/windows/`，旧 `windows-test/` 跳转。frank stage `pd-products-dl-0.1.1-20261203T142721Z`，回滚 `pd-installer-0.1.1-20261203T131315Z`；公网完整下载 SHA-256 一致，各页 PASS。GitHub Release 保留但官网不再链接。
- 下一步：试用者从官网下载走一遍（W8）。

## 2026-12-02 — Phase 5 安装包实施与隔离回归已完成，实机验收待继续（历史交接）

- 基线 main `053e45c`，owner 批准简化方案：覆盖复制后自检，失败提示旧 ZIP 恢复；保留 `.selftest`；Claude/Codex 只处理同名条目，Necto 复用现有私有配置、worker 和 lifecycle lock。P1 要求无 uv/Python 的独立 Mac 账户及真实下载隔离；P8 必须升级后实际 Necto 侧栏生成 both。
- 两平台 ZIP 构建成功，实际 pakco 各 39 文件，保留全部 36 主题及许可；Mac 修复项目 venv 被 uv 误选、rsync 同时间戳漏更新两项实际问题。Windows WPS 检测复用引擎。最终 Mac ZIP 解压副本实际 PowerPoint/Chrome 各 6 页通过，真实 stdio 发现 7 工具。全量 pytest 216/216（130.68s），新增 5 项隔离回归，语法/Ruff/diff check 通过。未改引擎、schema 或锁定依赖。
- 证据 `outputs/phase5-validation/summary.json`、`archives.json`、`pytest.log`、`final-package-selftest.json`、`package-mcp-smoke.json` 等，P1–P10 真实状态见 eval。ZIP 在 `packaging/{macos,windows}/out/`，旧 Windows ZIP 另存 `outputs/phase5-validation/previous/`。当前只构建本地候选，不提交、不推送、不发布。
- Owner 已授权现用 PD 程序覆盖升级；实际复制及自检 6+6 页 PASS（跳过宿主注册），安装态 HTML 与新版源码一致，升级前后 112 个原有 Decks 文件及 4 个配置路径指纹一致。真实 Necto 侧栏发现七工具，任务 `deck-20261202-164542` 经 owner 亲自确认 both，v1 PowerPoint/Chrome 各 10/10 页通过、零问题/警告，实际导出与检查版本一致；HTML 包含 Phase 4A 构图、5 节点/4 连线 SVG、容器溢出检查。证据 `outputs/phase5-validation/live-upgrade/p8-necto-e2e.json`，任务文件在用户 Decks 目录。两份演示及总览已打开，MCP 会话已关闭。旧 Decks 与 Necto 配置复核不变；P8 后 `.claude.json` 出现字节变化，已由 Claude 核实为 Claude Code 自身写入的使用计数/会话统计（无 presentation-director 条目，与 PD 无关），详见 eval。
- HP 已恢复连接，按 InfraOps runbook 在真实 Windows 11 的隔离进程环境中实际完成新版安装→卸载、旧 ZIP→新 ZIP 升级→卸载，均 exit 0，测试演示及其他测试注册保留。旧包 LibreOffice/Edge、新包 WPS/Edge 6+6 页通过，新包 LibreOffice 分支亦 6+6 通过。P3/P6 实测通过（Windows PowerPoint 未实机，只有回归覆盖）。实际 Necto 安装/注册未改。非 GUI 双击测试；P2 真实注册仍待。
- HP 正常业务任务 `deck-20261202-170427`：owner 在 HP 自己的 Chrome 最终确认页亲自确认，实际 confirmed=true/ready=true、guard errors 空。安装态 CLI v1 生成 both，WPS/Edge 各 8/8 页、零问题/警告，正式导出与检查版本逐字节一致。新版 HTML 版式、SVG 5 节点/4 连线及容器溢出检查已核实。HP Session 3 已用正常 Chrome 发起打开 HTML，WPS 实际成品窗口标题已验证。证据 `outputs/phase5-validation/hp/p8-artifacts/` 及 `hp-wps-open.log`。P8 两平台业务闭环 PASS（HP 为 CLI，不宣称真实 Necto 注册）。Owner 已明确回复「验收通过」，HP PPTX/HTML 最终视觉验收 PASS；第三个隔离产品通过实际 uninstall.ps1 卸载 exit0，40 个 Decks 文件哈希不变，测试注册清除、其他注册及 Chrome profile 保留，实际 Necto app 仍在。证据 `outputs/phase5-validation/hp/p8-final-cleanup.json`。测试脚本继承隔离 LOCALAPPDATA 引起 Chrome 新 profile 登录引导，owner 已登录；已用正常 Chrome 环境打开，不动账号/profile。初版内容 schema 拒绝、诊断编码及默认关联问题均已最小修正，未改产品代码。临时确认/打开任务均清理。
- owner 操作步骤已写入 `/Users/Shared/给你的下一步.txt`（necto 账户 Chrome 从本机 `http://127.0.0.1:8765/` 下载，带真实下载隔离；截图放 `/Users/Shared/PD验收截图`；P10 用同一服务的 `p10-safari.html` 由 owner 手动看 Safari，绕开 Apple Events 授权）。下载服务由 zengtao 账户的 Claude 会话后台运行，验收后关闭。
- 2026-12-03 necto 账户实测：P1 FAIL（PowerPoint 出图 0 页；Setup.command 失败提示自身崩溃），P2/P4 部分 PASS，P5 已观察；PD 已从 necto 卸载。修复说明 `outputs/phase5-validation/mac-clean-account/codex-fix-brief.md`（R1–R3），证据同目录 `necto-lifecycle-result.txt`。
- 剩余：Mac 干净 necto 账户实际下载隔离、首次打开、双击安装与卸载（P1/P4/P5）；真实新装宿主注册（P2）；Safari 27.2 缩放/全屏（P10，之前 Apple Events JS 未授权，只记录、不修）。HP 第三个隔离产品清理已完成，测试演示和账号环境已保留；未经 owner 进一步授权不得动现用 Necto 安装/配置、卸载现用 PD 或删除用户文件。最终交 Claude 审查；无提交/推送/发版。

## 2026-12-02 — Phase 4A HTML 视觉品质已验收，下一步 Phase 5（历史交接）

- HTML 改为独立网页构图（14 种版式，正文 ≥32px，架构图为内联 SVG），单文件离线、16:9 等比缩放；PPTX 逐字节不变。溢出检查现在同时比较最近所属容器（卡片、步骤、栏、SVG 节点框），不再只看幻灯片外边界。
- Claude 初审 REQUEST CHANGES（检查漏报等 4 项），最小修复后复审 APPROVE；owner 确认视觉对比通过。证据在 `outputs/phase4a-validation/review-fix*`（本地，未入库）。
- 未验证：Safari/Firefox 下的缩放（依赖 CSS `zoom` + `calc(100vw / 1600px)`，只在 Chrome 实测）。
- 下一步 Phase 5 安装与交付，范围见设计方案 Phase 5 节。

## 2026-12-02 — Phase 4 PPTX 已验收，进入 Phase 4A

- Necto 侧边栏全流程实测通过（检查不通过→模型自行修改→重新生成→通过→导出的闭环首次在真实使用中跑通），PPTX 部分关闭。HTML 不达标，owner 决定先做 Phase 4A（HTML 视觉品质，架构图改为 SVG 节点连线），再只重跑 HTML 验收，然后 Phase 5 安装包。范围与验收见设计方案 Phase 4A 节和 eval 的 H1–H5。
- 本机安装已同步到最新代码（Phase 1–3 + 删除风格选择器）。

## 2026-12-02 — 视觉升级 Phase 3 已验收

- 质量门禁只做了实测出现过的问题：`check-report.json` 新增不阻断导出的 `warnings`（目前只有“连续 3 页及以上同一版式”）；分层图同层节点间距 0.45 英寸；拒绝反向重复连线；截图数据改用临时文件。中文末行孤字估算在实测中漏报、误报各一次，已删除，改由 owner 人工审阅总览图把关。203/203 测试通过，Claude 审查 APPROVE。
- 下一步 Phase 4：在 Necto 侧边栏用同一句自然语言请求、相同的确认设置重新跑全流程，与 v1 对比（E8）。

## 2026-12-02 — 视觉升级 Phase 2 已验收

- 8 种语义版式（metrics、bento、process、comparison、architecture、screenshot、section、quote）已完成，PPTX、HTML、两者都要三种输出均支持；截图只读已确认资料范围内的本地图片，由 Pillow 计算尺寸，缺图退回文字版；架构图用原生形状和绑定连接线，分层图只允许相邻层或同层相邻连线，连接点固定上下或左右。
- Claude 三轮审查后 APPROVE；owner 确认四种风格总览图、节点拖动效果和 HTML 架构图的简化形式。全量测试 197/197。验收记录见 `.agent/evals/visual-upgrade.md`，回归样例在 `fixtures/visual-upgrade/`。
- 下一步 Phase 3（质量门禁）：E7 加上 eval 里记录的 Phase 3 待办。owner 要求不要过度设计：只补有实测触发的检查，不新建模块、不另做评分系统。

## 2026-12-01 — 视觉升级 Phase 1 已验收

- Claude 第二轮独立审查 APPROVE，首轮重要问题已修复；owner 查看商务简报和高端品牌两张 PowerPoint 总览图后确认满意。Phase 1 到此冻结，下一阶段为 8 种语义版式。
- 6 个确认页视觉方向实际驱动 PPTX 设计参数；用户确认配色优先；中西文字体分开且东亚字体固定 Microsoft YaHei；改进原 6 种版式及内容适配、双栏卡片紧凑构图；真实 PDF 文字完整性及区域检查。未更改 deck-spec schema 和确认/导出守卫。WPS COM 兼容入口及位数识别经 HP 实机验证后修正。
- 最新全量测试 167/167；Claude 独立复跑同样通过。Mac PowerPoint、HP WPS 12.2.0.23196、HP LibreOffice 26.2.7.3 对同样 9 份输入各渲染 80 页，SHA-256 一致，240 页自动检查全部通过。Claude 未独立复核 HP 汇总文件；owner 人工审阅为两种风格，不代表 240 页逐页审阅。
- 正式验收及完整证据相对路径见 `.agent/evals/visual-upgrade.md`，本地证据根目录 `outputs/phase1-review-fixes/final-validation/`；三份固定回归样例在 `fixtures/visual-upgrade/`。原 v1 保留。Windows 上 LibreOffice 已经 owner 授权安装并验证，默认 WPS 文件关联不变。
- 下一步：严格按已批准的设计方案进行 Phase 2（8 种语义版式、原生可编辑图示及授权素材）。内容页构图差异继续加强；卡片短线与标题距离适当增大。中英混排孤行警告、遮挡/图表文字检查留 Phase 3；Windows 安装器的 WPS 识别同步留 Phase 5。Mac LibreOffice 中文缺失仍为已知限制。HTML 统一和新版 Necto 全流程未验收；不提前发布、不更新现有安装态。

以下为历史开发记录，旧工作树状态和续做顺序不再代表当前状态。

## 2026-11-30 — Necto 集成及跨平台产品化（最新主线，12-01 续做入口）

### 产品决策（owner 已确认）
- Presentation Director 是独立可安装的专业演示产品，复用现有 Skill + Engine + MCP/CLI，不重写生成器。Necto 为首选集成平台之一，同时支持 WorkBuddy、Codex、Claude。
- 面向普通用户发布经白名单构建的运行包，不分发开发仓库、私人文件、内部交接记录、凭据、未获分发权的专有组件或 Codex 私有运行时。安装包应含必要依赖、Skill、生成引擎、MCP、确认页、许可与第三方声明。
- 任何产品代码、Skill、Hook、安装/卸载脚本、配置模板和发布产物不得依赖开发者个人路径。采用安装根目录、当前用户目录、显式配置或相对路径动态解析。Necto 安全契约要求的绝对路径应在安装时生成，而非写死。
- 产品安装目录必须位于模型可写 Workspace 之外；Workspace 仅用于用户资料和结果。保留现有 Host Access、独立 Provider 实例、用户亲自确认、生成守卫、渲染检查和导出守卫。
- Windows 延续现有 ZIP + Setup.cmd；EXE、macOS PKG 是后续可选分发形式，不作为当前接入的强制前提。未经实机验收不替换官网现行版本。

### 阶段 1 — 路径与 Windows 发布候选（已完成构建及静态验收）
- 删除 `skills/deck-builder/SKILL.md` 和 `scripts/hooks/claude-presentation-director-prompt.py` 两处硬编码个人路径；后者 guard 与 serve-wait 统一采用动态定位且加引号的 helper。
- 旧 0.1.0 ZIP（3,224 条目）全文件扫描发现 10 处构建机路径，均在 uv 生成且引擎不使用的 site-packages/bin 启动脚本；`packaging/windows/build.sh` 排除该目录。
- `engine/__init__.py` 产品引擎版本升级为 0.1.1；保留原 0.1.0 媒体，官网未替换。最终 0.1.1 候选路径：`packaging/windows/out/PresentationDirector-win-x64-0.1.1.zip`。
- 最终候选（含阶段 2 修改）：3,212 条目，78,482,393 bytes，SHA-256 `170340be7adce5b7221a152972c5b65efc2facfd4a2230b47988527fbd05dfb0`。ZIP CRC、所需文件、指定私人/开发目录排除、全部条目内容的个人路径匹配零、SHA 核对均 PASS；160/160 自动化测试、git diff --check PASS。此检查不等于完整秘密/供应链审计。0.1.1 Windows 干净用户安装回归未运行。

### 阶段 2 — Necto MCP 兼容性（已完成接口验证）
- Necto 实际源码的安全约束：脚本优先启动，不接受 Python -m 形式；受信任程序不能位于模型可写挂载目录；配置是每实例 owner-private application-mcp.json（Unix 0600、目录 0700），使用现有实例 lifecycle lock；客户端调用时限 30 秒，worker 40 秒。
- 新增 `engine/mcp_entrypoint.py`，按自身位置解析安装根目录与随包 Node，使用标准脚本启动。 `engine/core.py` 确认轮询默认 45 秒改为 20 秒；同步 `engine/mcp_server.py` 和 `engine/README.md`。没有改变真实用户确认的要求，也没有放宽 Necto 的安全限制。
- Necto 实际源码 stdio 客户端：初始化、发现七工具、新建合成任务、未确认等待 20.98 秒正常返回、确认前 generate 拒绝、关闭会话，均 PASS。
- 七工具：start_task、open_confirmation、wait_for_confirmation、get_status、generate、render_check、export。

### 阶段 3 — owner Mac 安装态与真实 Necto 连通（已完成连接；未完成完整业务验收）
- 在当前用户的 macOS Application Support/PresentationDirector 建立私有开发验证安装，使用白名单运行文件、独立 Python venv（锁定 engine 依赖）及本地 Node 22.23.3；离线缓存缺失导致首次依赖安装失败，按锁定依赖在线安装后成功。此为开发验证安装，不是可发布或完全自包含的 macOS 安装包。
- 使用实际已安装的 Necto adapter 验证 Runtime、safeExecutable 及当前 ChatGPT/default 实例；原配置不存在，使用现有 lifecycle lock 排他创建私有 MCP 配置，并读回 server 名。没有改其他 Provider、Necto 扩展版本或 Host Access 权限。
- 真实 Necto application_mcp 工具：list_servers 找到 presentation-director，open 返回七工具，start_task 成功，get_status 返回 confirmed=false / ready_to_generate=false / versions=[]，close=true。测试任务仅验证连通，未打开真实用户确认页面、未生成或导出演示。
- 11-30 后续当前对话再次真实 list_servers 返回 presentation-director；因此不能把上一轮助手未调用工具就声称无法调用，解释为插件不支持或连接失败。问题是 AI 路由/执行体验未通过，需列为 P0，而不是要求用户换对话、重复粘贴 Prompt。尚无证据表明需要修改 Necto 核心架构。

### P0 — 自然语言直接调用与交互体验（owner 2026-11-30 明确要求，次日先做）
用户应当只说「使用 Presentation Director，帮我做一份介绍 Necto 的演示文稿」，或自然表达制作 PPT 的意图；不应要求用户事先填写页数、语言、受众、风格、复杂提示词或手动复制到其他客户端。已明确的信息应作为初始值，剩余选项通过 Director 现有确认页面由用户选择。不能让模型替用户确认。

验收顺序：
1. 在 Necto 同一真实对话输入自然语言短请求，直接 discovery/list → open → start_task（传用户原话，已有资料路径如实传入）→ open_confirmation；用户看到真实可操作的确认页。不要求重新叙述已经提供的需求。
2. 用户选择语言、受众、页数、输出格式、研究/视觉方向等适用选项并亲自确认；wait_for_confirmation 在调用时限内返回，保持同一 MCP 会话，自动继续。禁止模型代点确认、跳过门禁或将未确认视作确认。
3. 用用户选择的设置与实际资料生成、渲染、检查及必要修复；export 只输出检查通过的版本。验收 PPTX 原生可编辑、页数匹配、中文显示正常、逐页图和总览完整；按实际视觉质量检查文字溢出、遮挡、层级与风格，不以结构检查代替视觉审阅。
4. 真实业务测试题：介绍 Necto 核心功能与产品价值，8 页、可编辑 PPTX、渲染及质量检查。另用不预设页数/语言/受众的最短请求测试选项交互。记录用户点击信号、逐步工具回执、耗时、文件及渲染证据；不得人为制造确认信号冒充真实用户。
5. 若 AI 未自动发现/调用，先复现并审查当前宿主的实际工具发现、Skill 暴露与路由；复用 engine/host-skill/SKILL.md 与 MCP instructions/现有 Necto Apps 机制，只有证据证明存在缺口时才做最小改动。不引入独立的重复生成流程，不把自定义长 Prompt 当成产品解决方案。

### P0 实测结果（2026-12-01，owner Mac，Necto ChatGPT 侧边栏）
- 输入原话「使用 Presentation Director，帮我做一份介绍 Necto 的演示文稿」，无其他提示。任务 `deck-20261201-143018`（在 `~/Documents/Presentation Director/Decks/`）。
- 时间线：14:30:18 start_task（原话完整写入 conversation_text，ui_language 自动 zh）→ owner 在页面亲自选择并确认 14:32:31（PPTX、8–10 页、教师/研究者、工程平台、仅用提供资料、技术风格）→ 14:34:38 generate v1 → 14:34:52 render_check（PowerPoint 渲染，10/10 页，passed）→ 14:35:01 export（与 v1 字节一致）。全程无人工复制粘贴、无代确认。
- 流程判定：自然语言发现 → 确认页 → 用户确认 → 自动继续 → 生成/检查/导出 PASS。中文渲染正常，无溢出或遮挡。
- 发现：① 草稿顶层 `output_format` 为 `html-revealjs`，与选项默认 PPTX 不一致（确认后正确为 pptx，无实际影响）；② 版面偏空——two_column 卡片与表格按内容高度贴顶，多数页下方约 1/3 空白；③ Web Provider 收不到图片，宿主模型检查后 9 秒就导出，没有做视觉审阅，仍只靠引擎结构检查；④ 内容由宿主模型撰写，第 8 页放了内部测试证据（含「未测试」），第 10 页结尾两条像免责声明，与所选受众不太匹配。
- 最短请求（不预设页数/语言/受众）这一条本次已覆盖：同一句话即为最短请求。

### 12-01 后续决定（owner）
- 依赖漏洞：Dependabot 49 个告警已清零（`4534399`，CI 通过）；Pillow 13 需要 Python 3.11+，所以引擎依赖限定在 3.11 及以上，合约包仍支持 3.10。Mac 开发验证安装已同步升级。
- **先做视觉品质，再做安装包。** 方案定稿候选：`docs/design/2026-12-01-visual-upgrade-plan.md`；验收：`.agent/evals/visual-upgrade.md`。顺序为 Phase 1（视觉合同 + 现有版式）→ 2（8 种语义版式）→ 3（质量门禁）→ 4（Necto 重跑对比）→ 5（安装包）。
- macOS 安装包不签名、不公证（owner 不购买 Apple 开发者账号，不再询问）。

### 后续开发和发布验收（按顺序）
| 工作项 | 状态 |
|---|---|
| 去除个人路径及 Windows 构建路径残留 | PASS（上述源与候选范围） |
| Windows 0.1.1 构建、静态审计、160 项测试 | PASS |
| Necto stdio 兼容、Mac 本机实际发现及任务状态 | PASS |
| P0 自然语言 → 真实选择页 → 用户确认 → 生成 → 渲染 → 导出 | OPEN，优先 |
| 真实 Mac 视觉 QA、中文渲染和大 deck MCP 时限 | OPEN；旧 LibreOffice 中文非粗体缺失问题需复核；优先现有 PowerPoint/Keynote |
| macOS 可重复构建安装包及用户级自动注册/卸载 | OPEN；不能依赖 owner 开发环境、Codex 私有 runtime 或开发目录 |
| Windows 新版干净用户安装回归及 Necto 自动接入/卸载 | OPEN；保留 WorkBuddy/Codex/Claude 的兼容性；现有试用机操作边界须遵守 |
| Necto Apps 界面展示/自动发现 | OPEN；先验证短请求和真实缺口；未实现的 UI 不得标为可用 |
| 官网新版本发布 | BLOCKED，需通过目标环境验收、发布包审计和回滚准备 |

安装器注册须复用 Necto 已验证实例配置契约及锁，保留其他 Server、拒绝冲突、卸载只清理自己的条目和程序，保留用户演示文件；不自动授予 Host Access。不强制用户预装 Codex。关注已知 pptxgenjs image-size 依赖警告以及第三方许可范围，正式发布前核对。

### 当前工作树与续做
- 11-30 的未提交修改：engine/README.md、engine/__init__.py、engine/core.py、engine/mcp_server.py、packaging/windows/build.sh、scripts/hooks/claude-presentation-director-prompt.py、skills/deck-builder/SKILL.md；新增 engine/mcp_entrypoint.py。本交接更新同样未提交。
- 无正在执行的构建、MCP 会话或自动任务；未发布网站、未提交/推送代码。先核对 git status 与本节证据，不重复已完成的构建工作；如修改候选代码，旧包 PASS 不自动覆盖新版本。
- 次日第一步：在当前 Necto ChatGPT 对话使用上述 P0 短请求，实际调用已注册 Server 并打开确认页，让 owner 选择。成功后再继续完整生成和产品化。保留 11-23 工作计划的 W8 试用者验收与历史 PlanV1 独立工作流。

---

## 首轮产品化（2026-11-23 起，历史基线）

### Completed
- 方案审查与 Codex 复审完成，结论见 `docs/distribution/2026-11-23-engine-plan-review-brief.md` 第 7 节。
- 已删除专有的 `skills/pptx/`；自有代码改为保留所有权利（`LICENSE`）；官网去掉「开源」字样。
- 工作计划：`docs/distribution/2026-11-23-work-plan.md`；试用环境已远程核实（Win11 x64、WorkBuddy 5.11.3、WPS、无 PowerPoint）。

### Current State
- owner 2026-11-23 采纳全部建议：LibreOffice 渲染、首轮不签名、试用者两次桌前配合、Mac 已装 LibreOffice。
- 顺序 1 完成：`engine/deck_spec.py`（deck-spec v1）、`schemas/deck-spec-v1.schema.json`、`engine/generator/`（pptxgenjs 4.0.1 固定）、样例 `engine/samples/weekly-report.json`。
- 检查点通过（2026-11-23）：试用机 WPS 12.1 经 COM 改图表数据 62→70、表格单元格、标题文字后保存，回读文件图表缓存与内嵌数据表均为 70，6 页与备注保留。测试文件在试用机 `C:\PD-Test\`。
- 已知：本机 LibreOffice 26.8 在 macOS 27 上丢失所有非粗体中文（与文件无关，空白文档同样复现）；Mac 版面检查暂用 PowerPoint 导出 PDF（在 PowerPoint 容器目录内操作，无授权弹窗）。Windows 上的 LibreOffice 渲染待顺序 2/4 验证。
- 观察：pptxgenjs 依赖 image-size 有高危提示，仅解析图片时触发，首轮不传图片。

- 顺序 2 完成（2026-11-23）：`engine/render_check.py`（LibreOffice→PDF→pypdfium2 出图、总览图、python-pptx 结构检查）、`engine/core.py`（共用步骤）、`engine/cli.py`、`engine/mcp_server.py`（MCP SDK 2.3.0，stdio，6 个工具；引擎拒绝原因经 ToolError 原样给到模型；协议输出外的打印转到 stderr）。新任务默认 PPTX、不用 AI 生图（否则守卫要求额外的生图设置页）。依赖在 pyproject 的 `engine` 附加项（pillow 用 12.3.0 以兼容 3.10）。
- 验证：本机命令行全流程（确认前拒绝→三步确认页→v1→检查前拒绝导出→检查 6 页通过→v2→导出 v1）；真实 MCP 客户端经 stdio 列出 6 个工具并收到中文拒绝原因；全部 154 项测试通过。

- 顺序 3 完成（远程，无需试用者）：WorkBuddy 自身界面文字写明用户级连接器配置是 `~/.workbuddy/mcp.json`，技能目录 `~/.workbuddy/skills/`；安装时 WorkBuddy 的技能监视器即时察觉新技能。连接器似乎在新建任务时才加载，日志里还没有连接记录——留到试用者实测时确认。
- 顺序 4 完成：`packaging/windows/`（build.sh 在 Mac 上出 ZIP：Python 3.12.10 嵌入版 + 依赖按 uv.lock + Node 22.23.4 + 引擎 + 确认页 + 许可/第三方声明；install.ps1 按用户安装、LibreOffice 26.2.7 官方 MSI 校验后安装、自动接入 WorkBuddy/Codex/Claude 桌面版/Claude Code、自检；uninstall.ps1 反向清理）。用户入口 = 解压后双击 `Setup.cmd`。没做 Inno Setup：没有 Windows 构建机，且与“下载→解压→双击”的测试者流程一致。
- 试用机实测（2026-11-23）：首装约 11 分钟（主要是下载 LibreOffice）、覆盖重装约数秒；自检 6 页通过，Windows 上 LibreOffice 中文渲染正确；按 mcp.json 的启动方式用真实连接器客户端连通，6 个工具、新建任务正常；Codex/Claude 桌面版接入用假用户目录测试：替换旧条目、保留其他配置、备份原文件、TOML 可解析，卸载后清理干净。
- 确认页的上游设计库名字已从可见文案中去掉；未写 theme 时自动用确认页所选配色。

- 顺序 5 完成（2026-11-23）：官网上线不公开的测试下载页（noindex、未从任何页面链接），公网完整下载后校验值一致。页面地址、服务器版本目录与回滚方法记在 Necto 私有仓库 `.agent/handoff.md`，不写进本公开仓库。
- 试用机已装好且不再卸载，试用者直接使用。
- 11-23 晚三处修复，已重装到试用机并更新测试下载：① 确认后自动继续（新工具 `wait_for_confirmation`，每次约 45 秒，用户不需回到对话报告）；② 安装 LibreOffice 加 `REGISTER_NO_MSO_TYPES=1`，不抢 Office/WPS 默认打开；③ pptxgenjs 内嵌图表表格有格式错误，Excel 打开会“修复”并与图表断开——生成后自动修正，并改用 strRef 分类。owner 已在 Mac PowerPoint 实测「编辑数据」后图表随之变化；WPS 同步复测通过。

- 11-23 夜：HTML 输出已加入引擎（单文件、离线放映、pakco 主题、内嵌 SVG 图表）；按确认页的输出格式生成 PPTX / HTML / 两者；HTML 检查用本机 Edge/Chrome 无界面打印成 PDF 出图 + 页内脚本量溢出。试用机自检两种格式都通过（LibreOffice + Edge）。官网正式产品页已放下载按钮。

### Next Steps
- 顺序 6：试用者桌前实测（W8），顺带确认 WorkBuddy 新建任务时能连上连接器、点「信任」的流程。
- 之后：Mac 安装包；再考虑插件市场（Claude Code / Codex 插件、Claude 桌面扩展 .mcpb）——发布前查官方提交规则。网页版需另做在线服务或经 Necto，未定。

### Key Decisions
- 首轮只做 Windows x64 + WorkBuddy stdio + PPTX + A/D 检查；HTTP、豆包、Necto、第二个系统推迟。

### Review 时间
- 无

### 验收标准
- 见工作计划 W8。

---

## 历史：PresentationDirectorPlanV1 Freeze Candidate

## Completed
- Closed the governed-expression, deterministic producer, and locked-CI implementation blockers on Draft PR #12.
- Added strict production input and Plan schemas, regenerated the six-slide RFC 8785 golden Plan, and recorded negative tests for legacy/malformed input.
- Removed the ungoverned dataset namespace, closed image/screenshot inputs to approved assets, and defined object-level font-family assignment semantics.
- Kept Playwright out of the contract wheel's default runtime and added exact Python 3.10/3.11 contract compatibility jobs beside the primary 3.12 verification.

## Current State
- Branch: `codex/presentation-plan-v1-freeze`.
- The candidate remains Draft pending GitHub CI and independent cross-repository freeze review.
- Eligibility, Provider routing, GenerationRequest, and PPTX generation remain out of scope and unimplemented.

## Next Steps
- Review the pushed diff and GitHub CI evidence.
- If the candidate receives GO, freeze the exact Plan/capability versions and begin BPS compatibility work before Eligibility.

## Key Decisions
- `brief-confirmed.json` remains a mutable standalone workflow input and cannot be a governed producer source.
- Capability vocabulary comes from business/file-format semantics, not restricted `skills/pptx` implementation details.
- Ruff/format gates cover the new contract surface; legacy UI/state lint debt remains separate while full tests and compileall cover the repository.
