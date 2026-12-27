from __future__ import annotations

import csv
import json

from pyapi_evolve.report import (
    build_report,
    compute_deprecation_lags,
    generate_reports,
    load_snapshots,
    render_html,
    render_markdown,
)
from pyapi_evolve.report.render_md import (
    RULE_DESCRIPTIONS,
    render_changeset_markdown,
)

from conftest import make_snapshot

DEMO_100 = {
    "__init__.py": "",
    "m.py": "def stable(a, b=1):\n    return a + b\n\ndef old_fn(x):\n    return x\n\ndef sticky(y):\n    return y\n",
}
DEMO_110 = {
    "__init__.py": "",
    "m.py": (
        "import warnings\n"
        "def stable(a, b=1, c=None):\n    return a + b\n\n"
        "def old_fn(x):\n    warnings.warn('old', DeprecationWarning)\n    return x\n\n"
        "def sticky(y):\n    warnings.warn('sticky', DeprecationWarning)\n    return y\n"
    ),
}
DEMO_120 = {
    "__init__.py": "",
    "m.py": (
        "import warnings\n"
        "def stable(a, b=1, c=None):\n    return a + b\n\n"
        "def sticky(y):\n    warnings.warn('sticky', DeprecationWarning)\n    return y\n\n"
        "def brand_new(z):\n    return z\n"
    ),
}
LIB_010 = {"__init__.py": "", "m.py": "def run(a):\n    return a\n"}
LIB_011 = {"__init__.py": "", "m.py": "def run(a, b):\n    return a\n"}


def _make_corpus(tmp_path):
    snaps_dir = tmp_path / "snaps"
    specs = [
        ("demo", "1.0.0", DEMO_100),
        ("demo", "1.1.0", DEMO_110),
        ("demo", "1.2.0", DEMO_120),
        ("lib", "0.1.0", LIB_010),
        ("lib", "0.1.1", LIB_011),
    ]
    for project, version, files in specs:
        snap = make_snapshot(
            tmp_path / "src" / f"{project}_{version}", files, project=project, version=version
        )
        snap.save(snaps_dir / project / f"{version}.json")
    return snaps_dir


def test_load_snapshots_filters_unrelated_json(tmp_path):
    snaps_dir = _make_corpus(tmp_path)
    (snaps_dir / "junk.json").write_text("{not json", encoding="utf-8")
    (snaps_dir / "other.json").write_text(json.dumps({"hello": "world"}), encoding="utf-8")
    (snaps_dir / "sub").mkdir()
    (snaps_dir / "sub" / "changes.json").write_text(json.dumps({"projects": {}}), encoding="utf-8")
    snaps = load_snapshots(snaps_dir)
    assert len(snaps) == 5
    assert {(s.project, s.version) for s in snaps} == {
        ("demo", "1.0.0"), ("demo", "1.1.0"), ("demo", "1.2.0"),
        ("lib", "0.1.0"), ("lib", "0.1.1"),
    }


def test_build_report_metrics(tmp_path):
    snaps = load_snapshots(_make_corpus(tmp_path))
    report = build_report(snaps)
    assert [p.project for p in report.projects] == ["demo", "lib"]
    assert report.total_versions == 5
    assert report.total_transitions == 3
    assert report.total_violations == 2

    demo = report.projects[0]
    m = demo.metrics()
    assert demo.versions == ["1.0.0", "1.1.0", "1.2.0"]
    assert m["versions"] == 3 and m["transitions"] == 2
    assert m["api_symbols_first"] == 3 and m["api_symbols_last"] == 3
    assert m["breaking"] == 1
    assert m["deprecation"] == 2
    assert m["compatible"] == 2
    assert m["violations"] == 1
    assert m["violation_rate"] == 0.5
    assert demo.deprecation_lags == [1]
    assert m["deprecation_lag_mean"] == 1.0 and m["deprecation_lag_median"] == 1.0
    assert m["pending_deprecated"] == 1
    assert demo.hotspots and demo.hotspots[0][0] == "pkg.m"

    # transition verdicts
    cs1, cs2 = demo.changesets
    assert cs1.from_version == "1.0.0" and cs1.to_version == "1.1.0"
    assert cs1.is_violation is False and cs1.expected_bump == "minor"
    assert cs2.is_violation is True and cs2.expected_bump == "major"
    assert cs2.internal == {"added_private": 0, "removed_private": 0}

    lib = report.projects[1]
    assert lib.metrics()["violations"] == 1
    lib_cs = lib.changesets[0]
    assert (lib_cs.actual_bump, lib_cs.expected_bump, lib_cs.is_violation) == ("patch", "minor", True)


