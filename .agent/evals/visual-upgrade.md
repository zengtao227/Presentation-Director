# Eval：视觉品质升级

方案：`docs/design/2026-12-01-visual-upgrade-plan.md`
基线：任务 `deck-20261201-143018` 的 v1（deck-spec 与 PowerPoint 渲染总览图）；v1 的 deck-spec 复制为固定回归样例。

## 验收条件

| # | 条件 | 验证方式 | 状态 |
|---|---|---|---|
| E1 | 旧的逐页内容文件仍能生成；已有测试全部通过 | `.venv/bin/python -m pytest -o addopts="" -q` | PASS（Phase 1，167/167） |
| E2 | 同一内容、4 个不同视觉方向的生成结果在配色、字体、形状、构图上明显不同 | 生成 4 份并拼成总览图，owner 审阅 | PASS（Phase 2，owner 确认四种风格总览图） |
| E3 | Necto 样例没有「上半页有内容、下半页空白」的页面（封面、章节页、引言页除外） | 版面占比检查 + owner 审阅总览图 | PASS（Phase 1，Claude 复审与 owner 人工确认） |
| E4 | 8 种新版式只接受有数量上限的语义输入，PPTX/HTML/both 都能生成；截图仅用确认素材，Pillow 定尺寸，缺图降级；架构图原生形状及绑定连接线可编辑 | schema 正负例、三种输出、授权/缺图测试、PowerPoint 实际拖动节点确认连线跟随 | PASS（Phase 2：schema 正负例、三种输出、截图授权测试；两种架构布局的节点移动由 Claude 实测，owner 确认） |
| E5 | 中英文、长短内容的压力样例没有溢出或越界（检测依据是渲染后 PDF 中文字的实际位置） | 压力样例 + 渲染检查 | PASS（三种目标渲染器） |
| E6 | PowerPoint、WPS、LibreOffice 三种渲染都显示正常 | Mac 上用 PowerPoint；HP Windows 上用 WPS/LibreOffice | PASS（9 份同字节输入，240 页自动检查；人工抽查见下） |
| E7 | 既有必须修复项仍阻止导出；连续至少 3 页同版式以结构化警告返回且不阻止导出 | 单元测试 | Phase 3 最终修订及测试通过，待 Claude 复审 |
| E8 | Necto 侧边栏用同一句请求、相同确认设置，通过自然语言跑完全流程 | 实测记录 + owner 审阅 v1 与新版的对比 | PPTX 部分 PASS（2026-12-02，任务 deck-20261201-235350）；HTML 部分转入 Phase 4A |

## Phase 1 验收记录（2026-12-01）

- 基线 `f5efb34`。Claude 首轮 REQUEST CHANGES，修订后第二轮 APPROVE；独立重跑 167 项测试通过，商务简报与高端品牌 PowerPoint 渲染检查无问题。Claude 未独立复核 HP 汇总报告，E6 依据 ChatGPT 的实机证据。
- owner 已在 Mac 预览中查看 Claude 复审的两张总览图（商务简报、高端品牌），确认「我已经看过了，挺好的」。接受 Phase 1 的风格与构图改善，E2 的进一步内容页差异留到 Phase 2；不是宣称所有渲染页面均已人工逐页检查。
- 固定回归样例：`fixtures/visual-upgrade/` 下的 necto-v1、pressure-zh、pressure-en 三个 JSON 文件，另用现有 weekly-report 样例。六个方向各 10 页、中英文压力各 7 页、周报 6 页，共 80 页；Mac PowerPoint、HP Windows WPS 12.2.0.23196 和 LibreOffice 26.2.7.3 各 80 页，实际 PDF 文字完整性及区域检查零问题，9 份输入 SHA-256 一致。167 项全量测试通过（87.31s）。
- 本地证据根目录（git 忽略，不随产品包分发）：`outputs/phase1-review-fixes/final-validation/`。PowerPoint：`reports.json`、`comparison.png`。HP WPS/LibreOffice：子目录 `PD-Phase1-E6-20261201-162642/` 中的 `wps-validation.json`、`engine-verification/report.json`、`pytest-after-wps-fix.log`、`libreoffice/libreoffice-validation.json`、`libreoffice/e6-cross-renderer-summary.json`、安装报告及各渲染 PDF/PNG。汇总在 Mac 上生成，HP 原始导出文件在对应测试目录。
- HP WPS 32 位 COM 兼容别名实测后修复引擎识别；安装 LibreOffice 后 WPS 仍是默认渲染器，Office 文件关联不变。Mac LibreOffice 中文缺失仍为已知限制（不计入 Windows LibreOffice PASS）。
- 非阻塞后续项：Phase 2 调整卡片短线与标题距离、丰富构图和 8 种语义版式；Phase 3 评估中英混排尾部孤行及设计警告、遮挡和图表文字检测；Phase 5 同步 Windows 安装器的 WPS 识别。HTML 版式统一、新安装包及新版 Necto 全流程尚未验收。E4/E7/E8 保持待做。

## Phase 2 开发验收记录（2026-12-01，待独立审查）

