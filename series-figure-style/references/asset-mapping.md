# 素材对应关系（Asset Mapping）规则

素材对应关系是"每个对象在哪张图、用哪个素材、用几个"的显式登记表，也是新增/替换图时的复用依据。它必须机器可读、可继续复用。

## 1. 素材盘点

从 case.json 的素材清单中，逐条记录：

| 字段 | 含义 |
|-|-|
| `asset_id` | 素材唯一标识 |
| `path` | 素材文件路径（`/input/...`） |
| `type` | vector(SVG)/raster(PNG) 等 |
| `depicts` | 该素材描绘的对象/图标 |
| `default_color` | 默认颜色/描边 |
| `usage_note` | 使用限制或建议 |

用 read 读 SVG 源码确认可改色的 `fill`/`stroke`；用 read_image 查看位图素材内容，确认描绘对象与素材一一对应。

## 2. 映射结构

`/app/work/asset-map.json`（交付时复制到 `/app/output/asset-map.json`）：

```json
{
  "schema": "asset-map/v1",
  "assets": { "asset_id": { "path": "...", "type": "svg", "depicts": "...", "color": "#..." } },
  "figures": {
    "figure_id": {
      "objects": [
        { "object_id": "...", "asset_id": "...", "count": 1, "stage": "...", "color": "#..." }
      ]
    }
  }
}
```

## 3. 映射规则

- **一对象一素材**：每个必含对象必须落到一个给定素材；对象数量与输入一致。
- **可复用**：同一素材可出现在多张图；`figures` 里分别登记，不因此改变素材定义。
- **位置/阶段**：写清对象在图中的位置或阶段（`stage`），便于新图查表取用。
- **颜色与风格一致**：`color` 必须等于 style.json 中该语义色的值；不得在 asset-map 里另起一套颜色。
- **不得凭空造素材**：若输入未提供某对象素材，标记缺失并在 result.json 标注，不得用近似图替代。

## 4. 复用方法（新增/替换图）

新增或替换一张图时：

1. 读 `/app/output/style.json` 取配色/字体/描边。
2. 读 `/app/output/asset-map.json`，查该图需要的对象对应哪个素材。
3. 沿用「风格块」，只写新图的 CONTENT（对象、数量、文字、结构、朝向）。
4. 生成后按核查清单逐项核对，再更新 asset-map.json（若新增了对象-素材对应）。

这套"配置 + 映射 + 风格块"就是可继续复用的素材与样式体系。
