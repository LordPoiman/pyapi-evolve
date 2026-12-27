"""Command-line interface for PyApiEvolve."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .config import Config
from .diff import diff_snapshots
from .extract import extract_snapshot
from .history.sdist_source import fetch_corpus, load_corpus
from .model import Snapshot
from .report import DEFAULT_TITLE, build_report, generate_reports, load_snapshots
from .report.render_md import render_changeset_markdown


def _load_config(path: str | None) -> Config:
    return Config.load(path) if path else Config()


def cmd_collect(args: argparse.Namespace) -> int:
    cfg = _load_config(args.config)
    if args.backend:
        cfg.backend = args.backend
    try:
        snapshot = extract_snapshot(args.source, args.project, args.pkg_version, cfg)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.out is None:
        out_path = Path("snapshots") / args.project / f"{args.pkg_version}.json"
    else:
        out = Path(args.out)
        out_path = out if out.suffix.lower() == ".json" else out / args.project / f"{args.pkg_version}.json"
    snapshot.save(out_path)
    st = snapshot.stats()
    print(f"snapshot saved: {out_path}")
    print(
        f"project={snapshot.project} version={snapshot.version} modules={st['modules']} "
        f"public_symbols={st['public_symbols']} private_symbols={st['private_symbols']} "
        f"parse_errors={st['parse_errors']}"
    )
    if snapshot.parse_errors:
        for err in snapshot.parse_errors[:3]:
            print(f"  parse error: {err['module']} ({err['path']}): {err['error'][:160]}")
        if len(snapshot.parse_errors) > 3:
            print(f"  ... and {len(snapshot.parse_errors) - 3} more parse errors")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    try:
        old = Snapshot.load(args.old)
        new = Snapshot.load(args.new)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    cfg = _load_config(args.config)
    cs = diff_snapshots(old, new, cfg)

    fmt = args.format
    if fmt is None:
        fmt = "json" if (args.out and str(args.out).lower().endswith(".json")) else "md"
    if fmt == "json":
        text = json.dumps(cs.to_dict(), ensure_ascii=False, indent=2)
    else:
        text = render_changeset_markdown(cs)

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"diff written: {out}")
    else:
        print(text)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    root = Path(args.snapshots)
    if not root.exists():
        print(f"error: snapshots directory not found: {root}", file=sys.stderr)
        return 2
    cfg = _load_config(args.config)
    snapshots = load_snapshots(root)
    if not snapshots:
        print(f"error: no snapshot JSON files found under {root}", file=sys.stderr)
        return 1
    report = build_report(snapshots, cfg)
    outputs = generate_reports(
        report,
        args.out or "reports",
        title=args.title or DEFAULT_TITLE,
        charts=not args.no_charts,
    )
    print(
        f"report generated: {outputs.out_dir} "
        f"({len(report.projects)} projects, {report.total_versions} versions, "
        f"{report.total_transitions} transitions, {report.total_violations} violations)"
    )
    print(f"  markdown: {outputs.markdown}")
    print(f"  html:     {outputs.html}")
    print(f"  csv:      {outputs.csv}")
    print(f"  changes:  {outputs.changes}")
    return 0


def cmd_corpus_fetch(args: argparse.Namespace) -> int:
    manifest = Path(args.manifest)
    if not manifest.exists():
        print(f"error: corpus manifest not found: {manifest}", file=sys.stderr)
        return 2
    cfg = _load_config(args.config)
    projects = load_corpus(manifest)
    if args.project:
        wanted = set(args.project)
        projects = {k: v for k, v in projects.items() if k in wanted}
    if not projects:
        print("error: no projects selected", file=sys.stderr)
        return 1

    out_dir = Path(args.out or "data/corpus")
    results: list[dict[str, str]] = []
    failures = 0
    for project, versions in projects.items():
        version_list = versions
        if args.max_versions:
            version_list = version_list[: args.max_versions]
        sub = fetch_corpus(
            {project: version_list},
            out_dir,
            index_url=args.index_url or cfg.index_url,
            limit=args.limit,
        )
        results.extend(sub)
        for item in sub:
            if item["status"] == "ok":
                print(f"ok   {item['project']} {item['version']} -> {item['path']}")
            else:
                failures += 1
                print(f"FAIL {item['project']} {item['version']}: {item['status']}", file=sys.stderr)
        if args.limit:
            break
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "fetch_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"corpus fetch finished: {len(results)} entries, {failures} failures, saved to {out_dir / 'fetch_results.json'}")
    return 0 if failures == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyapievolve",
        description="API evolution and breaking-change analyzer for Python open-source libraries.",
    )
    parser.add_argument("--version", action="version", version=f"pyapievolve {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # collect
    p = sub.add_parser("collect", help="提取一个源码版本的 API 快照")
    p.add_argument("source", help="解压后的源码目录（支持 src 布局 / sdist 目录）")
    p.add_argument("--project", required=True, help="项目名称，例如 requests")
    p.add_argument("--version", dest="pkg_version", required=True, help="版本号，例如 2.31.0")
    p.add_argument("-o", "--out", default=None, help="输出 JSON 文件或目录（默认 snapshots/<project>/<version>.json）")
    p.add_argument("--config", default=None, help="TOML 配置文件")
    p.add_argument("--backend", choices=["auto", "libcst", "ast"], default=None)
    p.set_defaults(func=cmd_collect)

    # diff
    p = sub.add_parser("diff", help="比较两份快照并输出变更与 SemVer 对账结果")
    p.add_argument("old", help="旧版本快照 JSON")
    p.add_argument("new", help="新版本快照 JSON")
    p.add_argument("-o", "--out", default=None, help="输出文件（不指定则打印到标准输出）")
    p.add_argument("--format", choices=["md", "json"], default=None, help="输出格式（默认 md，*.json 输出路径时为 json）")
    p.add_argument("--config", default=None, help="TOML 配置文件")
    p.set_defaults(func=cmd_diff)

    # report
    p = sub.add_parser("report", help="聚合快照目录并生成 Markdown / HTML / CSV 报告")
    p.add_argument("snapshots", help="快照根目录")
    p.add_argument("-o", "--out", default="reports", help="输出目录（默认 reports/）")
    p.add_argument("--title", default=None, help="报告标题")
    p.add_argument("--no-charts", action="store_true", help="不生成图表")
    p.add_argument("--config", default=None, help="TOML 配置文件")
    p.set_defaults(func=cmd_report)

    # corpus
    p = sub.add_parser("corpus", help="语料管理")
    corpus_sub = p.add_subparsers(dest="corpus_command", required=True)
    f = corpus_sub.add_parser("fetch", help="按 corpus.toml 下载并缓存 PyPI sdist")
    f.add_argument("manifest", help="corpus.toml 路径")
    f.add_argument("-o", "--out", default="data/corpus", help="缓存目录（默认 data/corpus）")
    f.add_argument("--project", action="append", default=None, help="只抓取指定项目（可重复）")
    f.add_argument("--limit", type=int, default=None, help="总共最多抓取多少个版本")
    f.add_argument("--max-versions", type=int, default=None, help="每个项目最多抓取多少个版本")
    f.add_argument("--index-url", default=None, help="PyPI JSON API 基地址（默认配置中的镜像）")
    f.add_argument("--config", default=None, help="TOML 配置文件")
    f.set_defaults(func=cmd_corpus_fetch)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:  # pragma: no cover
        print("interrupted", file=sys.stderr)
        return 130
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
