---
name: academic-slides
description: 把科研论文或研究材料组织成结构清晰、证据可追溯、可编辑且符合母版/模板约束的学术演示稿（PPTX）。覆盖页级主张规划与叙事顺序、内容编辑（压缩/扩写/换受众/换语言）、图表与引用还原、演讲备注、逐页证据映射，以及导出渲染校验。适用于组会汇报、开题与中期、答辩、项目评审、基金申请等把同一份材料“翻译”成幻灯片的场景；输入为论文/材料与（可选）PPTX 模板或待编辑起始稿。
---

# 学术 PPT 生成与编辑（academic-slides）

把一篇论文或一组研究材料做成“能讲、能核、能改、能导出”的学术演示稿。核心价值不是把段落复制进文本框，而是完成**取舍与重排**：哪些结果值得单独占一页、方法压到几条、图 3 和图 4 谁先出现、一页放几个要点听众才跟得上；同时保证每个数字、每张图、每条引用都能回溯到原文，且导出后不塌版、不丢字、不裁图。

## 1. 适用范围与边界

**使用**：给出论文/研究材料 + 汇报任务（受众、时长、页数约束），需要生成或编辑一版可打开的学术 PPTX，并要求每页内容可回溯到原文。

**不使用**：论文精读与文献综述、科研绘图的数据可视化算法本身、学术写作的文字润色、PPT 软件本身的开发。以上场景本 Skill 不替代，仅引用其结果。

**不编造**：缺图、缺数据、缺字体、缺模板槽位都如实标注，绝不生成占位曲线、虚构数字或按印象取整。

## 2. 输入（执行时从 `/input` 读取）

执行环境固定提供：

- `/input/case.json`：案例输入。含 `case_id`、任务要求、材料与工件路径（论文 PDF、数据表、图件、PPTX 模板/母版、待编辑起始稿）、受众/时长/页数等约束，以及**输出契约（output_contract）**。
- `/input/task.md`：本题固定任务书。
- `/input/` 下的材料文件：论文 PDF、图/表、数据表、PPTX 模板或起始 deck。

**输出契约字段名以 `case.json` 为准**。先读它；若某字段名与本文第 8 节的规范 schema 不一致，按 `case.json` 的命名输出。若 `case.json` 未给出契约，使用第 8 节 schema。

## 3. 可用的预装工具

`environment/resources.yaml` 与运行时提供（按需调用，不要臆造工具名）：

- `pdf-text-tool` / `pdftotext`：抽取 PDF 正文、图注、表格文字。
- `pdf-render-tool`：把 PDF 页面渲染成图片，用于核对原图/原表。
- `ocr-tool`：对扫描页或位图图件做 OCR。
- `office-renderer` / LibreOffice：把 `.pptx` 导出为 PDF/PNG 预览。
- `font-discovery`：列出可用字体，检查字体缺失。
- `scientific-python`：Python（python-pptx、pandas、Pillow 等），用于生成/校验 PPTX。
- `latex-compiler`：如模板要求公式，用 LaTeX 渲染公式图。
- `browser-automation`：如需打开网页模板时使用。

优先用 `scripts/build_deck.py`（见第 9 节）生成与校验 PPTX；它只是工具，最终内容仍由你按本 Skill 的质量规则决定。

## 4. 工作流程（按顺序执行，每步产物留档）

### 4.1 读输入、锁定约束

1. 读 `/input/case.json`，提取：`case_id`、任务要求、`output_contract`（逐字段记下）、材料路径、模板/起始稿路径、受众、时长、页数上下限、语言要求。
2. 列出所有材料文件并核对真实存在；**不要凭文件名猜内容**，实际打开 PDF/表/图确认。
3. 明确必选页（研究问题、方法、主要结果、结论/局限）与可选页（背景、相关工作、致谢、参考文献）。

### 4.2 提取研究主线（带证据锚点）

从材料提取四类内容，每个事实绑定**证据锚点** `{章节/段落位置, 图/表编号, 原文逐字引文, 数据来源}`：

1. 研究问题与假设。
2. 方法：关键设计、实验/模型、评估指标（压成 3–5 条）。
3. 主要结果：关键数字、指标、图/表编号；**数字逐字抄录，不四舍五入、不换单位**。
4. 结论与局限：作者自己声明的局限优先，推断的局限要标“推断”。

