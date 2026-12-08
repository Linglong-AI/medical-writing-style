# 医药写作参考指南总索引（兼容入口）

本目录已按“渐进式按需加载”拆分为 4 个专题文件，避免单文件过长导致规则遗漏。请根据当前任务加载对应文件：

| 文件 | 核心内容 | 何时加载 |
| --- | --- | --- |
| [evidence-and-regulatory.md](evidence-and-regulatory.md) | 疗效/安全性/获益风险/亚组/探索性口径、**分寸词梯队与 PPT 标题/页尾三层分工**、“显著”严格管控、研究设计（RCT/单臂/非劣效/期中分析/RWE/MAIC/早期/围手术期）、**四类观点精度与缺项三分法**、FDA/CDE/指南口径、注册状态与合规红线、中英文骨架模板、排版与符号规范 | 涉及临床数据、统计量、研究设计、竞品证据格局、PPT 标题/页尾、监管或指南内容时必读 |
| [chinese-style-rules.md](chinese-style-rules.md) | 三模式分流规则（直接生成 / AI 初稿润色 / 人工草稿润色）、**反防御性表达**、宏观防 AI 结构规则、AI 初稿越界核查、Edit Depth、Roughness By Context、六条硬规则、模式库 1–12（含过度压缩与 AI 自造词/翻译腔）、误分类护栏、**三选一与外部润色复核四分法**、交付前检查 | 所有中文任务必读 |
| [lexicon-jargon.md](lexicon-jargon.md) | 禁用公式速查表（对应模式 1–12）、5 大类竞争口吻与行话替换表、AI 自造词/双字硬缩略/英文直译腔对照表、通用缩写白名单、合法术语防误伤白名单 | 起草终检与润色逐句排查时必读 |
| [examples.md](examples.md) | 正反改写示例（带已知背景说明，防止编造）、No-Rewrite 示例、直接生成示例、AI 初稿润色示例、完整流水线示例 | 拿不准修改幅度、边界或需要对照示范时按需加载 |

## 快速路由

- **直接生成长报告 / 化合物分析 / PPT 文案**：`evidence-and-regulatory.md` + `chinese-style-rules.md` + `lexicon-jargon.md`
- **润色已生成的 AI 文本**：`chinese-style-rules.md` + `lexicon-jargon.md`（若含临床数据或监管内容，同时加载 `evidence-and-regulatory.md`）
- **润色人工内部更新 / 研究中心邮件 / 会议纪要**：`chinese-style-rules.md`（按需查 `lexicon-jargon.md` 与 `examples.md`）
- **自动化初筛（长文推荐）**：先运行 `python3 scripts/lint_medical_cn.py <文件路径>` 定位高风险词句与排版混用，再结合语境人工/模型裁决。

## 优先级栈速查

规则冲突时按以下顺序裁决：

1. **证据准确性**：事实、数字、终点、人群、日期、引用、不确定性。不可妥协。
2. **监管与指南术语**：FDA、NMPA/CDE、NCCN、CSCO 的固定措辞。不可替换。
3. **统计精确性**：效应量、CI、p 值、多重性控制、数据成熟度表述。不可弱化。
4. **写作质量底线**：六条硬规则（见 `chinese-style-rules.md`）。1–3 锁定后无条件执行。
5. **风格自然化**：句子节奏、篇幅分布、按模式与语境决定的保留策略。最后执行。
