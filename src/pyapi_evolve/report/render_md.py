"""Markdown report renderer."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .aggregator import CorpusReport, ProjectReport
from ..model import ChangeSet

RULE_DESCRIPTIONS = [
    ("R01", "模块", "公共模块被删除", "BREAKING"),
    ("R02", "符号", "公共函数 / 类 / 方法 / 属性被删除（含变为私有）", "BREAKING"),
    ("R03", "重命名", "删除 + 新增且相似度达到阈值，判为疑似重命名", "BREAKING"),
    ("R04", "参数", "参数被删除或改名（pos-or-kw / kw-only）", "BREAKING"),
    ("R05", "参数", "新增无默认值的必选参数", "BREAKING"),
    ("R06", "参数", "有默认值的参数变为必选", "BREAKING"),
    ("R07", "参数", "参数传递方式收窄（如 pos-or-kw → pos-only / kw-only）", "BREAKING"),
    ("R08", "调用约定", "async ↔ sync、staticmethod / classmethod / property 互转", "BREAKING"),
    ("R09", "类", "移除基类（MRO 变化）", "BREAKING"),
    ("R10", "行为", "默认值取值发生变化（行为级）", "BREAKING"),
    ("R11", "弃用", "新增 DeprecationWarning / 弃用标注", "DEPRECATION"),
    ("R12", "兼容", "新增公共模块 / 类 / 函数 / 方法 / 属性 / 再导出符号", "COMPATIBLE"),
    ("R13", "兼容", "新增可选参数、*args / **kwargs，或参数由必选变为可选", "COMPATIBLE"),
    ("R14", "类型", "注解变化或调用方不可见的参数改名", "INFO"),
    ("R15", "内部", "私有符号变化（仅统计数量，不逐条列出）", "INTERNAL"),
]


def _esc(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _num(value: float | None, digits: int = 2) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _project_section(project: ProjectReport, charts: dict[str, Path], prefix: str) -> list[str]:
    lines: list[str] = []
    m = project.metrics()
    lines.append(f"### {project.project}（{m['versions']} 个版本，{m['transitions']} 个版本对）")
    lines.append("")
    api_change = m["api_symbols_last"] - m["api_symbols_first"]
    lines.append(
        f"- API 规模：{m['api_symbols_first']} → {m['api_symbols_last']}（变化 {api_change:+d}），"
        f"公共模块 {m['modules_last']} 个"
    )
    lines.append(
        f"- 变更统计：BREAKING {m['breaking']}，DEPRECATION {m['deprecation']}，"
        f"COMPATIBLE {m['compatible']}，INFO {m['info']}，INTERNAL {m['internal']}"
    )
    lines.append(
        f"- SemVer：违规版本对 {m['violations']} / {m['transitions']}（{_pct(m['violation_rate'])}）"
    )
    lines.append(
        f"- 弃用滞后：均值 {_num(m['deprecation_lag_mean'])} 个版本间隔，"
        f"中位数 {_num(m['deprecation_lag_median'])}，样本 {m['deprecation_lag_samples']}，"
        f"截至末版本仍处于弃用状态 {m['pending_deprecated']} 个符号"
    )
    lines.append("")

    growth = charts.get(f"growth:{project.project}")
    if growth is not None:
        lines.append(f"![{project.project} API 规模变化]({prefix}/{growth.name})")
        lines.append("")

    lines.append("| 版本变化 | 实际 | 期望 | 违规 | BREAKING | DEPRECATION | COMPATIBLE | INFO |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for cs in project.changesets:
        flag = "是" if cs.is_violation else "否"
        lines.append(
            f"| {_esc(cs.from_version)} → {_esc(cs.to_version)} | {cs.actual_bump} | {cs.expected_bump} | {flag} "
            f"| {cs.summary.get('BREAKING', 0)} | {cs.summary.get('DEPRECATION', 0)} "
            f"| {cs.summary.get('COMPATIBLE', 0)} | {cs.summary.get('INFO', 0)} |"
        )
    lines.append("")

    breaking_chart = charts.get(f"breaking:{project.project}")
    if breaking_chart is not None:
        lines.append(f"![{project.project} 各版本破坏性变更]({prefix}/{breaking_chart.name})")
        lines.append("")

    if project.hotspots:
        lines.append("**变更热点（按模块统计公共变更数）**：")
        lines.append("")
        lines.append(" | ".join(f"`{bucket}` ({count})" for bucket, count in project.hotspots))
        lines.append("")

    samples = project.breaking_changes(limit=8)
    if samples:
        lines.append("**典型破坏性变更（节选）**：")
        lines.append("")
        lines.append("| 版本 | 规则 | 符号 | 说明 |")
        lines.append("| --- | --- | --- | --- |")
        for cs, ch in samples:
            lines.append(
                f"| {_esc(cs.from_version)} → {_esc(cs.to_version)} | {ch.rule_id} "
                f"| {_esc(ch.symbol)} | {_esc(ch.message)} |"
            )
        lines.append("")
    else:
        lines.append("未检测到破坏性变更。")
        lines.append("")
    return lines


def render_markdown(
    report: CorpusReport,
    charts: dict[str, Path] | None = None,
    *,
    title: str = "PyApiEvolve 开源库 API 演化分析报告",
    chart_prefix: str = "charts",
) -> str:
    charts = charts or {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [f"# {title}", ""]
    lines.append(f"> 生成时间：{now} ｜ 语料：{len(report.projects)} 个项目、{report.total_versions} 个版本、"
                 f"{report.total_transitions} 个版本对 ｜ 生成工具：PyApiEvolve")
    lines.append("")
    lines.append(
        "**口径说明**：破坏性变更期望 MAJOR；仅新增 / 弃用期望 MINOR；其余期望 PATCH。"
        "带 `zero_major_as_minor` 策略时，0.y.z 项目把 MINOR 视为允许破坏的档位，但 PATCH 中出现破坏仍判违规。"
        "违规 = 实际版本级别低于期望级别。"
    )
    lines.append("")

    lines.append("## 1. 语料总览")
    lines.append("")
    lines.append("| 项目 | 版本数 | 版本对 | API 符号（首→末） | BREAKING | DEPRECATION | COMPATIBLE | 违规数 | 违规率 | 弃用滞后均值 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in report.overview_rows():
        lines.append(
            f"| {_esc(row['project'])} | {row['versions']} | {row['transitions']} "
            f"| {row['api_symbols_first']} → {row['api_symbols_last']} "
            f"| {row['breaking']} | {row['deprecation']} | {row['compatible']} "
            f"| {row['violations']} | {_pct(row['violation_rate'])} "
            f"| {_num(row['deprecation_lag_mean'])} |"
        )
    lines.append("")

    overview_chart = charts.get("overview")
    if overview_chart is not None:
        lines.append(f"![语料总览]({chart_prefix}/{overview_chart.name})")
        lines.append("")

    lines.append("## 2. 各项目分析")
    lines.append("")
    for project in report.projects:
        lines.extend(_project_section(project, charts, chart_prefix))

    lines.append("## 3. 规则说明")
    lines.append("")
    lines.append("| 规则 | 类别 | 触发条件 | 级别 |")
    lines.append("| --- | --- | --- | --- |")
    for rid, category, cond, sev in RULE_DESCRIPTIONS:
        lines.append(f"| {rid} | {category} | {cond} | {sev} |")
    lines.append("")
    lines.append("> 完整规则说明与测试映射见仓库 `docs/rules.md`。")
    lines.append("")
    return "\n".join(lines)


def render_changeset_markdown(cs: ChangeSet) -> str:
    """Render a single snapshot diff (``diff`` command output)."""
    lines = [f"# API diff: {cs.project} {cs.from_version} → {cs.to_version}", ""]
    verdict = "VIOLATION" if cs.is_violation else "OK"
    lines.append(
        f"- SemVer: actual bump = `{cs.actual_bump}`, expected = `{cs.expected_bump}`, "
        f"verdict = `{verdict}`"
    )
    internal = cs.internal.get("added_private", 0) + cs.internal.get("removed_private", 0)
    lines.append(
        f"- Changes: BREAKING {cs.summary.get('BREAKING', 0)} | "
        f"DEPRECATION {cs.summary.get('DEPRECATION', 0)} | "
        f"COMPATIBLE {cs.summary.get('COMPATIBLE', 0)} | INFO {cs.summary.get('INFO', 0)} | "
        f"INTERNAL {internal}"
    )
    lines.append("")
    if not cs.changes:
        lines.append("未检测到公共 API 变更。")
        lines.append("")
        return "\n".join(lines)
    lines.append("| 级别 | 规则 | 符号 | 说明 |")
    lines.append("| --- | --- | --- | --- |")
    for ch in cs.changes:
        lines.append(
            f"| {ch.severity} | {ch.rule_id} | {_esc(ch.symbol)} | {_esc(ch.message)} |"
        )
    lines.append("")
    return "\n".join(lines)
