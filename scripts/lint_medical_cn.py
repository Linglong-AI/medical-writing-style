#!/usr/bin/env python3
"""Zero-dependency advisory linter for Chinese medical writing.

Scans drafts for high-risk AI formulas, 5 categories of competitive/marketing
jargon, self-coined words, harsh abbreviations, translationese, over-compression
markers, unguarded statistical "显著", and typography inconsistencies.

Output is advisory: always combine machine hits with context and the priority
stack in SKILL.md / references/ rather than doing blind replacements.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    severity: str  # high | review | style
    pattern: re.Pattern[str]
    suggestion: str
    exclude_context: re.Pattern[str] | None = None


@dataclass
class Finding:
    file: str
    line: int
    col: int
    rule_id: str
    category: str
    severity: str
    match: str
    suggestion: str
    snippet: str


def _compile_terms(terms: Iterable[str]) -> re.Pattern[str]:
    ordered = sorted(terms, key=len, reverse=True)
    return re.compile("|".join(re.escape(t) for t in ordered))


RULES: list[Rule] = [
    # --- 1. 禁用公式与 AI 套话（模式 1–10） ---
    Rule(
        "AI-01",
        "禁用公式/空泛拔高",
        "high",
        re.compile(
            r"标志着[^。！？\n]{0,20}迈上新台阶|具有重要意义|进一步(?:凸显|彰显)|"
            r"为(?:后续|未来)[^。！？\n]{0,20}奠定(?:了)?(?:坚实)?基础"
        ),
        "直接写具体新增内容、当前影响和下一步验证点，去掉拔高姿态词。",
    ),
    Rule(
        "AI-02",
        "禁用公式/主持腔",
        "high",
        _compile_terms(
            [
                "让我们来看看",
                "本章将介绍",
                "本节将介绍",
                "接下来从",
                "值得注意的是",
                "需要指出的是",
                "需要强调的是",
                "不难看出",
                "不难发现",
                "综上所述",
                "一句话总结",
            ]
        ),
        "删去主持词或过渡套话，首句直接落结论或证据来源。",
    ),
    Rule(
        "AI-03",
        "禁用公式/管理黑话",
        "high",
        _compile_terms(
            ["全面赋能", "赋能", "闭环管理", "闭环", "抓手", "全链路", "多维度", "系统性提升", "漂移"]
        ),
        "拆回具体流程、角色、资料状态、动作和结果。",
    ),
    Rule(
        "AI-04",
        "禁用公式/否定排比",
        "review",
        re.compile(r"(?:这)?不仅是[^。！？\n]{1,30}更是|不是[^。！？\n]{1,30}而是"),
        "核查是否存在真实概念对立（如非头对头 vs 跨试验比较）；无实际对立时改为直接陈述。",
    ),
    Rule(
        "AI-05",
        "禁用公式/模糊归因",
        "high",
        _compile_terms(
            ["多项研究表明", "多项研究显示", "既往研究表明", "专家认为", "业内普遍认为", "指南广泛推荐", "临床广泛认为"]
        ),
        "替换为具体研究名、年份、指南版本或监管文件；无来源时标 [待核实：缺具体来源]。",
    ),
    Rule(
        "AI-06",
        "禁用公式/空泛保护壳",
        "high",
        re.compile(r"可能在一定程度上|在某种程度上|某种程度上|从某种意义上说|在很大程度上"),
        "删去堆叠保护壳，改用具体边界（保留单个承担证据强度的“可能/提示”）。",
    ),
    Rule(
        "AI-07",
        "禁用公式/积极收尾与模板标题",
        "high",
        _compile_terms(
            [
                "前景广阔",
                "未来可期",
                "值得期待",
                "迈出了坚实一步",
                "核心亮点",
                "核心洞察",
                "关键启示",
                "未来展望",
                "从短期看",
                "从中期看",
                "从长期看",
            ]
        ),
        "停在最后一个事实，或改写为具体不确定性、跟踪节点与信息型标题。",
    ),
    Rule(
        "AI-08",
        "禁用公式/行内提示标签",
        "review",
        re.compile(r"(?:对开发的影响|临床意义|核心启示|战略意义|其他解释|核心结论|局限性|初步判断)[：:]"),
        "正文避免提示器式行内标签，改写为连贯段落或写具体内容的小标题（PPT 明确版面分区可保留）。",
    ),
    Rule(
        "AI-09",
        "禁用公式/PPT口播与评价比喻",
        "high",
        re.compile(
            r"值得关注|值得研究|撑不起|一把双刃剑|打开了新的格局|"
            r"这一页按|先看[^。！？\n]{0,10}再看|由此看两点|小结一句|结论先说在前面|下一页将|"
            r"说明[^。！？\n]{0,12}真实存在|回到了[^。！？\n]{0,10}问题"
        ),
        "替换为直接陈述（如 `需重点关注`、`可作为后续研究问题`），去掉 PPT 口播过渡与评价性比喻。",
    ),
    Rule(
        "AI-10",
        "禁用公式/随口口语短语",
        "high",
        _compile_terms(["没赢", "看运气", "分得很开", "没拉开", "多出来的是什么"]),
        "改用规范客观表述（如 `未达到优效`、`曲线分离明显`、`组间差异较小`）。",
    ),
    Rule(
        "EPI-01",
        "观点精度/绝对排除与意图推断",
        "high",
        re.compile(
            r"没有一项[^。！？\n]{0,8}能单独解释|解释不了全部|结果反而最干净|"
            r"申办方自己也预期|监管一定会拒绝|信号很强|已证实"
        ),
        "改用严谨表述（如 `现有资料中，尚未找到能单独解释……的因素`、`目前不足以解释`、`显示`），不猜测申办方或监管意图。",
    ),
    Rule(
        "DEF-01",
        "反防御/否定句堆叠",
        "review",
        re.compile(r"尚不能称|(?:不能|不得|不应)[^。！？\n]{1,25}(?:不能|不得|不应)"),
        "保守不等于防御：优先用正面陈述交代当前状态（如 `目前为描述性分析`、`初步倾向获益`），避免连串否定句。",
    ),
    Rule(
        "META-01",
        "内部过程/自用标记与需求出处",
        "high",
        re.compile(r"领导点名|领导原话|按会议要求|Agent\s*起草|外框[：:]|·\s*重点"),
        "删除或移至口述稿/工作记录，不留在正文或幻灯页面。",
    ),
    # --- 2. 竞争口吻与行话（5 大类） ---
    Rule(
        "JARGON-BD",
        "竞争行话/商业投研腔",
        "high",
        _compile_terms(
            [
                "赛道",
                "卡位",
                "抢滩",
                "跑马圈地",
                "护城河",
                "蓝海",
                "红海",
                "很挤",
                "内卷",
                "读出时的对照",
                "开发主张",
                "弯道超车",
                "降维打击",
                "先发优势",
                "后发优势",
                "后来者",
                "追赶者",
                "差异化卖点",
                "价值主张清晰",
                "洗牌",
                "破局",
                "风口",
                "出海",
                "重磅炸弹",
                "大品种",
                "第一梯队",
                "头号玩家",
                "独苗",
                "种子选手",
                "移动靶",
                "想象空间",
            ]
        ),
        "替换为具体适应症人群、开发阶段、在研/获批数量、研究设计与注册事实。",
    ),
    Rule(
        "JARGON-WIN",
        "竞争行话/时间窗(需核语境)",
        "review",
        re.compile(r"时间窗|窗口期|窗口"),
        "若指商业/竞争机会，请改写为具体时间点或读出事件；若属临床术语请保留。",
        exclude_context=re.compile(r"(?:访视|治疗|评估|给药|安全|检测|观察|筛查|手术|随访)(?:时间)?窗"),
    ),
    Rule(
        "JARGON-CLIN",
        "竞争行话/临床口头简称",
        "high",
        _compile_terms(
            [
                "化疗骨架",
                "去化疗",
                "去掉化疗",
                "长尾效应",
                "拖尾效应",
                "长尾",
                "尾巴翘起",
                "曲线早分",
                "安全性干净",
                "毒性干净",
                "吃得消",
                "安全性良好",
                "毒性可控",
                "几乎没有安全性问题",
                "叠 buff",
                "叠buff",
                "做加法",
                "做减法",
                "保底方案",
                "兜底",
                "续命",
                "单药裸奔",
                "横切",
                "竖切",
                "K 药",
                "K药",
                "O 药",
                "O药",
                "T 药",
                "T药",
                "I 药",
                "I药",
                "D 药",
                "D药",
                "双免",
                "化免",
                "靶免",
                "靶化",
                "单免",
            ]
        ),
        "替换为规范通用名/联合方案名、基础化疗方案、具体 AE/停药率或 landmark OS 率。",
    ),
    Rule(
        "JARGON-RANK",
        "竞争行话/证据排序与审评预测",
        "high",
        _compile_terms(
            [
                "标杆",
                "历史标尺",
                "标尺",
                "现有最优方案",
                "同类最佳",
                "最强方案",
                "最佳数据",
                "明显领先",
                "全面碾压",
                "全线优胜",
                "全面胜出",
                "颠覆格局",
                "一锤定音",
                "黄金方案",
                "指南强推",
                "标准答案",
                "证据最硬",
                "最硬",
                "证据最完整",
                "证据最扎实",
                "含金量高",
                "成色不足",
                "实锤",
                "坐实",
                "证明有效",
                "证明了",
                "赢在",
                "赢了",
                "打败",
                "胜出",
                "胜过",
                "完胜",
                "吊打",
                "压过",
                "险胜",
                "小胜",
                "惜败",
                "翻车",
                "折戟",
                "扑街",
                "薄弱处",
                "短板",
                "软肋",
                "改写标准",
                "重写指南",
                "大概率获批",
                "十拿九稳",
                "上市无忧",
                "监管无障碍",
                "审评风险低",
                "亮绿灯",
                "获益远大于风险",
                "风险可忽略",
                "上市确定性高",
                "FDA 会认可",
                "FDA会认可",
                "达到 CDE 要求",
                "达到CDE要求",
                "单臂数据足够上市",
            ]
        ),
        "改为终点 + 效应量 + 95% CI + 数据成熟度 + 获批/指南状态；严禁预测审评结果或产品排序。",
    ),
    Rule(
        "JARGON-WAR",
        "竞争行话/战争体育隐喻",
        "high",
        _compile_terms(
            [
                "主战场",
                "战场",
                "阵地",
                "突破口",
                "切入点",
                "正面相遇",
                "排兵布阵",
                "武器库",
                "弹药充足",
                "弹药",
                "杀手锏",
                "王牌",
                "守擂",
                "攻擂",
                "领跑",
                "跟跑",
                "陪跑",
                "黑马",
                "突围",
                "交锋",
                "对决",
                "决战",
                "角逐",
                "撞车",
                "死磕",
                "博弈",
                "占满",
                "独占",
            ]
        ),
        "替换为中性研发/临床表述（目标适应症、同类研究、适应症重叠、优先验证人群等）。",
    ),
    Rule(
        "JARGON-STAT",
        "统计与数据夸大词",
        "high",
        _compile_terms(
            [
                "翻倍",
                "腰斩",
                "断崖式下降",
                "飙升",
                "醒目",
                "亮眼",
                "惊人",
                "耀眼",
                "惊艳",
                "强劲",
                "可观",
                "重磅结果",
                "逼近显著",
                "边缘显著",
                "显著趋势",
                "边际获益",
                "门槛",
            ]
        ),
        "直接报点估计、95% CI、基线/绝对差值和精确 p 值；p > α 注明未达预设统计学显著性。",
    ),
    Rule(
        "STAT-SIG",
        "统计口径/显著(需核检验)",
        "review",
        re.compile(r"显著"),
        "确认该终点经预设假设检验与多重性控制达标；若为名义 p 值或数值差异，不得用“显著”。",
        exclude_context=re.compile(
            r"(?:统计学?|预设统计学?)显著|显著性水平|未达(?:到)?(?:预设)?(?:统计学?)?显著|"
            r"(?:边缘|逼近)显著|显著趋势"
        ),
    ),
    Rule(
        "STAT-ROBUST",
        "统计口径/稳健(需核语境)",
        "review",
        re.compile(r"稳健"),
        "仅限敏感性分析/统计稳健性（robust）保留；若用于夸赞疗效请写具体效应量与亚组一致性。",
        exclude_context=re.compile(r"敏感性分析[^。！？\n]{0,12}稳健|结果稳健|稳健性"),
    ),
    # --- 3. 模式 12：AI 自造词、双字硬缩略与英文直译腔 ---
    Rule(
        "COIN-01",
        "模式12/AI自造词与后缀滥造",
        "high",
        re.compile(
            r"证据穿透力|疗效穿透力|疗效兑现率|数据兑现率|毒性可控度|获益确定性窗口|"
            r"临床可及坡度|机制协同红利|结构性分化|数据颗粒度|颗粒度|"
            r"证据(?:厚度|密度|纯度)|"
            r"(?:研发|监管|临床|商业|市场|审评)侧|"
            r"(?:临床|支付|患者|医生)端|"
            r"(?:安全性?|疗效|策略|工作)面|"
            r"去化疗化|前置化|慢病化|双轮驱动|一超多强|三明治式|规则沉淀|重复搬运"
        ),
        "按“来源检验”拆回主语 + 动词 + 宾语的普通中文，不自造复合词或抽象后缀。",
    ),
    Rule(
        "COIN-02",
        "模式12/双字硬缩略",
        "high",
        re.compile(
            r"双达|单达|免毒|间肺|早线|末线|随短|样小|申上市|批适应症|"
            r"待核(?!实|对|查|验)|需补(?!充|全|齐|报)"
        ),
        "展开为完整规范医学/中文表达（如 间质性肺病（ILD）、尚未核对、还需要补充）。",
    ),
    Rule(
        "COIN-03",
        "模式12/转移缩略",
        "review",
        re.compile(r"(?:脑|肝|骨|肺)转(?!移|化|录|运|折)"),
        "正式正文请写全称（如 脑转移 / 肝转移 / 骨转移 / 肺转移）；窄表头可按注脚保留。",
    ),
    Rule(
        "JARGON-DELTA",
        "竞争行话/增量(需核语境)",
        "review",
        re.compile(r"增量"),
        "泛指疗效提升时改为 `获益`、`疗效差异` 或具体百分点/月数差；卫生经济学 `增量成本效果比` 保留。",
        exclude_context=re.compile(r"增量成本|增量效应|增量净获益"),
    ),
    Rule(
        "COIN-04",
        "模式12/英文直译腔",
        "high",
        re.compile(
            r"重度经治|令人鼓舞的(?:活性|疗效|结果|抗肿瘤活性)?|"
            r"有前景的(?:活性|疗效|抗肿瘤活性)?|驱动了获益|"
            r"与历史基准相比表现良好|未达到中位生存"
        ),
        "改为自然且边界清楚的中文（如 既往接受过多线治疗、直接写 ORR/DoR 与单臂限定、中位 OS 尚未达到（NR））。",
    ),
    Rule(
        "COIN-05",
        "模式12/肯定断言转化为OS获益",
        "review",
        re.compile(r"转化为\s*(?:PFS\s*[和与及/]\s*)?(?:OS|生存|总生存)\s*获益"),
        "肯定断言时请核实是否已观察到统计学 OS 延长；否定或条件句（如 `没有转化为`、`不一定能转化为`）可保留。",
        exclude_context=re.compile(r"(?:没有|未能|未|能否|是否|不一定(?:能)?|未必|尚难|难以|尚不足以)转化为"),
    ),
    # --- 4. 模式 11：过度压缩与符号 ---
    Rule(
        "COMP-01",
        "模式11/箭头代逻辑",
        "high",
        re.compile(r"→|->"),
        "将箭头替换为文字关系词或完整谓语（勿擅自补原文没有的因果）。",
    ),
    Rule(
        "COMP-02",
        "模式11/英文骨架词入正文",
        "review",
        re.compile(r"\b(?:evidence-pending|hypothesis-generating)\b", re.IGNORECASE),
        "中文正文改写为“目前没有来源支持，待核实”/“仅用于提出假设”；角标或状态字段可保留英文。",
    ),
    Rule(
        "COMP-03",
        "模式11/多机构斜杠混装",
        "review",
        re.compile(r"(?:CDE|NMPA|FDA|EMA)/(?:CDE|NMPA|FDA|EMA)|加速/附条件|附条件/加速"),
        "核查是否把不同监管机构或批准路径混为一谈；若状态/要求不同请分别写明。",
        exclude_context=re.compile(r"NMPA/CDE|FDA/EMA 公开材料|指导原则"),
    ),
    # --- 5. 排版与符号规范 ---
    Rule(
        "TYPO-01",
        "排版/比较符不规范",
        "style",
        re.compile(r">=|<="),
        "建议统一替换为 ≥ / ≤。",
    ),
    Rule(
        "TYPO-02",
        "排版/全角斜杠",
        "style",
        re.compile(r"／"),
        "建议统一替换为半角 /。",
    ),
]


def _strip_inline_code(line: str) -> str:
    """Replace inline markdown code spans with spaces of equal length to keep column offsets."""
    return re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)


def scan_text(text: str, filename: str, skip_code: bool = True, skip_inline_code: bool = False) -> list[Finding]:
    findings: list[Finding] = []
    lines = text.splitlines()
    in_fence = False
    in_frontmatter = False

    arabic_phase_lines: list[int] = []
    roman_phase_lines: list[int] = []

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()

        # Skip YAML frontmatter
        if idx == 1 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
            continue

        # Skip fenced code blocks
        if skip_code and stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        line = _strip_inline_code(raw_line) if skip_inline_code else raw_line

        if re.search(r"(?<![A-Za-z0-9])[1-4]\s*期", line):
            arabic_phase_lines.append(idx)
        if re.search(r"[ⅠⅡⅢⅣ]\s*期", line):
            roman_phase_lines.append(idx)

        for rule in RULES:
            for m in rule.pattern.finditer(line):
                if rule.exclude_context is not None:
                    win_start = max(0, m.start() - 18)
                    win_end = min(len(line), m.end() + 18)
                    window = line[win_start:win_end]
                    if rule.exclude_context.search(window):
                        continue
                snippet_start = max(0, m.start() - 16)
                snippet_end = min(len(raw_line), m.end() + 16)
                snippet = raw_line[snippet_start:snippet_end].strip()
                findings.append(
                    Finding(
                        file=filename,
                        line=idx,
                        col=m.start() + 1,
                        rule_id=rule.rule_id,
                        category=rule.category,
                        severity=rule.severity,
                        match=m.group(0),
                        suggestion=rule.suggestion,
                        snippet=snippet,
                    )
                )

    if arabic_phase_lines and roman_phase_lines:
        findings.append(
            Finding(
                file=filename,
                line=roman_phase_lines[0],
                col=1,
                rule_id="TYPO-03",
                category="排版/分期格式混用",
                severity="style",
                match=f"1/2/3期(第{arabic_phase_lines[0]}行等) vs Ⅰ/Ⅱ/Ⅲ期(第{roman_phase_lines[0]}行等)",
                suggestion="同一文档内统一临床分期写法（默认推荐 `1 期 / 2 期 / 3 期`，或全文统一罗马数字）。",
                snippet="",
            )
        )

    findings.sort(key=lambda f: (f.file, f.line, f.col, f.rule_id))
    return findings


def format_text(findings: list[Finding]) -> str:
    if not findings:
        return "OK: 未检测到词表/排版命中项（仍需结合语境做人工/模型证据审核）。"
    out: list[str] = []
    counts = Counter(f.severity for f in findings)
    out.append(
        f"共命中 {len(findings)} 处（high: {counts['high']}, review: {counts['review']}, style: {counts['style']}）"
    )
    out.append("-" * 72)
    for f in findings:
        loc = f"{f.file}:{f.line}:{f.col}"
        out.append(f"[{f.severity.upper():6}] {loc} ({f.rule_id} · {f.category}) -> `{f.match}`")
        if f.snippet:
            out.append(f"         片段: ...{f.snippet}...")
        out.append(f"         建议: {f.suggestion}")
    return "\n".join(out)


def format_markdown(findings: list[Finding]) -> str:
    if not findings:
        return "未检测到词表/排版命中项（仍需结合语境做证据边界审核）。"
    counts = Counter(f.severity for f in findings)
    lines = [
        f"共命中 **{len(findings)}** 处（`high`: {counts['high']}，`review`: {counts['review']}，`style`: {counts['style']}）。以下结果为初筛提示，请结合语境裁决：",
        "",
        "| 位置 | 级别 | 规则 | 命中 | 建议 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for f in findings:
        match_esc = f.match.replace("|", "\\|")
        sug_esc = f.suggestion.replace("|", "\\|")
        lines.append(f"| `{f.file}:{f.line}` | `{f.severity}` | {f.rule_id} ({f.category}) | `{match_esc}` | {sug_esc} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="中文医药写作规范（medical-writing-style）确定性初筛脚本"
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="待检查文件路径，或传入 `-` 从标准输入读取",
    )
    parser.add_argument(
        "--format",
        choices=("text", "markdown", "json"),
        default="text",
        help="输出格式（默认 text）",
    )
    parser.add_argument(
        "--include-code",
        action="store_true",
        help="同时扫描 Markdown 代码块（默认跳过）",
    )
    parser.add_argument(
        "--skip-inline-code",
        action="store_true",
        help="跳过反引号包裹的行内代码（检查规则文档自身时很有用）",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="若存在 high 级别命中项，以状态码 1 退出",
    )
    args = parser.parse_args(argv)

    all_findings: list[Finding] = []
    for item in args.inputs:
        if item == "-":
            text = sys.stdin.read()
            all_findings.extend(
                scan_text(
                    text,
                    "<stdin>",
                    skip_code=not args.include_code,
                    skip_inline_code=args.skip_inline_code,
                )
            )
        else:
            p = Path(item)
            if not p.is_file():
                print(f"Error: 文件不存在: {item}", file=sys.stderr)
                return 2
            text = p.read_text(encoding="utf-8")
            all_findings.extend(
                scan_text(
                    text,
                    str(p),
                    skip_code=not args.include_code,
                    skip_inline_code=args.skip_inline_code,
                )
            )

    if args.format == "json":
        print(json.dumps([asdict(f) for f in all_findings], ensure_ascii=False, indent=2))
    elif args.format == "markdown":
        print(format_markdown(all_findings))
    else:
        print(format_text(all_findings))

    if args.strict and any(f.severity == "high" for f in all_findings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
