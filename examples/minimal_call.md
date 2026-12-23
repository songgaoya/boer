# 最小调用示例（示例，非正式案例结果）

> 本节内容**均为示意示例**，用于说明接口与完整使用流程，不冒充任何正式案例结果。正式案例由平台提供。

## 输入 `/input/case.json`（节选）

```json
{
  "case_id": "example-case-000",
  "audience": "组会同行",
  "time_budget_minutes": 12,
  "slide_count_max": 8,
  "materials": {
    "paper": "/input/paper.pdf",
    "template": "/input/template.pptx"
  }
}
```

## 流程

1. 读 `case.json` → 记下 `output_contract`（示例未给出，故用规范 schema）。
2. `pdf-text-tool` 抽取 `/input/paper.pdf` 正文与图注，形成 `evidence_notes`。
3. 按 12 分钟/8 页约束产出 `deck_plan.json`（每页叙事角色、主张、要点、图/表、备注）。
4. `python scripts/build_deck.py --plan deck_plan.json --template /input/template.pptx --out /app/output/deck.pptx --render --render-dir /app/output`。
5. `office-renderer` 导出 PDF/PNG，逐页检查溢出/裁切/字体/母版。
6. 写 `/app/output/result.json`。

## 输出 `/app/output/result.json`（节选示例）

```json
{
  "case_id": "example-case-000",
  "status": "success",
  "status_message": "示例：8 页演示稿已生成并通过导出校验。",
  "audience": "组会同行",
  "time_budget_minutes": 12,
  "slide_count": 8,
  "presentation": {
    "editable_file": "outputs/deck.pptx",
    "preview_pdf": "outputs/deck.pdf",
    "preview_images": ["outputs/slide_01.png"]
  },
  "pages": [
    {
      "page": 2,
      "narrative_role": "question",
      "claim": "示例主张：研究回答的问题。",
      "key_points": ["要点一", "要点二"],
      "figures": [],
      "tables": [],
      "speaker_note": "示例备注：先用一句话点出问题，再过渡到方法页。"
    }
  ],
  "evidence_map": [
    {
      "page": 2,
      "claim": "示例主张",
      "sources": [
        { "section": "Introduction", "figure": null, "table": null, "quote": "示例原文引文", "paraphrased": true }
      ]
    }
  ],
  "rendering_and_version": {
    "source_files": ["outputs/deck.pptx"],
    "export_files": ["outputs/deck.pdf"],
    "font_checks": {},
    "template_checks": {},
    "overflow_issues": [],
    "change_records": [{ "step": 1, "change": "示例：合并结果页", "reason": "页数超限" }]
  },
  "sources": ["/input/paper.pdf", "/input/template.pptx"],
  "uncertainty": ["示例：原文 Fig. 3 为位图，未取数，仅引用原图。"]
}
```
