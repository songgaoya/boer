# 字段对齐记录模板（field_mapping）

每个数据文件的每个字段产出一条记录，供他人核对「原始列名 → 规范名 → 类型 → 单位 → 取值」的映射是否合理。

| 字段 | 含义 | 示例 |
|-|-|-|
| `column` | 原始列名（原样保留） | `dose (mg/L)` |
| `normalized` | 规范化名（小写、空白换下划线） | `dose_(mg/l)` |
| `kind` | 推断类型：numeric / categorical / id / constant | `numeric` |
| `unit` | 单位；数据字典优先、列名线索兜底；识别不出记 `null` | `mg/L` |
| `non_null` | 非空值数 | `1030` |
| `missing` | 缺失数 | `0` |
| `nunique` | 唯一值数 | `98` |
| `dtype` | pandas 类型 | `float64` |
| `sample_values` | 前 3 个非空示例值 | `["4.56","3.83","6.74"]` |

## 核对要点

1. **类型是否误判**：整数编码的分类列（如 `class=1/2/3`）应识别为 categorical，不是 numeric；带单位的字符串列应先清洗再解析，不直接当数值。
2. **单位是否识别**：单位是数据字典的权威；字典缺失时才用列名括号/关键词线索；两者都无则 `null`，最终解释写 `unit_unknown`，不臆断。
3. **ID 列**：名称像 id 且取值唯一、无缺失才归为 id（不计入统计）；有重复的“伪主键”如实记为 numeric/categorical 并在 anomalies 说明。
4. **常量列**：唯一值 ≤1 记为 constant，说明该列无变异，不用于方差类检验。

映射表由 `scripts/analyze.py` 自动生成，写入 `result.json` 的 `field_mapping` 字段；本模板用于人工复核口径。
