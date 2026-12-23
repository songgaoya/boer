# 输出契约与数据 Schema（规范参考）

> 本文件是**规范 schema**。执行时先读 `/input/case.json` 的 `output_contract`；若契约字段名与本文件不一致，以契约为准，本文件作为字段含义与取值说明的参考。

## 1. 文件布局（`/app/output`）

```text
/app/output/
├── result.json            # 结构化结果（必交，含 output_contract 全部字段 + case_id）
├── deck.pptx              # 可编辑演示文件（必交）
├── deck.pdf               # 渲染预览（必交）
├── slide_01.png ...       # 逐页或关键页 PNG 预览（必交，便于肉眼复核）
├── deck_plan.json         # 页级规划（推荐，与 result.json.pages 同构）
├── evidence_map.json      # 页级证据映射（推荐，可并入 result.json）
└── run.log                # 运行日志与变更记录（推荐）
```

二进制工件（`.pptx`/`.pdf`/`.png`）是运行时产物，独立于 result.json 的 JSON 合法性保留。

## 2. `result.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `case_id` | string | 是 | 案例输入标识，取自 `/input/case.json` |
| `status` | string | 是 | `success` / `partial` / `failed`，诚实标注 |
| `status_message` | string | 是 | 一句话说明完成度与缺口 |
| `audience` | string\|null | 否 | 汇报受众 |
| `time_budget_minutes` | number\|null | 否 | 讲演时长 |
| `slide_count` | number | 是 | 最终页数 |
| `presentation` | object | 是 | 见 2.1 |
| `pages` | array | 是 | 页级结构，见 2.2 |
| `evidence_map` | array | 是 | 页级证据映射，见 2.3 |
| `rendering_and_version` | object | 是 | 渲染与版本记录，见 2.4 |
| `sources` | array<string> | 是 | 使用的材料/来源文件路径 |
| `uncertainty` | array<string> | 是 | 具体不确定项（不能为空也要写“无”） |

### 2.1 `presentation`

| 字段 | 类型 | 说明 |
|---|---|---|
| `editable_file` | string | 可编辑 `.pptx` 相对路径 |
| `preview_pdf` | string | 渲染 `.pdf` 相对路径 |
| `preview_images` | array<string> | PNG 预览相对路径 |
| `template_used` | string\|null | 所用模板/母版路径，无则 null |
| `master_notes` | string | 版式/母版/字号层级说明 |

### 2.2 `pages[]`

| 字段 | 类型 | 说明 |
|---|---|---|
| `page` | number | 页码（1 起） |
| `narrative_role` | string | `title/question/background/methods/results/discussion/limitations/conclusion/references` |
| `claim` | string | 本页一句话主张 |
| `key_points` | array<string> | 要点，≤4–5 条 |
| `figures` | array<string> | 引用的图编号（如 `Fig. 2`） |
| `tables` | array<string> | 引用的表编号（如 `Table 1`） |
| `speaker_note` | string | 演讲备注摘要 |

### 2.3 `evidence_map[]`

| 字段 | 类型 | 说明 |
|---|---|---|
| `page` | number | 对应页码 |
| `claim` | string | 被证据支撑的主张 |
| `sources[]` | array | 来源锚点 |
| `sources[].section` | string | 章节/段落定位 |
| `sources[].figure` | string\|null | 图编号 |
| `sources[].table` | string\|null | 表编号 |
| `sources[].quote` | string | 原文逐字引文 |
| `sources[].paraphrased` | boolean | 是否改写（false=直接引用） |

### 2.4 `rendering_and_version`

| 字段 | 类型 | 说明 |
|---|---|---|
| `source_files` | array<string> | 源文件 |
| `export_files` | array<string> | 导出件 |
| `font_checks` | object | 字体检查结果（缺失/替换清单） |
| `template_checks` | object | 母版/模板一致性检查 |
| `overflow_issues` | array | 溢出/裁切问题 |
| `change_records[]` | array | `{step, change, reason}` 变更记录 |

## 3. `deck_plan.json`

与 `result.json.pages` 同构；额外含 `title`（总标题）。它是生成前的“蓝图”，保留它以便复核取舍与重排的依据。

## 4. 字段填充的诚实规则

- `status=partial`：存在缺口（如原文缺图、模板槽位不足、某页导出失败）时必须用，并在 `status_message`/`uncertainty` 写明缺口与原因。
- `quote` 必须是原文逐字内容；拿不准就留空并标“原文未提供该引文”。
- 数值只从原文/数据表抄录；无来源的数值不得出现在 `key_points`、`claim`、`quote` 中。