- 基线 `abc7021`，工作树尚未提交。新增八种语义版式、向后兼容的 schema、HTML 对应版式、截图授权与 Pillow 尺寸解析、原生架构连接线；不使用 Lucide 或外部图标库，使用自有几何图标。原 `necto-v1.json` 未修改。
- 固定新版样例：`fixtures/visual-upgrade/necto-phase2.json`（10 页，无授权截图自动降级）与 `phase2-pressure.json`（9 页，覆盖八种版式及两种架构布局）。压力样例的测试图片为合成图，不是实际 Necto 截图。首轮发现六格 Bento 正文越界，修复紧凑卡片标题高度后原样例通过，未放宽检查。
- 全量 pytest 193/193（新增 26 项，67.70 秒）；改动的 Python 文件 Ruff 检查通过，git diff --check 通过。专项测试覆盖 schema 数量限制、非法图关系/坐标、截图授权/缺图/损坏图片/符号链接、三种输出格式及 OOXML 节点连接。
- 最终七份样例：四种 Necto 视觉方向（商务、科技、高端品牌、学术），两种风格压力样例（商务、高端品牌），原 Necto v1 回归，共 68 页。Mac PowerPoint、Chrome HTML、HP WPS、HP LibreOffice 各 68 页，总 272 页自动检查通过；Office 同一输入 SHA-256 一致。不是人工逐页视觉检查。
- E4 原生连接：在实际 Mac PowerPoint 应用中使用 AppleScript 对独立副本的分层架构节点 `PDNode_panel` 向右移动 36pt，连接线宽度增加 36pt，起止端仍连接原节点；已保存并回读副本，原始 PPTX 哈希未变。鼠标实际拖动仍需独立审查者完成；E4 暂不作最终 PASS。
- 证据根目录 `outputs/phase2-final-validation/`：`summary.json`、`reports.json`、`pytest.log`、各样例 `final.pptx` / `final.html` / `rendered.pdf` / `contact-sheet.png` / `html-contact-sheet.png`；`hp/validation.json`、`hp/export-report.json`、`hp/wps/`、`hp/libreoffice/`；`connector-edit/applescript-result.txt` 及实际编辑后副本。HP 原始文件位于 `%USERPROFILE%\PD-Phase2-Validation-20261201`。汇总在 Mac 项目目录生成。
- E2/E3 需要 owner 对新版实际总览图审阅；E5/E6 为上述样例自动检查通过，不代表任意合法长度组合或任意平台均验证。HTML 架构用分组与关系视图简化表达；Mac LibreOffice 中文缺失仍是已知限制。Phase 3 设计警告、遮挡检查以及 Phase 4 实际 Necto 全流程未开始。独立审查前不提交、不部署。

## Phase 2 R1/R2 修复与复审记录（2026-12-01）

- Claude 首次独立审查 REQUEST CHANGES；owner 确认四种风格总览图、原生节点移动效果和 HTML 分组/关系列表，三项不再重复调整。Claude 独立复测两种架构布局的实际 PowerPoint 节点移动与原生连接关系，通过；不声称 ChatGPT 的鼠标拖动已成功执行。
- R1：分层架构图按生成器首次出现的分组顺序和组内节点顺序，仅允许相邻层或同层相邻节点连线。拒绝时列出非法边，并建议 radial 或拆页。压力样例删除 n0→n6，保留 8 个节点及其余 11 条边；新增两种非法输入和合法顺序测试。不改变 nativeEdge、连接点及原生连线生成逻辑。
- R2：Bento、Process、Comparison 采用标题与正文紧凑组，文字顶部对齐、框间距 0.22 英寸，组整体居中；流程说明字号按可用高度选择，上限 c.column。卡片外框、网格与 HTML 生成器保持原样。
- 最新回归：196/196 pytest（64.12 秒，新增 3 项）；专项 29/29；四种 Necto 风格各 10 页、两种压力样例各 9 页，Mac PowerPoint/Chrome HTML/HP WPS/HP LibreOffice 各 58 页，232 页自动检查通过，HP 12 份 PDF 的输入 PPTX SHA-256 与 Mac 一致。六张分层架构图 38 条连线对无关节点内部的几何交叉数为 0；64 组标题/正文框间距 0.22 英寸且顶部对齐；卡片外框位置、尺寸与修复前一致。已查看实际 PowerPoint 修复前后对比图，代表页断层及遮挡问题得到改善。原 necto-v1.json 未修改；git diff --check 通过。不是所有合法输入和全部页面人工逐页验收。
- 证据目录 `outputs/phase2-fix-validation/`，重点 `summary.json`、`pytest.log`、`reports.json`、`layout-checks.json`、`before-after.png`、`hp/validation.json`、`hp/export-report.json`、各样例 PDF/PPTX/总览图。HP 原始测试目录 `%USERPROFILE%\PD-Phase2-Fix-20261201-230833`。上一轮证据保留，最终验收以本轮报告为准。R1/R2 复审结论见下一节。

### R1 连接点补丁（第二轮复审后的最小修复，已 APPROVE）

- Claude 第二轮复审确认 R2 通过，R1 相邻层远端列连线仍可能选侧边连接点、穿过无关节点。修复仅限 `nativeEdge` 接收 arrangement 并选择连接点：分层跨行固定 2→0 或 0→2，同层固定 3→1 或 1→3；radial 原启发式不变。未修改 schema、R2、HTML、网格或连接线绑定机制。
- 新增真实 PPTX 几何回归测试 `test_layered_connection_sites_avoid_other_nodes`：两层各 4 节点，32 条有向跨层边和 12 条同层相邻边，分 4 张合法图生成。修复前实测 a0→b3、a3→b0 及反向共 4 条边穿过无关节点，测试失败；修复后 44 条边均通过连接点和实际线段与无关节点内部不相交检查。专项 30/30（2.35s）；node --check、专项 Ruff、git diff --check 通过，necto-v1 未修改。
- 最新证据 `outputs/phase2-fix-validation/r1-sites/`：red-test.log、green-test.log、reports.json、regression-run/test_layered_connection_sites_0/deck/final.pptx，以及 necto-business、pressure-business 两份实际 PowerPoint 渲染结果（10+9=19 页，零问题）。两份样例所有 slide XML 与上一轮完全一致；新增回归图覆盖原样例未触发的漏洞。按 owner 本轮范围不重跑 HP 全量或完整 pytest；上一轮 196 项及 232 页结果为此前版本证据，不冒充最新全量结果。
- Claude 最终复审 APPROVE：另以三层（1/4/3 节点）31 条连线复测，与无关节点交叉 0；本机全量 pytest 197/197。Phase 2 关闭，由 Claude 提交推送。

### Phase 3 待办（Claude 非阻断观察，本轮不改）

