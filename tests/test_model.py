from __future__ import annotations

from pyapi_evolve.model import (
    Change,
    ChangeSet,
    Param,
    Snapshot,
    Symbol,
    expected_bump_from_changes,
    is_violation,
    parse_version,
    version_bump,
)


def test_version_bump_levels():
    assert version_bump("1.0.0", "2.0.0") == "major"
    assert version_bump("1.0.0", "1.1.0") == "minor"
    assert version_bump("1.0.0", "1.0.1") == "patch"
    assert version_bump("1.0.0", "1.0.0") == "none"
    assert version_bump("v1.2.3", "1.2.4") == "patch"
    assert version_bump("not-a-version", "1.0.0") == "none"
    assert parse_version("v2.3.4").release == (2, 3, 4)
    assert parse_version("garbage") is None


def _ch(severity: str) -> Change:
    return Change(rule_id="R99", category="test", symbol="pkg.x", severity=severity)


def test_expected_bump_from_changes():
    assert expected_bump_from_changes([], from_version="1.0.0") == "patch"
    assert expected_bump_from_changes([_ch("INFO")], from_version="1.0.0") == "patch"
    assert (
        expected_bump_from_changes([_ch("COMPATIBLE")], from_version="1.0.0") == "minor"
    )
    assert (
        expected_bump_from_changes([_ch("DEPRECATION")], from_version="1.0.0") == "minor"
    )
    assert (
        expected_bump_from_changes(
            [_ch("COMPATIBLE"), _ch("BREAKING")], from_version="1.0.0"
        )
        == "major"
    )


def test_expected_bump_zero_major_policy():
    # 0.y.z with policy: breaking expects minor (allowed), additive is not flagged.
    assert (
        expected_bump_from_changes(
            [_ch("BREAKING")], from_version="0.3.0", zero_major_as_minor=True
        )
        == "minor"
    )
    assert (
        expected_bump_from_changes(
            [_ch("COMPATIBLE")], from_version="0.3.0", zero_major_as_minor=True
        )
        == "none"
    )
    # strict mode always expects a major bump for breaking changes.
    assert (
        expected_bump_from_changes(
            [_ch("BREAKING")], from_version="0.3.0", zero_major_as_minor=False
        )
        == "major"
    )


def test_violation_rank():
    assert is_violation("minor", "major")
    assert is_violation("patch", "minor")
    assert not is_violation("major", "major")
    assert not is_violation("minor", "minor")
    assert not is_violation("patch", "patch")
    assert not is_violation("patch", "none")


def test_snapshot_roundtrip(tmp_path):
    sym = Symbol(
        key="pkg.mod.f",
        kind="function",
        module="pkg.mod",
        qualname="f",
        name="f",
        params=[Param("x", "pos_or_kw", True, "1", "int")],
        returns="str",
        is_async=True,
        decorators=["staticmethod"],
        doc="Do things.",
        lineno=3,
        deprecated=True,
        deprecation_message="use g",
    )
    snap = Snapshot(
        project="demo",
        version="1.0.0",
        source_path="/tmp/src",
        backend="auto",
        extracted_at="2026-01-01T00:00:00Z",
        modules=["pkg", "pkg.mod"],
        symbols={sym.key: sym},
        parse_errors=[{"module": "pkg.bad", "path": "pkg/bad.py", "backend": "auto", "error": "x"}],
    )
    path = tmp_path / "snap.json"
    snap.save(path)
    loaded = Snapshot.load(path)
    assert loaded.project == "demo" and loaded.version == "1.0.0"
    assert loaded.modules == ["pkg", "pkg.mod"]
    got = loaded.symbols["pkg.mod.f"]
    assert got == sym
    assert loaded.stats()["public_symbols"] == 1
    assert loaded.stats()["private_symbols"] == 0
    assert loaded.parse_errors == snap.parse_errors
    # private symbols
    priv = Symbol(
        key="pkg.mod._hidden",
        kind="function",
        module="pkg.mod",
        qualname="_hidden",
        name="_hidden",
        is_public=False,
    )
    snap.symbols[priv.key] = priv
    assert len(snap.public_symbols()) == 1
    assert len(snap.private_symbols()) == 1
    assert snap.stats()["private_symbols"] == 1


def test_symbol_helpers():
    f = Symbol(
        key="pkg.f",
        kind="function",
        module="pkg",
        qualname="f",
        name="f",
        params=[Param("x", "pos_or_kw", True, "None", "int | None"), Param("y", "kwonly")],
    )
    assert f.param_names() == ["x", "y"]
    assert "x: int | None = None" in f.signature()
    assert f.signature().startswith("f(")
    assert not f.has_decorator("staticmethod")
    f.decorators = ["a.staticmethod"]
    assert f.has_decorator("staticmethod")


def test_changeset_roundtrip(tmp_path):
    cs = ChangeSet(
        project="demo",
        from_version="1.0.0",
        to_version="1.1.0",
        changes=[_ch("BREAKING"), _ch("COMPATIBLE")],
        actual_bump="minor",
        expected_bump="major",
        is_violation=True,
        internal={"added_private": 2, "removed_private": 1},
    )
    cs.recompute_summary()
    assert cs.summary["BREAKING"] == 1 and cs.summary["COMPATIBLE"] == 1
    assert len(cs.by_severity("COMPATIBLE")) == 1
    path = tmp_path / "diff.json"
    cs.save(path)
    loaded = ChangeSet.load(path)
    assert loaded.is_violation is True
    assert loaded.actual_bump == "minor" and loaded.expected_bump == "major"
    assert len(loaded.changes) == 2
    assert loaded.changes[0].rule_id == "R99"
    assert loaded.internal == {"added_private": 2, "removed_private": 1}
