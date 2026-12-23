# 学术 PPT 生成与编辑 Skill — 提交说明

本目录为 Playground 题目 `ppt-6ad93034`「学术 PPT 生成与编辑」（Academic Presentation Generation and Editing）的交付物。

## 交付内容

| 文件 | 说明 |
|-|-|
| `SKILL.md` | Skill 本体：适用范围、8 步工作流、硬性质量规则、异常处理表、规范 result.json schema、最小调用示例与自查清单 |
| `SUBMISSION.md` | 好任务 / 好作品 / 好效果 |
| `scripts/build_deck.py` | python-pptx 从 deck_plan.json + 可选模板生成 .pptx、写演讲备注、溢出估算、LibreOffice 渲染 |
| `schema/output_schema.md` | result.json / deck_plan.json / evidence_map 字段定义与诚实填充规则 |
| `examples/minimal_call.md` | 最小调用示例（已标明为示例） |
| `trace.jsonl` | 提交轨迹（方案设计与产出过程） |
| `GITHUB_URL.txt` | 作品公开仓库链接 |

## 核心方法

聚焦「页级主张规划与叙事顺序 + 逐页证据映射 + 母版约束与导出渲染校验」：从论文/材料提取研究主线（每事实绑定证据锚点），规划每页叙事角色与主张，严格沿用母版生成/编辑可编辑 PPTX，写演讲备注，产出逐页证据映射，导出 PDF/PNG 并逐页校验溢出/裁切/字体，最终写 result.json（含 output_contract 字段与 case_id，诚实标注状态、来源、不确定性与变更记录）。

## 提交状态

- challenge_id: `ppt-6ad93034`
- 查询: `playground status --attempt-id <attempt-id> --bundle`