- 分层图相邻节点之间的箭头偏小。
- 同一对节点反向重复连线（a→b、b→a）重叠。
- 节点重名导致 HTML 关系表达难以区分。
- 两行流程的跨行箭头与阅读顺序。
- 引言页中英混排或中文尾部孤行。
- resolved-assets.json 重复保存 base64 图片导致版本体积增大。
- 无截图降级为要点页时的留白。
- HTML 整体偏空；保留 owner 已认可的架构关系简化形式。

## Phase 3 质量门禁（基线 c77dcb7，待 Claude 审查）

- Owner 限定五项：报告增加 warnings；连续至少 3 页同版式及复用 orphanedCjk 的孤行估算；分层节点间距；反向重复边拒绝；素材临时文件清理。未新增模块或依赖；不实现其余警告、遮挡/图表检测、评分、节点重名或跨行流程箭头。
- `check-report.json` 的 warnings 使用 page、issue、suggestion；连续版式按连续段记录起始页及范围，PPTX 原生内容文本框的孤行估算由生成器复用现有算法、按最终字号和宽度产生 `generation-warnings.json`（只含警告，无图片数据）。HTML-only 和旧版没有 PPTX 估算时仍支持连续版式警告。缺失或损坏的可选诊断文件不影响硬检查；既有 passed 判定、issues、export guard 保持不变。宿主 Skill 明确警告不阻断交付。
- 分层图 gap 唯一参数由 0.26 调为 0.45 英寸；两种架构图拒绝反向重复边，提示合并成一条。Phase 2 全部 44 条有向连接回归保留，反向边分开生成，并核查同层实际间距。resolved-assets.json 仅在临时目录存在，正常返回或异常均清理；输出 PPTX/HTML 内嵌图片保留。
- 全量 pytest 203/203（66.83 秒，较基线新增 6 项；专项 7/7 包含既有几何回归）。Mac PowerPoint 重生成 Necto 商务 10 页及压力商务 9 页，现有硬检查零问题。逐页 XML 仅第 3 / 5 页（分层图）变化，同层 7 条连接的间距均为 0.45 英寸。人工查看受影响的 7 页对比图，节点间空间改善；不重跑 HP 或其他风格。
- **已知估算限制**：实际 PowerPoint 的 Necto 第 9 页引言末行仍为“务。”，原 orphanedCjk 未报；压力第 1 页“示例处理记录总量”被估算提示，但实际图中看似单行。合成孤行回归能触发警告并验证不阻断导出，不能据此宣称现有算法覆盖真实样例的所有孤行。本轮按 owner 要求不改变测量规则、不自动重排文字；请 Claude 核实该限制是否可接受。
- 证据 `outputs/phase3-validation/`：pytest.log、reports.json、affected-pages-before-after.png、necto-business/ 与 pressure-business/ 的 final.pptx、check-report.json、generation-warnings.json、逐页 PNG。无 resolved-assets.json 副本。git diff --check 通过，旧 necto-v1、schema JSON、render_check.py、HTML 生成器未改变。未提交、推送、部署；待独立审查。

### Phase 3 独立审查后的删除修订（待最终 APPROVE）

- Claude 独立复跑 203 项通过，确认其他四项以及连续版式警告通过；唯一 REQUEST CHANGES 是孤行警告在真实样例中漏报与误报。Owner 确认删除而非修补，不引入 PDF 分行或其他测量系统。
- 已撤回新增 `slideDiagnostics`、`addText` 包装、`generation-warnings.json` 写入和读取及相应测试断言。`generate.mjs` 与基线 `c77dcb7` 相比仅剩分层图 gap 0.26→0.45 英寸；Phase 1 已有 `orphanedCjk` 排版自适应逻辑保留。连续版式警告、硬检查/导出守卫、反向边拒绝、临时图片清理不变。
- 最终全量 pytest 203/203（66.94 秒），相关专项 4/4；Necto 和压力样例重新以实际 Mac PowerPoint 渲染，10+9 页硬检查零问题。全部 19 页 slide XML 与删除前 Phase 3 结果逐字节一致；两个新版本 `warnings` 均为空，无 generation-warnings.json 或 resolved-assets.json，压力样例图片仍嵌入。HP 按审查范围未重跑。
- **已知限制（人工视觉审阅）**：Necto 第 9 页引言的末行“务。”仍存在。孤行由 owner 查看总览图时人工确认，不提供不可靠的自动警告。不再将此项列为自动化门禁要求。前一轮孤行诊断及渲染证据作为历史记录保留，不代表当前功能。
- 最终证据 `outputs/phase3-validation/final-review/`（pytest.log、reports.json、summary.json、两份样例的实际 PPTX/check-report.json/逐页 PNG）。git diff --check 通过，基线及固定样例不变，未提交、推送、部署。仅待 Claude 核实删除修订并给出最终结论。

## Phase 4 Necto 实测记录（2026-12-02）

- owner 在 Necto ChatGPT 侧边栏只输入「使用 Presentation Director，帮我做一份介绍 Necto 的演示文稿」。23:53:50 start_task；23:56:07 owner 亲自确认（两者都要、8–10 页、教师/研究者、高端品牌深色）；23:58:02 生成 v1；23:58:14 检查发现第 5 页溢出、不通过；23:58:30 模型修改后生成 v2；23:58:46 v2 通过（PowerPoint + Chrome 各 10 页，无问题无警告）；23:58:51 导出 v2。
- Claude 审阅 PPTX 渲染图：7 种版式交替，无大片空白，内容匹配受众且不含内部测试数字。非阻断：Bento 小卡片与流程卡片的正文字号偏小。owner 确认 PPTX 部分达标，关闭。
- HTML 输出字号过小、版式单一，转入 Phase 4A。逐页内容固定为 `fixtures/visual-upgrade/necto-phase4.json`，作为 4A 的对比样例。
- 同轮修复：删除视觉方向页上无效的 HTML 风格选择器入口（`53dcc00`）。

## Phase 4A 验收条件（HTML 视觉品质）