产出物：`evidence_notes.md`（或内存等价），每行一个事实+锚点。这是后续所有页面的“事实源”。

### 4.3 页级规划（deck plan）

1. 按受众/时长定页数：一般 1 页/60–90 秒讲演；页数超限就合并、降级次要内容到备注或附录。
2. 给每页指定：**叙事角色**（title / question / background / methods / results / discussion / limitations / conclusion / references）、**一句话主张**、要放的**图/表编号**、**要点 ≤4–5 条**。
3. 图与图的顺序按**叙事逻辑**，不按原文编号：先讲清“为什么做”，再“怎么做”，再“发现了什么”。
4. 产出物：`deck_plan.json`（第 9 节的 schema），逐页可被校验。

### 4.4 生成或编辑可编辑演示文件

- **有模板/母版**：严格沿用母版版式、占位符、字号层级、配色、页脚、页码。只填占位符内容，**不新建版式、不覆盖母版**。改动只发生在给定页。
- **有待编辑起始稿**：只改任务要求的页/内容，其余页与母版原样保留；改动前后记录 diff。
- **无模板**：用 `scripts/build_deck.py` 按学术风（16:9、标题/正文层级、页脚、页码）新建。
- 每页关键数字、图注、图内标注、引用编号必须与原文一致；图注用原文图注，不改写含义。

### 4.5 写演讲备注（speaker notes）

每页备注写：**这一页讲什么、为什么这样讲、关键数字、到下一页的过渡语**。备注是讲稿，不是段落复制；不确定的口头补充标“建议口头说明”。

### 4.6 逐页证据映射

对每页生成证据映射：`{page, 叙事角色, 主张, 来源(章节/图/表/段落), 原文引文, 是否改写(paraphrased)}`。改写措辞时保留原意与数值，`paraphrased=true`；直接引用时 `false`。引用必须准确，未改写事实。

### 4.7 渲染与校验

1. 用 `office-renderer` 导出 PDF，再逐页渲染 PNG（或关键页 PNG）。
2. 逐页检查：文字是否溢出边界、图片是否被裁、字体是否被替换、页码/页脚/母版是否完好、公式/单位是否正常。
3. 记录：模板/母版信息、字体检查结果、溢出/裁切问题清单、导出命令与版本。

### 4.8 写 result.json

按 `output_contract` 字段写 `/app/output/result.json`，含 `case_id`。至少覆盖：

- 输入标识：`case_id`。
- 运行状态：`status`（`success` / `partial` / `failed`）与 `status_message`（诚实说明）。
- 主结果：可编辑演示文件路径、预览文件路径、页计划。
- 证据映射：逐页来源与原文引文。
- 渲染与版本记录：源文件、导出件、字体/模板检查、变更记录。
- 来源清单 `sources` 与不确定性 `uncertainty`。

**status 诚实**：有缺口就写 `partial` 并指明缺口与原因；失败写 `failed` 并说明，保留已完成的中间产物。

## 5. 硬性质量规则（不可违背）

1. 不编造数字、图表、数据；不确定就标“未提供 / 未知”，不补造。
2. 数字逐字从原文抄录：不改值、不取整、不换单位、不加位。
3. 图注、图内标注、引用编号与原文一致；不凭空生成曲线代替原图。
4. 术语、符号、变量、单位与原文一致，不擅自“统一”或“规范”。
5. 改写只改措辞，保留原意与数值；原文引文用引号并标位置。
6. 母版/模板约束优先于个人美观偏好；改动一页不得改坏其余页或母版。

## 6. 异常处理（识别 → 处置 → 留档）

| 异常 | 处置 |
|---|---|
| 论文缺图 | 不占位生成曲线；该页标“原文无图”，必要时建议口头说明 |
| 图片为位图、无法取数 | 直接引用原图并注明来源页/图号；不重绘、不估计数值 |
| 模板槽位不足 | 复用现有版式而非新建；仍不足则在备注说明并记录 |
| 字体缺失 | 用模板自带字体或系统等价字体；导出后检查替换并记录 |
| 页数超限 | 合并要点、把次要结果降到备注/附录；重排后复查页序 |
| 文字溢出边界 | 缩短要点、降到层级允许的字号；仍溢出则拆页 |
| 导出失败/渲染异常 | 记录错误与命令、保留源 `.pptx` 与已得预览，输出 `partial` |

