"""Self-contained HTML report renderer (inline CSS + base64 charts, no CDN)."""

from __future__ import annotations

import base64
import html
from datetime import datetime, timezone
from pathlib import Path

from .aggregator import CorpusReport, ProjectReport
from .render_md import RULE_DESCRIPTIONS

_CSS = """
:root{
  --bg:#f4f6f8; --card:#ffffff; --ink:#1f2933; --muted:#66788a;
  --line:#e2e8f0; --accent:#1f4e79; --accent-soft:#e8f0f8;
  --breaking:#b03a2e; --breaking-bg:#fdecea;
  --compatible:#1f6f8b; --compatible-bg:#e8f4f8;
  --deprecation:#9a5b13; --deprecation-bg:#fdf3e3;
  --info:#566573; --info-bg:#eef1f4;
  --ok:#1e7a46; --warn:#b03a2e;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,-apple-system,sans-serif;
  font-size:14px;line-height:1.6}
.wrap{max-width:1100px;margin:0 auto;padding:28px 20px 56px}
header.hero{background:linear-gradient(135deg,#163a5b,#1f4e79 55%,#2e6da4);
  color:#fff;border-radius:14px;padding:26px 28px;box-shadow:0 6px 18px rgba(31,78,121,.18)}
header.hero h1{margin:0 0 6px;font-size:24px;font-weight:650;letter-spacing:.3px}
header.hero .sub{opacity:.86;font-size:13px}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}
.chip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);
  border-radius:999px;padding:4px 12px;font-size:12.5px}
section.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:20px 22px;margin-top:20px;box-shadow:0 1px 3px rgba(16,24,40,.04)}
h2{font-size:18px;margin:0 0 12px;color:var(--accent);border-left:4px solid var(--accent);padding-left:10px}
h3{font-size:16px;margin:0 0 4px}
.muted{color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:12.8px;margin:10px 0 4px}
th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:#f7f9fb;color:#3e4c59;font-weight:600;white-space:nowrap}
tr.violation td{background:#fff7f6}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.badge{display:inline-block;padding:1px 7px;border-radius:6px;font-size:11.5px;font-weight:600;white-space:nowrap}
.b-BREAKING{background:var(--breaking-bg);color:var(--breaking)}
.b-DEPRECATION{background:var(--deprecation-bg);color:var(--deprecation)}
.b-COMPATIBLE{background:var(--compatible-bg);color:var(--compatible)}
.b-INFO{background:var(--info-bg);color:var(--info)}
.b-INTERNAL{background:var(--info-bg);color:var(--info)}
.b-rule{background:#f1f3f5;color:#3e4c59;font-family:ui-monospace,Consolas,monospace}
.project{margin-top:26px;padding-top:20px;border-top:1px dashed var(--line)}
.project:first-of-type{border-top:none}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.stat{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.stat .k{font-size:11.5px;color:var(--muted)}
.stat .v{font-size:19px;font-weight:650;color:var(--ink);margin-top:1px;font-variant-numeric:tabular-nums}
.stat .v.bad{color:var(--warn)}
.stat .v.good{color:var(--ok)}
.figure{margin:14px 0 6px;padding:10px;border:1px solid var(--line);border-radius:10px;background:#fff}
.figure img{width:100%;height:auto;display:block}
.figure .cap{font-size:12px;color:var(--muted);margin-top:4px}
.hotspots{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.hot{background:var(--accent-soft);color:var(--accent);border-radius:8px;padding:3px 9px;font-size:12px}
.hot b{font-weight:650}
.two-col{display:grid;grid-template-columns:1fr;gap:12px}
@media(min-width:900px){.two-col{grid-template-columns:1fr 1fr}}
.rule-note{font-size:12.2px;color:var(--muted);margin-top:8px}
footer{color:var(--muted);font-size:12px;text-align:center;margin-top:26px}
code{font-family:ui-monospace,Consolas,"Courier New",monospace;font-size:.92em;background:#f1f3f5;
  padding:1px 5px;border-radius:5px}
@media print{body{background:#fff}.wrap{max-width:none;padding:0}section.card{box-shadow:none;break-inside:avoid}}
"""


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _num(value: float | None, digits: int = 2) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _data_uri(path: Path) -> str:
    raw = path.read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def _badge(severity: str) -> str:
    return f'<span class="badge b-{_esc(severity)}">{_esc(severity)}</span>'


def _figure(path: Path, caption: str) -> str:
    return (
        '<div class="figure">'
        f'<img src="{_data_uri(path)}" alt="{_esc(caption)}">'
        f'<div class="cap">{_esc(caption)}</div></div>'
    )


