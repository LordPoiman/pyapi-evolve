"""Reproduce the corpus benchmark: fetch -> collect -> report.

Usage (after ``pip install -e .``):
    python scripts/run_benchmark.py --corpus data/corpus --snapshots snapshots --reports reports
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pyapi_evolve.config import Config  # noqa: E402
from pyapi_evolve.extract import extract_snapshot  # noqa: E402
from pyapi_evolve.history.sdist_source import load_corpus  # noqa: E402
from pyapi_evolve.report import build_report, generate_reports, load_snapshots  # noqa: E402


def find_extracted(corpus_dir: Path, project: str, version: str) -> Path | None:
    vdir = corpus_dir / project / "versions" / version
    marker = vdir / ".fetched.json"
    if marker.exists():
        info = json.loads(marker.read_text(encoding="utf-8"))
        root = vdir / info.get("root", ".")
        if root.exists():
            return root
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", default="corpus.toml")
    ap.add_argument("--corpus", default="data/corpus")
    ap.add_argument("--snapshots", default="snapshots")
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--config", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--no-charts", action="store_true")
    ap.add_argument("--no-fetch", action="store_true", help="skip fetching missing versions")
    args = ap.parse_args(argv)

    cfg = Config.load(args.config) if args.config else Config()
    manifest = load_corpus(args.manifest)
    corpus_dir = Path(args.corpus)
    snap_dir = Path(args.snapshots)
    reports_dir = Path(args.reports)

    timing_rows: list[dict] = []
    total_versions = 0
    failures = 0
    t_start = time.perf_counter()

    for project, versions in manifest.items():
        for version in versions:
            total_versions += 1
            root = find_extracted(corpus_dir, project, version)
            if root is None:
                if args.no_fetch:
                    print(f"SKIP {project} {version}: not fetched")
                    failures += 1
                    continue
                from pyapi_evolve.history.sdist_source import fetch_sdist

                try:
                    root = fetch_sdist(project, version, corpus_dir)
                except Exception as exc:  # pragma: no cover - network
                    print(f"FAIL {project} {version}: {exc}")
                    failures += 1
                    continue
            t0 = time.perf_counter()
            snap = extract_snapshot(root, project, version, cfg)
            elapsed = time.perf_counter() - t0
            snap.save(snap_dir / project / f"{version}.json")
            st = snap.stats()
            timing_rows.append(
                {
                    "project": project,
                    "version": version,
                    "seconds": round(elapsed, 3),
                    "modules": st["modules"],
                    "public_symbols": st["public_symbols"],
                    "private_symbols": st["private_symbols"],
                    "parse_errors": st["parse_errors"],
                }
            )
            print(
                f"{project:9s} {version:8s} {elapsed:6.2f}s modules={st['modules']:3d} "
                f"public={st['public_symbols']:5d} errors={st['parse_errors']}"
            )

    snapshots = load_snapshots(snap_dir)
    report = build_report(snapshots, cfg)
    outputs = generate_reports(
        report,
        reports_dir,
        title=args.title or "PyApiEvolve 开源库 API 演化分析报告",
        charts=not args.no_charts,
    )

    reports_dir.mkdir(parents=True, exist_ok=True)
    timings_csv = reports_dir / "timings.csv"
    with open(timings_csv, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "project",
                "version",
                "seconds",
                "modules",
                "public_symbols",
                "private_symbols",
                "parse_errors",
            ],
        )
        writer.writeheader()
        writer.writerows(timing_rows)

    total_time = time.perf_counter() - t_start
    summary = {
        "projects": len(report.projects),
        "versions": total_versions,
        "transitions": report.total_transitions,
        "violations": report.total_violations,
        "failures": failures,
        "total_seconds": round(total_time, 2),
        "extraction_seconds": round(sum(r["seconds"] for r in timing_rows), 2),
        "reports": {
            "markdown": str(outputs.markdown),
            "html": str(outputs.html),
            "csv": str(outputs.csv),
            "changes": str(outputs.changes),
        },
    }
    (reports_dir / "run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
