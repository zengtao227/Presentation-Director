# Eval：视觉品质升级

方案：`docs/design/2026-12-01-visual-upgrade-plan.md`
基线：任务 `deck-20261201-143018` 的 v1（deck-spec 与 PowerPoint 渲染总览图）；v1 的 deck-spec 复制为固定回归样例。

## 验收条件

| # | 条件 | 验证方式 | 状态 |
|---|---|---|---|
| E1 | 旧的逐页内容文件仍能生成；已有测试全部通过 | `.venv/bin/python -m pytest -o addopts="" -q` | PASS（Phase 1，167/167） |
| E2 | 同一内容、4 个不同视觉方向的生成结果在配色、字体、形状、构图上明显不同 | 生成 4 份并拼成总览图，owner 审阅 | Phase 1 验收通过；内容页构图差异待 Phase 2 补齐 |
| E3 | Necto 样例没有「上半页有内容、下半页空白」的页面（封面、章节页、引言页除外） | 版面占比检查 + owner 审阅总览图 | PASS（Phase 1，Claude 复审与 owner 人工确认） |
| E4 | 8 种新版式只接受语义输入；架构图用原生形状和连接线，在 PowerPoint 里可以编辑 | 单元测试 + 在 PowerPoint 中实际编辑 | 待做 |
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

## 不通过即停
- 新版式或新视觉合同导致旧内容文件生成失败。
- 任意渲染器出现必须修复类问题，而检查报告为通过。