def _stat(label: str, value: str, tone: str = "") -> str:
    cls = f' class="v {tone}"' if tone else ' class="v"'
    return f'<div class="stat"><div class="k">{_esc(label)}</div><div{cls}>{_esc(value)}</div></div>'


def _overview_table(report: CorpusReport) -> str:
    head = (
        "<thead><tr><th>项目</th><th class='num'>版本数</th><th class='num'>版本对</th>"
        "<th class='num'>API 符号（首→末）</th><th class='num'>BREAKING</th>"
        "<th class='num'>DEPRECATION</th><th class='num'>COMPATIBLE</th>"
        "<th class='num'>违规数</th><th class='num'>违规率</th>"
        "<th class='num'>弃用滞后均值</th></tr></thead>"
    )
    rows: list[str] = []
    for r in report.overview_rows():
        rows.append(
            "<tr>"
            f"<td><b>{_esc(r['project'])}</b></td>"
            f"<td class='num'>{r['versions']}</td>"
            f"<td class='num'>{r['transitions']}</td>"
            f"<td class='num'>{r['api_symbols_first']} → {r['api_symbols_last']}</td>"
            f"<td class='num'>{r['breaking']}</td>"
            f"<td class='num'>{r['deprecation']}</td>"
            f"<td class='num'>{r['compatible']}</td>"
            f"<td class='num'>{r['violations']}</td>"
            f"<td class='num'>{_pct(r['violation_rate'])}</td>"
            f"<td class='num'>{_num(r['deprecation_lag_mean'])}</td>"
            "</tr>"
        )
    return f"<table>{head}<tbody>{''.join(rows)}</tbody></table>"


