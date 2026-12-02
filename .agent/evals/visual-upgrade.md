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
