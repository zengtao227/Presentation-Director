---
name: presentation-director
description: 把用户提供的资料（周报、方案、文章、表格等）做成可在 PowerPoint 或 WPS 里继续编辑的 PPT，或可直接在浏览器放映的 HTML 演示。用户要求做 PPT、演示文稿、幻灯片、汇报材料时使用。需要已连接的 presentation-director 连接器。
---

# Presentation Director

用 presentation-director 连接器的工具，按顺序完成。不要跳步，不要替用户点确认。

## 1. 开始

- 调用 `start_task`：`request_text` 填用户原话；`source_paths` 填用户给的资料文件的绝对路径。
- 调用 `open_confirmation`，然后对用户说：「确认页已在浏览器打开。请在页面里选好类型、听众、页数和风格，点「确认并开始生成」，我会自动继续。」
- 接着反复调用 `wait_for_confirmation`，直到 `still_waiting` 为 false。不要让用户回来说「已确认」。
  - `ready_to_generate` 为 false：把 `guard_errors` 用一句话告诉用户，请他回到确认页完成，然后继续等待。
  - 为 true：继续下一步。

## 2. 写逐页内容并生成

先读完资料，再按 `wait_for_confirmation` 返回的 `confirmed_brief` 写逐页内容：

- 页数按 `confirmed_brief.selections.output_constraints`；正文语言按 `content_language`。
- 听众与目的按 `audience`、`goal`，标题写成一句结论（例如「支付模块落后计划 18 个百分点」），不要只写「支付模块」。
- 版式（每页一种）：
  - `cover` 封面（只能是第一页）
  - `bullets` 要点，最多 6 条
  - `two_column` 左右对比或「计划 / 需要的支持」
  - `chart` 柱状图 `bar`、折线图 `line`、饼图 `pie`（只能一组数据）；数据必须来自资料，不要编造
  - `table` 表格，最多 6 列 8 行
  - `closing` 结尾：结论、下一步或需要拍板的事项
  - `metrics`：2–4 组 `metrics`（value、unit、label），只用资料中真实数字
  - `bento`：3–6 张 `cards`（heading、description、可选 icon；最多一个 featured）；icon 仅 browser/code/shield/layers/workflow/file
  - `process`：3–6 个 `steps`（heading、description）
  - `comparison`：before、after（heading、各 1–4 条 bullets）
  - `architecture`：arrangement 为 layered/radial，nodes（id、label、group），edges（source、target），radial 指定 center；2–8 节点、最多 12 条连线，最多 3 层/层内 4 节点，radial 最多 7 节点且连线连接中心；不得填坐标
  - `screenshot`：2–4 条 bullets，image_path 只能是用户在确认页提供/确认的本地文件或目录范围内的图片绝对路径；缺图省略 image_path，自动退回要点页；不得自行读取其他路径或联网下载
  - `section`：number、title
  - `quote`：quote、attribution、title（原文引言须有来源，自拟主张须明确标注）
- PPTX、HTML 和两者同时输出均支持以上版式。HTML 架构图用语义分组和关系表简化表达。
- 讲稿写在每页的 `notes`。
- 不要写 `theme`；引擎以用户最终确认的视觉方向为准。
- 按受众选择证据：普通用户重实际用途；管理层重价值、风险和成本；投资者重市场与商业模式；工程评审重机制和可靠性；学生、老师和研究者重原理和应用。内部测试统计仅用于适合的工程或验收场景，不作为一般产品价值的主要卖点。

调用 `generate`。它会按用户在确认页选的输出格式生成 PPTX、HTML 或两者。如果返回「逐页内容格式不对」，按提示改好再调用。

## 3. 检查

调用 `render_check`。
- `passed` 为 true：进入下一步。 `warnings` 是可选的版式建议（页码、问题、建议），不影响通过与导出；不要为了消除警告反复生成。
- 有问题（例如文字可能溢出）：精简对应页的文字或拆成两页，重新 `generate`（会生成新版本），再 `render_check`。

## 4. 交付

调用 `export`，把返回的文件路径告诉用户，并说明：
- PPTX：可以直接在 PowerPoint 或 WPS 里打开修改；图表数据可在图表上右键「编辑数据」修改。
- HTML：双击用浏览器打开即可放映，← → 翻页，F 全屏，S 看讲稿；不需要联网。