def test_semantic_version_sorting(tmp_path):
    # 1.10.0 must come after 1.9.0 even though "1.10.0" < "1.9.0" lexically
    snaps = []
    for version in ("1.10.0", "1.9.0"):
        snap = make_snapshot(
            tmp_path / version, {"__init__.py": "", "m.py": f"# {version}\ndef f(): pass\n"},
            project="sem", version=version,
        )
        snaps.append(snap)
    report = build_report(snaps)
    assert report.projects[0].versions == ["1.9.0", "1.10.0"]
    assert report.projects[0].changesets[0].from_version == "1.9.0"


def test_transition_rows(tmp_path):
    report = build_report(load_snapshots(_make_corpus(tmp_path)))
    rows = report.transition_rows()
    assert len(rows) == 3
    first = rows[0]
    assert first["project"] == "demo" and first["from_version"] == "1.0.0"
    assert first["compatible"] == 1 and first["deprecation"] == 2
    assert first["violation"] == 0 and first["api_symbols_from"] == 3
    assert rows[1]["violation"] == 1 and rows[1]["breaking"] == 1
    assert rows[2]["project"] == "lib" and rows[2]["violation"] == 1


def test_compute_deprecation_lags_handles_late_deprecation(tmp_path):
    # Deprecated at index 1, kept deprecated through the last version -> pending.
    snaps = [
        make_snapshot(tmp_path / "a", {"m.py": "def f(): pass\n"}, version="1.0.0", project="p", tag="a"),
        make_snapshot(
            tmp_path / "b",
            {"m.py": 'def f():\n    """.. deprecated:: 1.1"""\n'},
            version="1.1.0",
            project="p",
            tag="b",
        ),
    ]
    lags, pending = compute_deprecation_lags(snaps)
    assert lags == []
    assert pending == 1


def test_generate_reports_outputs(tmp_path):
    report = build_report(load_snapshots(_make_corpus(tmp_path)))
    out = tmp_path / "out"
    outputs = generate_reports(report, out)
    for path in (outputs.markdown, outputs.html, outputs.csv, outputs.changes):
        assert path.exists() and path.stat().st_size > 0
    assert outputs.out_dir == out
    keys = set(outputs.charts)
    assert {"overview", "growth:demo", "breaking:demo", "growth:lib", "breaking:lib"} <= keys
    for chart in outputs.charts.values():
        assert chart.exists() and chart.suffix == ".png"

    md = outputs.markdown.read_text(encoding="utf-8")
    assert "# PyApiEvolve 开源库 API 演化分析报告" in md
    assert "## 1. 语料总览" in md
    assert "### demo（3 个版本，2 个版本对）" in md
    assert "### lib" in md
    assert "R13" in md and "R02" in md
    assert "charts/growth_demo.png" in md
    assert "![demo API 规模变化](charts/growth_demo.png)" in md
    assert "弃用滞后：均值 1.00 个版本间隔" in md
    assert "典型破坏性变更" in md

    page = outputs.html.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in page
    assert "PyApiEvolve" in page
    assert "data:image/png;base64," in page
    assert "http://" not in page and "https://" not in page  # fully offline
    assert "demo" in page and "lib" in page

    with open(outputs.csv, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 3
    assert rows[1]["violation"] == "1" and rows[1]["breaking"] == "1"

    changes = json.loads(outputs.changes.read_text(encoding="utf-8"))
    assert set(changes["projects"]) == {"demo", "lib"}
    assert len(changes["projects"]["demo"]) == 2
    assert changes["projects"]["demo"][1]["is_violation"] is True


def test_generate_reports_without_charts(tmp_path):
    report = build_report(load_snapshots(_make_corpus(tmp_path)))
    outputs = generate_reports(report, tmp_path / "out", charts=False)
    assert outputs.charts == {}
    md = outputs.markdown.read_text(encoding="utf-8")
    assert "![" not in md
    page = outputs.html.read_text(encoding="utf-8")
    assert "data:image/png;base64," not in page
    assert "语料总览" in page


def test_render_changeset_markdown(tmp_path):
    report = build_report(load_snapshots(_make_corpus(tmp_path)))
    cs = report.projects[0].changesets[1]
    text = render_changeset_markdown(cs)
    assert "# API diff: demo 1.1.0 → 1.2.0" in text
    assert "verdict = `VIOLATION`" in text
    assert "| BREAKING | R02 | pkg.m.old_fn |" in text
    ok_text = render_changeset_markdown(report.projects[0].changesets[0])
    assert "verdict = `OK`" in ok_text


def test_render_markdown_without_charts():
    text = render_markdown(build_report([]))
    assert "# " in text and "## 3. 规则说明" in text
    assert len(RULE_DESCRIPTIONS) == 15


def test_render_html_escapes_content():
    # symbol names are safe identifiers, but titles come from the CLI; ensure escaping
    report = build_report([])
    page = render_html(report, title="<script>alert(1)</script>")
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
