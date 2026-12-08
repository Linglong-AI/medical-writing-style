# medical-writing-style

面向中文医药写作与审核的通用 Agent Skill（适用于 Claude Code、Codex、GitHub Copilot 及其他支持 `SKILL.md` 的 AI 助手）。

适用于肿瘤及通用医药领域的化合物深度报告、证据锚定幻灯、临床开发进展、监管沟通、指南摘要、获益风险评估、研究中心邮件和科学改写等场景。目标不是把文本写得更花或更短，而是让表达做到：**证据为中心、边界清楚、语言自然、读者不用猜、无竞争行话、无 AI 自造词**。

## 核心应用场景

本 skill 显式区分 3 条工作路径（重点覆盖前两类高频 AI 工作流，同时保留对人工草稿的保护）：

1. **直接生成（模式 A — Drafting）**：直接向 Agent 提供主题、要点、PDF/摘要或多源素材，按本规范从零起草报告、文案或幻灯文字。内置宏观防 AI 结构规则（首句落结论、不每节加总结帽、不复述表格、控加粗列表瀑布流、缺信息标 `[待核实]`、多源冲突显式列出）。
2. **AI 初稿润色（模式 B — AI-Draft Polish）**：润色已由 AI 生成的文本。全局关闭“保留作者口语/风格”保护，清理注水重复、等长句和“总-分-总”模板，逐句替换 5 类竞争口吻与行话、AI 自造词和英文直译腔，并标出 AI 隐性越界（无来源断言、偷换因果、漏分母/绝对获益、未校正的 `显著`、前后口径打架）。
3. **人工草稿润色（模式 C — Human-Draft Polish）**：润色本人或团队撰写的业务草稿。默认最小改动（清楚的句子不动、不压缩篇幅），按语境分宽/中/严三档保留作者原有的直白说法与业务细节。

## 核心能力与原则

判断优先级栈：

1. **证据准确性**（事实、数字、分母、绝对获益、终点、人群、BICR/INV、日期、引用、不确定性）
2. **监管与指南术语**（FDA、NMPA/CDE、NCCN、CSCO 固定措辞及批准状态）
3. **统计精确性**（效应量、CI、p 值、多重性控制、`显著` 严格限定、成熟度）
4. **写作质量底线**（六条硬规则：删空话不删信息、事实替代姿态、不写宣言、不写口播稿、不削弱限定语、不过度压缩）
5. **风格自然化**（去营销不等于把判断写软，保守不等于过度防御）

额外内置 **PPT 标题与页尾三层分工**（分析页短结论不堆数字、横表页描述式、小结/原因页不放页尾）、**四类观点精度规则**（`尚未找到 ≠ 不存在`、因果标 `可能`、规范性判断改权衡、复盘时间线区分 DCO/公开日/启动日）、**缺项三分法**（`未报` / `补充材料未取得` / `未单列`），以及 **标题/页尾“三选一”** 与 **外部润色稿复核四分法**。

**适用范围**：以中文为主体的文本（含正常嵌入的英文药名、研究名、终点缩写、统计量及角标英文骨架）。不适用于以英文为主体的整篇文本，也不替代文献核查、数据源核对或统计复核。

## 仓库结构

```text
medical-writing-style/
├─ SKILL.md                                # 主入口：三模式分流、优先级栈、工作流、输出模板与护栏
├─ README.md                               # 项目说明与多端安装指南
├─ CHANGELOG.md                            # 版本变更记录
├─ agents/
│  └─ openai.yaml                          # Agent 接口配置（Codex / OpenAI）
├─ references/
│  ├─ medical-writing-style.md             # 兼容总索引与快速路由
│  ├─ evidence-and-regulatory.md           # 证据、统计显著性、研究设计、FDA/CDE/指南、合规与排版规范
│  ├─ chinese-style-rules.md               # 三模式规则、宏观防 AI 结构、Edit Depth、Roughness、模式库 1–12
│  ├─ lexicon-jargon.md                    # 禁用公式、5 类竞争口吻与行话、AI 自造词/翻译腔、防误伤白名单
│  └─ examples.md                          # 正反改写、防误伤、直接生成与 AI 初稿润色示例
├─ scripts/
│  ├─ lint_medical_cn.py                   # 零依赖 Python 初筛脚本（扫词表、自造词、斜杠、孤立“显著”、符号混用）
│  └─ sync_skills.sh                       # 多端本地目录同步脚本（默认 dry-run）
└─ evals/
   └─ cases.md                             # 21 条人工回归用例
```

## 安装方式

将本目录放置或软链接到对应工具的用户级 skills 目录（目录名保持 `medical-writing-style`）：

| 工具 | macOS / Linux 路径 | Windows 路径 |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/medical-writing-style` | `%USERPROFILE%/.claude/skills/medical-writing-style` |
| Codex | `~/.codex/skills/medical-writing-style` | `%USERPROFILE%/.codex/skills/medical-writing-style` |
| GitHub Copilot | `~/.copilot/skills/medical-writing-style` | `%USERPROFILE%/.copilot/skills/medical-writing-style` |

如果你维护单一 Git 主仓并希望同步到多个 Agent 目录，可使用自带脚本（默认 `--dry-run` 仅预览，加 `--apply` 执行同步）：

```bash
bash scripts/sync_skills.sh ~/.codex/skills/medical-writing-style
bash scripts/sync_skills.sh --apply ~/.codex/skills/medical-writing-style
```

放置完成后，重启 IDE 或重新开启 Agent 会话。

## 使用示例

**1. 直接生成（模式 A）**：

```text
按 medical-writing-style，基于我给的这几份会议摘要，起草一段 3 期研究对比分析。缺的数据标 [待核实]，不要自行补全。
```

**2. 润色已生成的 AI 文本（模式 B）**：

```text
这是之前 AI 写的化合物报告初稿，请用 medical-writing-style 做去 AI 精修：清理竞争口吻、行话、自造词和重复段落，标出无来源断言或证据越界，并给分层变更说明。
```

**3. 润色人工草稿（模式 C）**：

```text
这是我自己写的项目内部更新草稿，用 medical-writing-style 帮我润色，保留原有直白说法和所有数字，只改有问题的地方。
```

**4. 长文自动化初筛（可选，推荐先跑再交给模型裁决）**：

```bash
python3 scripts/lint_medical_cn.py path/to/report.md
python3 scripts/lint_medical_cn.py --format markdown path/to/report.md
cat draft.txt | python3 scripts/lint_medical_cn.py -
```

## 回归验证

每次修改 `SKILL.md` 或 `references/` 后，建议：

1. 用 [evals/cases.md](evals/cases.md) 中的 21 条用例抽查或全量对照模型输出；
2. 对长篇样本运行 `scripts/lint_medical_cn.py`，确认无误报爆炸或漏检。