| # | 条件 | 验证方式 | 状态 |
|---|---|---|---|
| H1 | 每种版式有独立构图，封面为 Hero 式大标题；正文在 1600×900 画布上不小于 32px | Chrome 渲染总览图 + 样式检查 | PASS（2026-12-02 Claude 审查；修复后复审确认流程页无多余箭头） |
| H2 | 架构图为 SVG 节点和连线，节点、分组、连线全部保留，连线不穿过无关节点 | 单元测试 + 渲染图 | PASS（初审：标签可被静默裁切；修复后复审 APPROVE） |
| H3 | 单文件离线打开，全屏/窗口下保持 16:9 比例，不新增依赖 | 断网打开 + 依赖清单无变化 | PASS（仅 Chrome 实测） |
| H4 | 溢出、页数等必须修复类检查继续有效；PPTX 输出逐字节不变 | 全量 pytest + PPTX 对比 | PASS（初审 FAIL：溢出检查漏报；修复后复审 APPROVE：漏报 0，pytest 211/211，PPTX 逐字节一致） |
| H5 | owner 对 `necto-phase4.json` 改造前后的 HTML 截图对比满意 | owner 审阅 | PASS（2026-12-02 owner 审阅两种 Necto 改造前后对比图后确认通过；Phase 4A 关闭） |

### Phase 4A 独立审查记录（2026-12-02，Claude，基线 `342285f`，未提交工作树）

结论：**REQUEST CHANGES**。构图、SVG、比例、PPTX 不变均达标；阻断项是新版式让文字溢出卡片、压到页脚，而 HTML 检查只比较幻灯片外边界，结果仍报通过。

核实到的事实：
- 改动范围只有 `engine/html_deck.py`、`tests/test_engine_phase2.py`；生成器、schema、依赖清单没有改动。两种风格的 PPTX sha256 与改造前一致（`4a2ce0ff…`、`125b0824…`）。`tests/test_engine_phase2.py` 本机重跑通过。
- H1：14 种版式各有独立结构（Hero 封面、编号列表、开放双栏、有方向的对比、Bento 大小卡、编号流程、大数字指标、SVG 架构图等）。正文最小 32px；低于 32px 的只有页脚 18px、封面脚注 26px、中心辐射图节点上的分组小标签 24px，这些都不是正文。观察：标题换成 2–3 行时架构图整体缩小到 0.83–0.93 倍，节点文字实际约 26–30px。
- H2：7 个 SVG 单元测试覆盖全部节点、分组、连线、方向和“不穿过无关节点”。
- H3：`browser-playback.json` 记录 5 种窗口尺寸 + 全屏、翻页、主题切换、演讲者预览，外部请求 0、页面错误 0。缩放依赖 CSS `zoom` + `calc(100vw / 1600px)`，只在 Chrome 实测过，Safari/Firefox 未验证（观察）。

阻断问题（证据在 scratchpad 的 `stress.py`、`realistic.py` 和截图）：
1. **检查漏报**：`CHECK_JS` 只判断元素是否超出幻灯片外边界。用真实长度内容（6 张 Bento 卡片，标题 9 字、描述 40 字，标题一行）测试，文字溢出卡片 23px、压到页脚、图标被挤出卡片，内置检查结果是 `[]`。改造前的引擎渲染同样内容没有问题。在 schema 允许的上限内，还有 Bento 3 卡、引用页、英文 6 条列表、6 步流程同样漏报。
2. **已交付的验收样例里有重叠**：`final/legacy-en` 第 3 页右栏最后一条与页脚分隔线重叠（栏底 854 > 内容区底 820），检查仍报通过。
3. **5–6 步流程最后一步多一个指向空处的“←”**：`.pd-flow.pd-many .pd-step:nth-child(n+4)::after` 也命中了最后一步。`final/pressure-*` 第 3 页的「06 交付」下方可以看到。
4. **架构图标签被静默裁切**：`foreignObject` 默认裁掉超出部分。达到 schema 上限时（中心辐射图节点名 28 字 + 分组名 28 字；3 层图层名 28 字），文字被切掉，检查看不到。

最小修复方案（已在副本中验证）：
- `CHECK_JS`：每个元素除了和幻灯片外边界比较，还要和最近的容器（`.pd-stage,.pd-tile,.pd-step,.pd-stat,.pd-column,.pd-before,.pd-after,foreignObject`）比较上、下、右三边。
- `_architecture_svg`：层名文字包一层 `<span>`，这样检查才能测到它。
- 流程箭头选择器改为 `:nth-child(n+4):not(:last-child)::after`。
- 双栏：任一栏有 4 条以上要点时，统一收紧标题和间距，正文仍保持 32px。副本中试用的是 `:has(li:nth-child(4))` 加标题 38px、间距 20/16px，作用在单栏上；正式修改时应改为作用于整个 `.pd-two`，让两栏标题字号一致。
- 副本验证结果：6 份验收 deck 全部通过新检查（legacy-en 用双栏修复后才通过）；极限样例中原本漏报的 7 页全部被检查到；真实长度 6 卡 Bento 会被检查拦下，转入“模型修改内容后重新生成”的既有流程。

修复后的复核：
- 用修复后的引擎重跑 `outputs/phase4a-validation/render.py`，6 份 deck 全部通过。
- 6 步流程页确认没有多余箭头。
- 重跑全量 pytest。
- 补 1 条单元测试，断言检查会报告超出卡片的文字。
- 然后交 owner 做 H5。

### Phase 4A 审查修复复核（待 Claude 最终复审）