所有异常都写入 `uncertainty` 或 `change_records`，不静默吞掉。

## 7. 版本与可复核

- 每轮修改记录：`{step, 改了哪页, 改了什么, 为什么}`，写入变更记录。
- 保留源文件（`.pptx`）、导出件（`.pdf`/`.png`）、`deck_plan.json`、`evidence_notes`、运行日志，供他人独立复核并复跑。
- 明确“交付版”是哪一份文件；历史版本不删除、可回退。

## 8. 规范输出 schema（`case.json` 未给契约时使用）

`result.json` 规范结构（字段名即输出字段；与 `output_contract` 冲突时以契约为准）：

```json
{
  "case_id": "string",
  "status": "success | partial | failed",
  "status_message": "string",
  "audience": "string | null",
  "time_budget_minutes": "number | null",
  "slide_count": "number",
  "presentation": {
    "editable_file": "outputs/deck.pptx",
    "preview_pdf": "outputs/deck.pdf",
    "preview_images": ["outputs/slide_01.png"],
    "template_used": "string | null",
    "master_notes": "string"
  },
  "pages": [
    {
      "page": 1,
      "narrative_role": "title | question | background | methods | results | discussion | limitations | conclusion | references",
      "claim": "string",
      "key_points": ["string"],
      "figures": ["Fig. 2"],
      "tables": ["Table 1"],
      "speaker_note": "string"
    }
  ],
  "evidence_map": [
    {
      "page": 1,
      "claim": "string",
      "sources": [
        { "section": "string", "figure": "string | null", "table": "string | null", "quote": "string", "paraphrased": false }
      ]
    }
  ],
  "rendering_and_version": {
    "source_files": ["outputs/deck.pptx"],
    "export_files": ["outputs/deck.pdf"],
    "font_checks": {},
    "template_checks": {},
    "overflow_issues": [],
    "change_records": [{ "step": 1, "change": "string", "reason": "string" }]
  },
  "sources": ["string"],
  "uncertainty": ["string"]
}
```

`deck_plan.json` 与 `result.json.pages` 同构；`evidence_map` 可并入 `result.json` 或独立为 `outputs/evidence_map.json`。

## 9. 最小调用示例（示例，非正式案例结果）

输入 `/input/case.json` 示例（节选，标明为示例）：

```json
{
  "case_id": "example-case-000",
  "audience": "组会同行",
  "time_budget_minutes": 12,
  "slide_count_max": 8,
  "materials": { "paper": "/input/paper.pdf", "template": "/input/template.pptx" }
}
```

执行后 `/app/output/result.json` 示例（节选，标明为示例）：

```json
{
  "case_id": "example-case-000",
  "status": "success",
  "slide_count": 8,
  "presentation": { "editable_file": "outputs/deck.pptx", "preview_pdf": "outputs/deck.pdf" },
  "pages": [{ "page": 2, "narrative_role": "question", "claim": "示例主张", "speaker_note": "示例备注" }]
}
```

**辅助脚本**：`scripts/build_deck.py` 接受 `deck_plan.json` + 可选 `template.pptx`，产出 `deck.pptx` 并做溢出估算与渲染（依赖 `python-pptx`、`libreoffice`）。用法见脚本顶部 docstring。

## 10. 自查清单（提交前逐项过）

- [ ] 已读 `case.json` 的 `output_contract` 并按其字段输出。
- [ ] 每个数字/图注/引用编号都能在原文定位到，无编造、无取整。
- [ ] 每页有叙事角色与一句话主张；要点 ≤4–5 条；页序按叙事逻辑。
- [ ] 每页有演讲备注；每页有证据映射。
- [ ] 生成的是可编辑 `.pptx`，非截图或图片拼版。
- [ ] 已导出 PDF/PNG 预览并逐页检查溢出/裁切/字体/母版。
- [ ] `result.json` 字段齐全，`case_id`、`status`、来源、不确定性、变更记录都已填。
- [ ] 源文件、导出件、计划、证据、日志齐备，他人可复核复跑。
