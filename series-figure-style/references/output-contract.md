# 输出契约与交付物

本文件说明交付物的目录结构、`result.json` 写法与复用方法。字段名若与 case.json 的 `output_contract` 冲突，以契约为准。

## 1. 交付物目录（/app/output）

```
/app/output/
├── figures/
│   ├── <figure_id>.svg      # 可编辑矢量（首选）
│   └── <figure_id>.png      # PNG 预览
├── style.json               # 冻结的风格配置（机器可读）
├── asset-map.json           # 素材对应关系（机器可读）
├── captions.md              # 各图说明与复用方法
└── result.json              # 结果元数据（case_id + output_contract 全部字段）
```

- SVG 是可编辑交付格式（评审可打开并二次编辑）；PNG 是预览。
- 目录名若与 `output_contract` 规定不同，以 case.json 为准。

## 2. result.json 通用结构

```json
{
  "case_id": "<case.json 的 case_id>",
  "status": "success | partial",
  "figures": [
    { "id": "fig_1", "svg": "figures/fig_1.svg", "png": "figures/fig_1.png",
      "source_assets": ["asset_membrane", "asset_receptor"],
      "generation": "vector-assembly | imagegen | hybrid" }
  ],
  "style_config": "style.json",
  "asset_map": "asset-map.json",
  "evidence": {
    "style_source": "<参考图路径或文字规则>",
    "per_figure": {
      "fig_1": { "objects_used": ["asset_membrane"], "preserved": ["label=受体二聚化"], "checks": ["颜色=#A6C8E0", "数量=3"] }
    }
  },
  "notes": ["未保留项 / 缺失素材 / 需人工确认项"]
}
```

- `case_id` 必填；`output_contract` 要求的所有字段必填，不得遗漏，不得编造数值。
- `evidence` 定位到"文件/对象/素材"，只写真实做过的检查。
- `status` 用 `partial` 表达有缺失/失败，不掩盖。

## 3. 复用方法（给后续使用者的说明）

新增或替换一张图时：

1. 读 `/app/output/style.json`（配色/字体/描边）。
2. 读 `/app/output/asset-map.json`（对象 → 素材对应）。
3. 沿用「风格块」（style-block.md 原文）。
4. 只写新图 CONTENT（对象、数量、文字、结构、朝向）。
5. 生成后按核查清单核对，更新 asset-map.json 中新增的对象-素材对应。

## 4. 合规约束

- 提交包只收文本类文件（.md/.txt/.json/.yaml/.toml/.csv/.tex/.py/.sh/.js/.html/.css/.svg/LICENSE）；不含 pdf/docx/pptx/png 等。
- 不写入账号、密码、令牌或 API Key。
- 运行中生成的图像/PDF 等产物不受文本限制，但提交的 Skill 包本身必须为文本。
