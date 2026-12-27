from __future__ import annotations

import json

from pyapi_evolve.cli import main

from conftest import write_package


def _make_src(tmp_path, name, files):
    root = write_package(tmp_path / name, files)
    return str(root)


def test_cli_collect_diff_report(tmp_path, capsys):
    src1 = _make_src(tmp_path, "v1", {"m.py": "def f(a=1):\n    return a\n"})
    src2 = _make_src(tmp_path, "v2", {"m.py": "def f(a=1, b=None):\n    return a\n"})
    snaps = tmp_path / "snaps"

    rc = main(["collect", src1, "--project", "demo", "--version", "1.0.0", "-o", str(snaps)])
    assert rc == 0
    s1 = snaps / "demo" / "1.0.0.json"
    assert s1.exists()
    out = capsys.readouterr().out
    assert "snapshot saved" in out and "public_symbols=1" in out

    rc = main(["collect", src2, "--project", "demo", "--version", "1.1.0", "-o", str(snaps)])
    assert rc == 0
    s2 = snaps / "demo" / "1.1.0.json"

    # diff -> markdown on stdout
    rc = main(["diff", str(s1), str(s2)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "# API diff: demo 1.0.0 → 1.1.0" in out
    assert "R13" in out and "verdict = `OK`" in out

    # diff -> json file
    dpath = tmp_path / "diff.json"
    rc = main(["diff", str(s1), str(s2), "-o", str(dpath)])
    assert rc == 0
    data = json.loads(dpath.read_text(encoding="utf-8"))
    assert data["project"] == "demo" and data["is_violation"] is False
    assert data["summary"]["COMPATIBLE"] == 1

    # report
    report_dir = tmp_path / "reports"
    rc = main(["report", str(snaps), "-o", str(report_dir), "--no-charts", "--title", "Demo Report"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "report generated" in out and "1 violations" not in out and "0 violations" in out
    assert (report_dir / "report.md").exists()
    assert (report_dir / "index.html").exists()
    assert (report_dir / "metrics.csv").exists()
    assert (report_dir / "changes.json").exists()
    assert "Demo Report" in (report_dir / "report.md").read_text(encoding="utf-8")


def test_cli_collect_exact_json_path_and_ast_backend(tmp_path, capsys):
    src = _make_src(tmp_path, "v1", {"m.py": "def f(x: int) -> int:\n    return x\n"})
    out_file = tmp_path / "custom" / "snap.json"
    rc = main(
        ["collect", src, "--project", "demo", "--version", "1.0.0", "-o", str(out_file), "--backend", "ast"]
    )
    assert rc == 0 and out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["backend"] == "ast"
    assert "pkg.m.f" in data["symbols"]


def test_cli_report_requires_snapshots(tmp_path, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main(["report", str(empty)]) == 1
    assert "no snapshot JSON files" in capsys.readouterr().err
    assert main(["report", str(tmp_path / "missing")]) == 2
    assert "not found" in capsys.readouterr().err


def test_cli_error_handling(tmp_path, capsys):
    assert main(["collect", str(tmp_path / "nope"), "--project", "x", "--version", "1"]) == 2
    assert "not found" in capsys.readouterr().err
    assert main(["diff", str(tmp_path / "a.json"), str(tmp_path / "b.json")]) == 2
    assert main(["corpus", "fetch", str(tmp_path / "no.toml")]) == 2
    assert "not found" in capsys.readouterr().err


def test_cli_corpus_fetch_manifest(tmp_path, capsys, monkeypatch):
    from pyapi_evolve import cli as cli_module

    calls = []

    def fake_fetch_corpus(projects, out_dir, *, index_url=None, limit=None):
        calls.append((dict(projects), str(out_dir), index_url, limit))
        return [
            {"project": p, "version": v, "path": f"{out_dir}/{p}/{v}", "status": "ok"}
            for p, vs in projects.items()
            for v in vs
        ]

    monkeypatch.setattr(cli_module, "fetch_corpus", fake_fetch_corpus)
    manifest = tmp_path / "corpus.toml"
    manifest.write_text(
        '[projects]\nrequests = ["2.31.0", "2.32.0"]\nclick = ["8.0.0"]\n', encoding="utf-8"
    )
    out_dir = tmp_path / "corpus"
    rc = main(
        ["corpus", "fetch", str(manifest), "-o", str(out_dir), "--project", "click", "--max-versions", "1", "--index-url", "http://mirror.test/pypi"]
    )
    assert rc == 0
    assert calls == [({"click": ["8.0.0"]}, str(out_dir), "http://mirror.test/pypi", None)]
    out = capsys.readouterr().out
    assert "ok   click 8.0.0" in out
    saved = json.loads((out_dir / "fetch_results.json").read_text(encoding="utf-8"))
    assert saved[0]["project"] == "click"


def test_cli_corpus_fetch_failure_exit_code(tmp_path, capsys, monkeypatch):
    from pyapi_evolve import cli as cli_module

    def fake_fetch_corpus(projects, out_dir, *, index_url=None, limit=None):
        return [{"project": "x", "version": "1.0", "path": "", "status": "error: boom"}]

    monkeypatch.setattr(cli_module, "fetch_corpus", fake_fetch_corpus)
    manifest = tmp_path / "corpus.toml"
    manifest.write_text('[projects]\nx = ["1.0"]\n', encoding="utf-8")
    rc = main(["corpus", "fetch", str(manifest), "-o", str(tmp_path / "c")])
    assert rc == 1
    assert "FAIL x 1.0" in capsys.readouterr().err
