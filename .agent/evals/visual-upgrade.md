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
| E7 | 必须修复项会阻止导出；设计警告以结构化形式返回且不阻止导出 | 单元测试 | 待做 |
| E8 | Necto 侧边栏用同一句请求、相同确认设置，通过自然语言跑完全流程 | 实测记录 + owner 审阅 v1 与新版的对比 | 待做 |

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

## 不通过即停
- 新版式或新视觉合同导致旧内容文件生成失败。
- 任意渲染器出现必须修复类问题，而检查报告为通过。