def _project_html(project: ProjectReport, charts: dict[str, Path]) -> str:
    m = project.metrics()
    api_delta = m["api_symbols_last"] - m["api_symbols_first"]
    parts: list[str] = []
    parts.append(
        f'<div class="project"><h3>{_esc(project.project)}</h3>'
        f'<div class="muted">{m["versions"]} 个版本 · {m["transitions"]} 个版本对 · 公共模块 {m["modules_last"]} 个</div>'
    )
    parts.append('<div class="cards">')
    parts.append(_stat("API 符号（首→末）", f"{m['api_symbols_first']} → {m['api_symbols_last']} ({api_delta:+d})"))
    parts.append(_stat("破坏性变更（BREAKING）", str(m["breaking"]), "bad" if m["breaking"] else "good"))
    parts.append(_stat("弃用（DEPRECATION）", str(m["deprecation"])))
    parts.append(_stat("兼容新增（COMPATIBLE）", str(m["compatible"])))
    parts.append(
        _stat(
            "SemVer 违规",
            f"{m['violations']} / {m['transitions']} ({_pct(m['violation_rate'])})",
            "bad" if m["violations"] else "good",
        )
    )
    parts.append(
        _stat(
            "弃用滞后（均值 / 中位）",
            f"{_num(m['deprecation_lag_mean'])} / {_num(m['deprecation_lag_median'])}",
        )
    )
    parts.append("</div>")

    # charts
    figs: list[str] = []
    growth = charts.get(f"growth:{project.project}")
    if growth is not None:
        figs.append(_figure(growth, f"{project.project}：各版本公共 API 规模"))
    breaking_chart = charts.get(f"breaking:{project.project}")
    if breaking_chart is not None:
        figs.append(_figure(breaking_chart, f"{project.project}：逐版本 BREAKING / COMPATIBLE 数量（▼ 为 SemVer 违规）"))
    if figs:
        parts.append('<div class="two-col">' + "".join(figs) + "</div>")

    # transitions table
    rows: list[str] = []
    for cs in project.changesets:
        cls = ' class="violation"' if cs.is_violation else ""
        flag = '<span class="badge b-BREAKING">违规</span>' if cs.is_violation else '<span class="badge b-COMPATIBLE">合规</span>'
        rows.append(
            f"<tr{cls}><td>{_esc(cs.from_version)} → {_esc(cs.to_version)}</td>"
            f"<td>{_esc(cs.actual_bump)}</td><td>{_esc(cs.expected_bump)}</td><td>{flag}</td>"
            f"<td class='num'>{cs.summary.get('BREAKING', 0)}</td>"
            f"<td class='num'>{cs.summary.get('DEPRECATION', 0)}</td>"
            f"<td class='num'>{cs.summary.get('COMPATIBLE', 0)}</td>"
            f"<td class='num'>{cs.summary.get('INFO', 0)}</td></tr>"
        )
    if rows:
        parts.append(
            "<table><thead><tr><th>版本变化</th><th>实际</th><th>期望</th><th>对账</th>"
            "<th class='num'>BREAKING</th><th class='num'>DEPRECATION</th>"
            "<th class='num'>COMPATIBLE</th><th class='num'>INFO</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )

    if project.hotspots:
        chips = "".join(
            f'<span class="hot"><code>{_esc(bucket)}</code> <b>{count}</b></span>'
            for bucket, count in project.hotspots
        )
        parts.append(f'<div class="muted" style="margin-top:12px">变更热点（按模块统计公共变更数）</div><div class="hotspots">{chips}</div>')

    samples = project.breaking_changes(limit=12)
    if samples:
        rows = []
        for cs, ch in samples:
            rows.append(
                f"<tr><td style='white-space:nowrap'>{_esc(cs.from_version)} → {_esc(cs.to_version)}</td>"
                f"<td><span class='badge b-rule'>{_esc(ch.rule_id)}</span></td>"
                f"<td><code>{_esc(ch.symbol)}</code></td><td>{_esc(ch.message)}</td></tr>"
            )
        parts.append(
            "<div class='muted' style='margin-top:14px'>典型破坏性变更（最多显示 12 条，按版本顺序）</div>"
            "<table><thead><tr><th>版本</th><th>规则</th><th>符号</th><th>说明</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )
    elif project.changesets:
        parts.append("<div class='muted' style='margin-top:12px'>未检测到破坏性变更。</div>")
    parts.append("</div>")
    return "".join(parts)


def render_html(
    report: CorpusReport,
    charts: dict[str, Path] | None = None,
    *,
    title: str = "PyApiEvolve 开源库 API 演化分析报告",
) -> str:
    charts = charts or {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total_breaking = sum(p.count("BREAKING") for p in report.projects)
    total_dep = sum(p.count("DEPRECATION") for p in report.projects)
    total_compat = sum(p.count("COMPATIBLE") for p in report.projects)

    chips = [
        f"{len(report.projects)} 个项目",
        f"{report.total_versions} 个版本",
        f"{report.total_transitions} 个版本对",
        f"BREAKING {total_breaking}",
        f"DEPRECATION {total_dep}",
        f"SemVer 违规 {report.total_violations}",
    ]
    chips_html = "".join(f'<span class="chip">{_esc(c)}</span>' for c in chips)

    overview_chart = charts.get("overview")
    overview_fig = (
        _figure(overview_chart, "语料总览：各项目破坏性变更、弃用与 SemVer 违规数量")
        if overview_chart is not None
        else ""
    )

    projects_html = "".join(_project_html(p, charts) for p in report.projects)

    rule_rows = "".join(
        f"<tr><td><span class='badge b-rule'>{_esc(rid)}</span></td><td>{_esc(cat)}</td>"
        f"<td>{_esc(cond)}</td><td>{_badge(sev)}</td></tr>"
        for rid, cat, cond, sev in RULE_DESCRIPTIONS
    )

    body = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>{_CSS}</style>
</head>
<body>
<div class="wrap">
<header class="hero">
  <h1>{_esc(title)}</h1>
  <div class="sub">生成时间：{now} ｜ 0.y.z 策略：{'MINOR 视为允许破坏（PATCH 违规）' if report.zero_major_as_minor else '严格按 SemVer'}</div>
  <div class="chips">{chips_html}</div>
</header>

<section class="card">
  <h2>1. 语料总览</h2>
  {_overview_table(report)}
  {overview_fig}
  <div class="rule-note">口径：破坏性变更期望 MAJOR；仅新增 / 弃用期望 MINOR；其余期望 PATCH。违规 = 实际版本级别低于期望级别。弃用滞后 = 符号首次被弃用到被移除所跨越的版本间隔数。</div>
</section>

<section class="card">
  <h2>2. 各项目分析</h2>
  {projects_html}
</section>

<section class="card">
  <h2>3. 规则说明</h2>
  <table><thead><tr><th>规则</th><th>类别</th><th>触发条件</th><th>级别</th></tr></thead>
  <tbody>{rule_rows}</tbody></table>
  <div class="rule-note">R15 仅统计私有符号增减数量（<code>internal</code> 字段），不逐条列出。完整说明与测试映射见仓库 <code>docs/rules.md</code>。</div>
</section>

<footer>Generated by PyApiEvolve · self-contained offline report</footer>
</div>
</body>
</html>
"""
    return body
