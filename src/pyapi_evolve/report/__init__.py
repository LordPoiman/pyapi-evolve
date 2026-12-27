"""Report generation: aggregation, charts, Markdown/HTML/CSV outputs."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from .aggregator import (
    CorpusReport,
    ProjectReport,
    build_report,
    compute_deprecation_lags,
    load_snapshots,
    module_bucket,
)
from .charts import make_charts
from .render_html import render_html
from .render_md import render_markdown

DEFAULT_TITLE = "PyApiEvolve 开源库 API 演化分析报告"
CSV_COLUMNS = [
    "project",
    "from_version",
    "to_version",
    "actual_bump",
    "expected_bump",
    "violation",
    "breaking",
    "deprecation",
    "compatible",
    "info",
    "internal_changes",
    "api_symbols_from",
    "api_symbols_to",
]


@dataclass
class ReportOutputs:
    out_dir: Path
    markdown: Path
    html: Path
    csv: Path
    changes: Path
    charts: dict[str, Path]


def generate_reports(
    report: CorpusReport,
    out_dir: str | Path,
    *,
    title: str = DEFAULT_TITLE,
    charts: bool = True,
) -> ReportOutputs:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    chart_map: dict[str, Path] = {}
    if charts:
        chart_map = make_charts(report, out / "charts")

    md_path = out / "report.md"
    md_path.write_text(
        render_markdown(report, chart_map, title=title), encoding="utf-8"
    )

    html_path = out / "index.html"
    html_path.write_text(render_html(report, chart_map, title=title), encoding="utf-8")

    csv_path = out / "metrics.csv"
    rows = report.transition_rows()
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    changes_path = out / "changes.json"
    changes_path.write_text(
        json.dumps(
            {
                "title": title,
                "projects": {
                    p.project: [cs.to_dict() for cs in p.changesets]
                    for p in report.projects
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return ReportOutputs(
        out_dir=out,
        markdown=md_path,
        html=html_path,
        csv=csv_path,
        changes=changes_path,
        charts=chart_map,
    )


__all__ = [
    "CorpusReport",
    "ProjectReport",
    "ReportOutputs",
    "build_report",
    "compute_deprecation_lags",
    "generate_reports",
    "load_snapshots",
    "make_charts",
    "module_bucket",
    "render_html",
    "render_markdown",
]