- 仅实施上列四项：CHECK_JS 保留幻灯片边界判断，新增最近内容容器上/下/右边界判断；层名文字包 span；末步骤箭头选择器排除最后一项；`.pd-two:has(li:nth-child(4))` 统一两栏标题 38px、正文 32px 和紧凑间距。PPTX、schema、pakco runtime、依赖和固定样例均未修改。
- 新增 1 条实际 Chrome 回归测试，六卡 Bento 正常短文页不报错，40 字描述的溢出页必须报错。修复前 RED（passed=true、issues=[]），修复后 GREEN。原审查 realistic.py 和 stress.py 原样复跑；真实六卡溢出被拦截，审查记录中的 7 个极限内容漏报全部报出（zh 8/13/14/16，en 2/7/9）。这不是新增自动排版或任意遮挡检测。
- 原 render.py 重跑六份 deck 52/52 页全部通过新检查，覆盖 14 种版式；全量 pytest 211/211（98.47 秒），Ruff 范围检查与 git diff --check 通过。两种 Necto PPTX 与基线固定测试时钟文件 cmp 逐字节一致。
- 实际 Chrome 播放检查压力样例第 3 页两种风格的六步流程：前五步方向依次 →、→、↓、←、←，第六步 ::after 为 none。legacy-en 第 3 页末条文字底边由 830.06px 降至 786.59px（内容区底 820px，页脚顶 832.20px），两栏标题均 38px、正文均 32px。
- H1/H2/H4 修复复核证据已完成，待 Claude 最终结论；H3 保留此前 Chrome 专项通过证据（本轮没有修改缩放/播放代码，未重跑 Safari/Firefox）；H5 待修复后 owner 正式确认。历史 FAIL 审查记录保留，不提前宣布关闭。
- 最终证据：`outputs/phase4a-validation/review-fix/` 六份样例及 reports.json；`outputs/phase4a-validation/review-fix-evidence/` 的 red-test.log、green-test.log、pytest.log、realistic.log、stress/report.json、regression-report.json、summary.json、两种 Necto 新对比图及流程/双栏截图。未提交、推送、安装。
- **Claude 复审（2026-12-02）：APPROVE。** 只复审上述四项修复。CHECK_JS、层名 span、箭头选择器三项与审查时在副本中验证过的补丁逻辑等价；双栏规则作用于 `.pd-two`，两栏标题一致，正文仍为 32px。本机独立复跑结果：`test_engine_phase2.py` 全部通过；realistic.py 只拦截六卡 40 字描述页，其余 7 页没有误报；stress.py 漏报为 0；`review-fix/reports.json` 六份全部通过且 issues 为空；两种 Necto PPTX `cmp` 一致；流程页和 legacy-en 第 3 页截图确认没有多余箭头，也没有压到页脚。据此 H1、H2、H4 改为 PASS，H3 维持“仅 Chrome 实测”，H5 待 owner。

## 不通过即停
- 新版式或新视觉合同导致旧内容文件生成失败。
- 任意渲染器出现必须修复类问题，而检查报告为通过。

## Phase 5 验收条件（安装与交付）

基线 `053e45c`（main）。owner 已批准修订方案，实施及隔离回归完成，实际平台验收仍有阻塞；以下状态按真实证据填写。实机证据统一放 `outputs/phase5-validation/`（git 忽略）。

| # | 条件 | 验证方式 | 状态 |
|---|---|---|---|
| P1 | macOS / Windows x64 安装包可下载、完整解压、双击安装；包含可独立使用的 Python、Node、锁定依赖、引擎与入口，不依赖测试者打开终端或安装开发工具 | 检查两平台 ZIP 清单、版本、SHA-256，实际从解压目录双击；Mac 必须在无 uv/Python 的独立账户或干净 Mac，从带下载隔离属性的 ZIP 验证；Windows 隔离全新安装；含空格/中文路径 | PASS（附前提）／首轮 FAIL（2026-12-03 necto 普通账户）：owner 经 Chrome 下载→访达解压→双击安装，HTML/Chrome 6 页通过，但 PowerPoint 出图 0 页，自检 passed=false；且 Setup.command 第 10 行 trap 中 `$LOG；` 在 bash 3.2 UTF-8 下被当成变量名，报 `LOG�: unbound variable`，用户看不到“安装未完成”提示。12-03 新包（29f45c7b…）复验：R1 生效，终端正确显示“安装未完成”；R2 诊断给出根因线索——PowerPoint 能打开文件，`save as PDF` 报 -9074；Chrome/HTML 6/6，Necto 两实例注册正常。仍 FAIL，-9074 原因未核实（证据 necto-recheck-result.txt）。owner 确认 necto 中 PowerPoint 从未启动、首启设置未完成；完成首启设置后在 necto 图形会话双击同一新包 Setup.command：「安装完成」，自检 passed=true，PowerPoint 6/6、Chrome 6/6，零问题；Necto 两实例注册 unchanged（无重复）。证据 necto-recheck2-result.txt。结论：Mac 安装 PASS。owner 12-03 判定：真实用户都已装并用过 PowerPoint，首启前提只出现在新建测试账户，不算产品缺陷，README 不加说明；未完成时安装器现会明确报 -9074 并提示安装未完成。证据 outputs/phase5-validation/mac-clean-account/necto-lifecycle-result.txt；HP 实机隔离安装脚本、自检通过（此前结论不变） |
| P2 | 自动注册适用的已安装宿主（Codex、Claude、Necto；保留 Windows 已支持 WorkBuddy），宿主实际可发现 presentation-director，重复安装不重复注册；Necto 同名保护遵循既有机制，其他宿主仅操作 presentation-director 条目 | 注册回归测试（已有、缺失、冲突、重复、其他条目保留）；目标宿主 CLI/实际 MCP initialize + tools/list；Necto 按实际实例私有配置契约验证 | PASS（按实例私有配置契约 + stdio，非侧栏 GUI）：necto 账户新装后 Necto default 与 necto 两实例各注册一条 presentation-director，按注册命令 stdio initialize + tools/list 得 7 工具；重复安装未产生重复条目。12-03 新包复装后两实例注册 unchanged、无重复。未在 Necto 侧边栏 GUI 中实测：owner 确认 necto 账户的 Necto 侧边栏目前不可用，此项不做；该账户无 Claude/Codex |
| P3 | 覆盖升级使用相同安装路径、升级为目标引擎、自检失败提示重跑旧版 ZIP 恢复；保留用户 Decks/、PPTX/、PD_WORKSPACE 与已有 Necto/其他宿主配置，不误停其他进程 | Mac、HP 实机各一次覆盖升级，安装前后样例数据/其他注册项 SHA-256 或语义比对、版本/文件哈希、自检失败提示回归测试；现有 Necto 匹配入口不重写 | PASS（实机程序覆盖）：Mac 现用程序复制自检 PASS（跳过注册）；HP 旧 ZIP→新 ZIP 实际隔离升级 PASS，测试文件保留 |
| P4 | 双击卸载仅移除本产品程序及 presentation-director 注册/Skill（Necto 使用现有身份保护），重复卸载安全，不删除用户演示、其他宿主配置、Office 或共享运行时 | Mac、HP 实机各一次隔离卸载；回归测试验证 Necto 同名冲突、其他条目及用户文件保留、卸载入口可从安装目录启动 | PASS（Mac）：12-03 owner 确认卸载后演示文件仍在；代码核实 Uninstall.command 只删除 ~/Library/Application Support/PresentationDirector 并移除 PD 注册，不触及 Documents/Presentation Director。12-03 owner 在 necto 访达双击 -recheck 包的 Uninstall.command 两次（第二次“未安装”），安装目录不存在、两实例 servers 为空、无 Claude/Codex Skill 残留，证据 necto-uninstall-dblclick-result.txt；此前脚本卸载：necto 账户以 necto 身份执行已安装目录内 Uninstall.command exit0，两实例 PD 条目移除、安装目录删除；重复卸载返回“未安装”exit0。非 Finder 双击；Documents 受 macOS 隐私保护，用户文件保留未能读取核实 |
| P5 | macOS 未做 Developer ID 签名/公证的首开处理清晰；不改变系统全局 Gatekeeper，不抹去用户其他程序的安全属性 | 用具有真实下载隔离属性的最终 ZIP 经 Finder 解压、双击，记录系统提示及官方逐项允许打开步骤；验证后续能运行，不以无隔离本地 ZIP 代替首开测试 | 已观察：owner 实际下载的 ZIP 双击 Setup.command 被拦截，系统设置“仍要打开”后可运行；necto 为普通用户，放行需填管理员凭据，README 未说明。syspolicy 日志无记录、下载目录受隐私保护，故无系统侧证据，仅 owner 实操陈述 |
| P6 | Windows 安装器与引擎使用一致的 Office 识别规则，正确识别 32/64 位 WPS（含 PowerPoint.Application 兼容别名）、PowerPoint、LibreOffice；已有 Office 时不无故安装 LibreOffice，不改变默认文件关联 | 复用引擎实际识别结果；正负例回归、HP 实际 WPS/LibreOffice 检测与渲染；未安装 PowerPoint 的环境只记录模拟覆盖，不冒充实机 PowerPoint 通过 | PASS（WPS/LibreOffice 实机，PowerPoint 分支回归）：HP 新包实际 WPS 和 LibreOffice 各 6 页通过；无真实 Windows PowerPoint |
| P7 | 安装包只包含产品运行所需文件及许可声明，不携带 pakco 模板、风格选择器、社交卡片、动效展示等未使用演示文件；保留全部 36 主题 | 两平台 ZIP allowlist 清单检查；pakco LICENSE、base.css、runtime.js、themes/*.css 必须齐全；从实际包安装后测试主题/确认页/HTML 输出，不依赖源码目录 | 包清单 PASS（两包均 39 个 pakco 文件）；安装后确认页/主题复核随 P8 |
| P8 | 两平台从实际安装入口完成 PPTX 与 HTML 的端到端生成、渲染检查和 export；正常确认门禁不变，自检沿用 .selftest | 两平台实机开始→用户确认→生成 both→检查→导出；Mac 必须包括升级后 Necto 侧边栏一句自然语言请求，核实 Phase 4A HTML 版式及 PPTX，保留报告和产物 | PASS（Mac 真实 Necto 侧栏 10+10；HP 真实用户确认 + 已安装 CLI + WPS/Edge 8+8，检查、导出通过） |
| P9 | 全量 pytest 通过，新增安装、升级、卸载与包内容回归测试；现有 PPTX/HTML 引擎、schema、安全门禁及依赖无非必要变更 | pytest 最后日志/退出码；安装器语法检查；git diff --check、范围审查；必要依赖变化需实测原因及 owner 同意 | PASS：216/216（130.68s），新增 5 项；语法/Ruff/diff check 通过 |
| P10 | 补测 Phase 4A HTML 的 Safari 窗口 16:9 缩放与全屏（观察项，仅报告、不修） | 用已验收 HTML 在本机 Safari 实测，记录浏览器/系统版本、截图或测量值；如失败标明历史兼容性限制与复现，不修改 Phase 4A | PASS（2026-12-03 封面视觉观察）：Safari 27.2，macOS 27.2.1，普通/窄/矮窗口、系统全屏、F 键文档全屏均截图核实；无 HTML 或浏览器安全设置修改。证据 outputs/phase5-validation/mac-clean-account/safari-*.png；未做逐页 Safari 自动溢出检查 |

**保护边界：** 实机安装、升级、卸载使用隔离的产品安装根、测试宿主配置和演示工作区；不得删除、覆盖已有 Necto 安装或用户文件。如真实宿主验收必须修改现有 Necto 配置/使用中的产品安装，先停下请 owner 明确同意。已有注册的精确匹配项升级保持不变；Necto 未知或非本产品同名项拒绝覆盖；其他宿主仅操作名为 presentation-director 的条目。Owner 2026-12-02 批准第二步，明确不新增升级回退机制、不迁移自检工作区；自检失败提示重跑旧 ZIP。HP 按 runbook 操作。

### Phase 5 实施与阶段性验证（2026-12-02，待实机验收）

- 按 owner 修订：不新增自动回退或独立自检目录，保留覆盖复制→自检；失败提示重跑旧 ZIP。Claude/Codex 只处理同名条目，Necto 使用已安装的实例解析、worker 校验及生命周期锁，匹配入口不重写。旧版 Windows ZIP 复制保留在 `outputs/phase5-validation/previous/`。
- 新增 Mac ARM64 ZIP 双击入口及卸载，复用 Windows ZIP 与锁定依赖；共享 `packaging/stage-engine.sh` 精简 pakco。Windows 直接调用 `find_pptx_renderer()`，保留原 LibreOffice 后备路径。双击卸载入口复制到安装目录；Windows CMD 先离开安装目录，缺失程序时安全退出；不变更 Office 关联。
- 本轮实测新增故障：初版 Mac `uv python find --managed-python` 在仓库内返回项目 venv，ZIP 解压绝对 symlink 失败；改为 `--system --managed-python` 并验证 Python 版本/前缀与包内链接。Mac rsync 默认 quick check 漏掉同大小同时间戳的新文件，固定回归后改 `--checksum`。两项最终通过。没有引入自动回退机制。
- 最终两份 ZIP 均与当前引擎源码一致；pakco 清单正好 39 个文件（36 主题、base.css、runtime.js、LICENSE），无 templates/fonts/animations。实际 Mac ZIP 在含空格、中文的独立目录解压，受限 PATH 下 Python 和依赖均来自包内；实际 PowerPoint + Chrome 6+6 页自检零 issues；真实 stdio MCP initialize / tools/list 发现 7 工具（不是 Necto 侧栏验收）。
- 全量 pytest 216/216（130.68 秒，exit 0）；新增五个测试覆盖 Mac 宿主注册、真实 shell 生命周期（模拟运行时）、Necto 合并/冲突/锁回归、Windows renderer 入口、真实 PowerShell 脚本生命周期（模拟 Windows 命令）。Bash、Node、PowerShell 语法、Ruff、git diff --check 通过。PPTX/HTML 生成器、schema、确认页和依赖锁未修改。
- 环境/授权阻塞：HP 按 InfraOps runbook 两次 SSH 连接超时，未进行远端安装或配置操作；Mac necto 独立账户尚未实测，无 uv/Python 和真实下载隔离验收未通过；现用 PD 安装和 Necto 配置未修改，P8 实际侧栏需要 owner 明确同意升级现用产品。Safari 27.2 已尝试打开实际 Phase 4A HTML，Apple Events JavaScript 权限未启用，随后窗口不可用，不能确认缩放/全屏；未改 Safari 设置或 HTML，不判兼容性失败。
- 证据：`outputs/phase5-validation/summary.json`、`archives.json`、`build-macos-final.log`、`build-windows-final.log`、`final-runtime.log`、`final-package-selftest.json`、`final-package-selftest/.selftest/`、`package-mcp-smoke.json`、`packaging-tests.log`、`pytest.log`、`environment-blockers.txt`、`safari-observation.log`。两份最终 ZIP 位于 `packaging/{macos,windows}/out/`。未提交、推送、发版；P1–P8 实机剩余验收后交 Claude 最终审查。


### Phase 5 Mac 当前安装覆盖升级实测（2026-12-02）

- Owner 已授权覆盖当前 PD 程序目录，保留 Necto/其他宿主配置与用户文件。使用最终 Mac ZIP（SHA-256 `cd3a8dd68df78d80ad9ac38539bd48537539517ec09381eaa2b2bbe80aa4d9e0`），实际执行 Setup.command 同样的 rsync checksum 覆盖复制、私有权限及原 `.selftest`；为遵守授权范围跳过注册，不冒充完整双击安装。
- 安装后 HTML 引擎 SHA-256 `33e0e3365868a5b4ad2a13d061a237e7356e9d67703b68fe96a0faf6a28509d2`，与包和源码一致；独立 Python 3.12.9 及包内 MCP 依赖实际运行。PowerPoint/Chrome 各 6 页自检通过、零 issues。升级前 112 个 Decks 文件及 4 个宿主配置路径的指纹前后一致。
- Necto 实际发现新版 Server 七工具，短请求创建 `deck-20261202-164542` 并打开真实确认页。首次等待返回 still_waiting=true，未确认；P8 尚未通过，需 owner 亲自确认后生成、检查、导出 both。
- 证据 `outputs/phase5-validation/live-upgrade/{summary.json,before.json,after.json,selftest.json,runtime.log,installed-html.sha256}`。P1/P2/P4/P5/P6/P8/P10 其余实机条件仍未验收。无提交/推送/发布。


### Phase 5 P8 Mac 真实 Necto 侧栏业务验收（2026-12-02）

- 现用引擎覆盖升级后，Necto 真实 MCP 发现 7 工具，创建 `deck-20261202-164542`，owner 在浏览器亲自确认（both、中文、8–10 页、高端品牌、provided-only、无 AI 生图）；状态 confirmed=true、ready_to_generate=true、无 guard errors。按提供的 Necto 仓库 README/CONTEXT/application-mcp 文档编写 10 页内容，不联网。
- v1 实际生成 PPTX 与 HTML，PowerPoint 和 Chrome 各 10/10 页渲染通过，issues=[]、warnings=[]；export 两份文件与检查过的 v1 逐字节一致。HTML 实际标记包含 Hero、Bento、Comparison、Architecture、Flow、Section、32px 正文、全屏居中及修复后的最近容器检查；SVG 有 5 节点、4 连线。确认使用 Phase 4A 引擎而非旧版。
- 导出文件：`~/Documents/Presentation Director/Decks/deck-20261202-164542/final/Necto｜让 AI 走进真实工作.{pptx,html}`；已打开两份文件及两张总览图。MCP 会话已关闭。证据 `outputs/phase5-validation/live-upgrade/p8-necto-e2e.json` 与任务目录 `v1/check-report.json`。
- 原有 112 个 Decks 文件及 Necto 注册配置复核不变。四个宿主配置路径在覆盖升级前后一致；P8 完成后另发现 `.claude.json` 字节变化；本次没有调用宿主注册或修改该文件，未擅自恢复；Claude 用户级 PD 条目未出现。2026-12-02 Claude 核实：Claude Code 自身每 1–2 分钟改写该文件（`~/.claude/backups/` 连续 5 份备份逐键对比，变化仅为 `pluginUsage.*` 使用计数和 `projects.*.last*` 会话统计），顶层及所有项目的 `mcpServers` 均无 presentation-director，因此该变化与 PD 无关。P8 时间窗内的原始内容已不在备份轮转中，无法逐键还原那一次。
- Mac P8 真实业务闭环通过；P8 跨平台整项仍待 HP。P1/P2/P4/P5/P6/P10 未完成的实机验收保持原状态，未提交、推送或发布。


### Phase 5 HP Windows 实机生命周期验收（2026-12-02）

- HP 按 InfraOps runbook 恢复 SSH。实际 Windows 11 上隔离进程级 profile/workspace，未更改已有 Necto 安装或实际宿主配置。新旧 ZIP SHA256 均匹配。实际执行 PowerShell 安装器（`-Quiet`，非 GUI 双击），新包全新安装→卸载、旧包→新包覆盖升级→卸载均 exit 0，测试演示哨兵 SHA256 不变、其他测试注册保留、两个产品目录均移除。初次安装完成后测试脚本诊断命令引号导致 NameError，续跑只核验现状未重装。
- 旧包自检 LibreOffice 26.2.7.3 + Edge，新包安装及升级自检 WPS + Edge，各 6+6 页通过，零 issues；新包另强制现有 LibreOffice 分支实际自检 6+6 页通过。安装后的 HTML 引擎 SHA256 与 Phase 4A 源码一致。Windows PowerPoint 仅回归覆盖，未实机。
- 现有实际 PD 程序目录仍不存在、Necto app 仍存在、默认 Necto 注册文件仍不存在（前后相同）；真实 Necto 自动注册未运行。第三个隔离安装仅供正常 P8 确认门禁业务任务 `deck-20261202-170427`，任务已创建，待 owner 亲自确认。
- 证据 `outputs/phase5-validation/hp/summary.json`、`lifecycle-resume.log`、`e2e-start.log`、`remote-evidence/*check-report.json`、`new-libreoffice-selftest.json`、安装/卸载日志。P3 覆盖升级与 P6 实际 WPS/LibreOffice 验证完成；其他限制见 P 表。无生产代码变更、提交/推送/发版。


### Phase 5 P8 HP 真实业务闭环（2026-12-02）

- 任务 `deck-20261202-170427`，使用 HP 隔离安装的实际引擎。根据 owner 要求在 HP 交互式桌面用其正常 Chrome 打开最终确认页，使用引擎已有 helper 预填未确认的 intake（both、中文 8–10 页、高端品牌 glassmorphism、技术团队、仅提供资料、无 AI 图/logo），owner 亲自点击确认。实际 `status` confirmed=true、ready_to_generate=true、guard_errors=[]；临时确认任务退出 0 并删除。
- 实际 installed CLI generate/check/export：v1 PPTX WPS 8/8、HTML Edge 8/8，passed=true、issues=[]、warnings=[]。导出与检查版本逐字节一致，HTML 包含新版 Hero/Bento/Comparison/Architecture/Flow/Section、5 节点 4 连线 SVG、32px 规则、全屏居中及最近容器溢出检查。两份产物已在 HP 本机交互式 Session 3 发起打开；WPS 实际窗口标题包含成品文件名。Chrome 使用正常已有 profile，启动任务 exit0（未读取用户浏览器其他标签）。
- 测试过程缺陷如实记录：初次 Mac 转发不符合 owner 要求，改 HP 本地打开；隔离环境 LOCALAPPDATA 传给 Chrome 导致新 profile 登录引导，owner 已登录，属于测试脚本问题，不改动/删除该 profile，改为普通 Chrome 打开同一确认页；状态诊断编码错误用 PYTHONUTF8=1 修正；初始内容 schema 拒绝图标 check 与 4 层架构，改合法 shield 和 3 层后 v1 通过，未改生产代码。PPTX 默认关联发起打开未见 Office 进程，直接现有 WPS 可执行文件打开成功，不改关联。
- 证据 `outputs/phase5-validation/hp/p8-artifacts/`（p8-hp-e2e.json、p8-check-report.json、两份最终文件和总览、deck-spec）、`e2e-schema-rejected.log`、`e2e-generate.log`、`hp-final-confirm-open.log`、`hp-final-open.log`、`hp-wps-open.log`。HP 两轮真实卸载此前已 PASS；第三个隔离安装保留供 owner 查看成品，未卸载现用 Necto 或实际用户文件。P8 两平台业务验收 PASS；HP 未走真实 Necto 注册/侧栏，P2 仍待验收。P1/P4/P5 Mac 干净账户和 P10 Safari 仍待。未提交、推送或发版。

### Phase 5 HP owner 最终视觉验收与隔离环境清理（2026-12-02）

- Owner 回复「验收通过」，HP 最终 PPTX 和 HTML 的视觉验收通过。
- 第三个 HP 隔离安装通过实际 uninstall.ps1 正常卸载，exit 0；40 个测试 Decks 文件 SHA-256 前后一致，测试 PD 注册移除、其他测试注册保留，实际 Necto 程序仍在、实际用户 PD 安装路径仍不存在。保留 Chrome 测试 profile（owner 已登录）及所有演示文件，不修改账号或现用 Necto。证据 `outputs/phase5-validation/hp/p8-final-cleanup.json` 和 `p8-final-cleanup.log`。
- P8 owner 视觉验收闭环完成。剩余 P1/P4/P5 Mac 干净账户下载隔离、双击生命周期及 P2 真实注册、P10 Safari 观察项；HP GUI 双击和真实 Necto 注册未测，Windows PowerPoint 仅回归覆盖。无生产代码变更、提交、推送或发版。
