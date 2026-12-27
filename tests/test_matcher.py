from __future__ import annotations

import pytest

from pyapi_evolve.diff.matcher import detect_renames, similarity
from pyapi_evolve.model import Param, Symbol


def fn(module: str, name: str, params=None, doc=None, kind="function") -> Symbol:
    qual = name
    if kind in ("method", "property"):
        qual = f"{module.split('.')[-1].upper()}.{name}"
    return Symbol(
        key=f"{module}.{qual}",
        kind=kind,
        module=module,
        qualname=qual,
        name=name,
        params=params or [],
        doc=doc,
    )


def test_similarity_identical_symbols_is_one():
    a = fn("pkg.m", "f", [Param("x", "pos_or_kw"), Param("y", "pos_or_kw", True, "1")], "Doc.")
    b = fn("pkg.m", "g", [Param("x", "pos_or_kw"), Param("y", "pos_or_kw", True, "1")], "Doc.")
    score, details = similarity(a, b)
    assert score == 1.0
    assert details == {"param_jaccard": 1.0, "sig_ratio": 1.0, "doc_ratio": 1.0}


def test_similarity_partial_parameters():
    a = fn("pkg.m", "f", [Param("x", "pos_or_kw"), Param("y", "pos_or_kw")], "Doc.")
    b = fn("pkg.m", "g", [Param("x", "pos_or_kw"), Param("z", "pos_or_kw")], "Doc.")
    score, details = similarity(a, b)
    assert details["param_jaccard"] == pytest.approx(1 / 3, abs=1e-4)
    assert details["doc_ratio"] == 1.0
    assert 0.6 < score < 0.8


def test_detect_renames_basic():
    removed = {"pkg.m.old": fn("pkg.m", "old", [Param("x", "pos_or_kw")], "Shared doc.")}
    added = {"pkg.m.new": fn("pkg.m", "new", [Param("x", "pos_or_kw")], "Shared doc.")}
    pairs = detect_renames(removed, added, threshold=0.7)
    assert len(pairs) == 1
    assert pairs[0].old.key == "pkg.m.old" and pairs[0].new.key == "pkg.m.new"
    assert pairs[0].score == 1.0


def test_detect_renames_threshold():
    removed = {"pkg.m.old": fn("pkg.m", "old", [Param("x", "pos_or_kw")], "Alpha utility.")}
    added = {"pkg.m.new": fn("pkg.m", "new", [Param("x", "pos_or_kw")], "Zeta handler.")}
    # Same signature but unrelated docs: blocked by the doc-similarity guard.
    assert detect_renames(removed, added, threshold=0.7) == []
    # When no docs exist, identical params are enough at 0.7.
    removed2 = {"pkg.m.old": fn("pkg.m", "old", [Param("x", "pos_or_kw")])}
    added2 = {"pkg.m.new": fn("pkg.m", "new", [Param("x", "pos_or_kw")])}
    assert len(detect_renames(removed2, added2, threshold=0.7)) == 1
    assert detect_renames(removed2, added2, threshold=0.95) == []


def test_docs_mismatch_guard_blocks_signature_only_rename():
    removed = {"pkg.m.old": fn("pkg.m", "old", [Param("x", "pos_or_kw")], "Alpha helper.")}
    added = {"pkg.m.new": fn("pkg.m", "new", [Param("x", "pos_or_kw")], "Completely different.")}
    assert detect_renames(removed, added, threshold=0.5) == []


def test_attributes_and_reexports_are_never_rename_candidates():
    old = Symbol(key="pkg.m.OLD", kind="attribute", module="pkg.m", qualname="OLD", name="OLD")
    new = Symbol(key="pkg.m.NEW", kind="attribute", module="pkg.m", qualname="NEW", name="NEW")
    assert detect_renames({"pkg.m.OLD": old}, {"pkg.m.NEW": new}, threshold=0.0) == []


def test_different_kinds_are_not_paired():
    removed = {"pkg.m.old": fn("pkg.m", "old", [Param("x", "pos_or_kw")], "Doc.")}
    added = {
        "pkg.m.new": Symbol(
            key="pkg.m.new",
            kind="class",
            module="pkg.m",
            qualname="new",
            name="new",
            params=[Param("x", "pos_or_kw")],
            doc="Doc.",
        )
    }
    assert detect_renames(removed, added, threshold=0.7) == []


def test_methods_must_share_class_scope():
    old = fn("pkg.m.A", "run", [Param("x", "pos_or_kw")], "Run the job.", kind="method")
    new = fn("pkg.m.B", "run", [Param("x", "pos_or_kw")], "Run the job.", kind="method")
    assert detect_renames({old.key: old}, {new.key: new}, threshold=0.7) == []


def test_greedy_pairing_uses_each_symbol_once():
    removed = {
        "pkg.m.a1": fn("pkg.m", "a1", [Param("x", "pos_or_kw")], "Shared doc."),
        "pkg.m.a2": fn("pkg.m", "a2", [Param("x", "pos_or_kw")], "Shared doc."),
    }
    added = {"pkg.m.b": fn("pkg.m", "b", [Param("x", "pos_or_kw")], "Shared doc.")}
    pairs = detect_renames(removed, added, threshold=0.7)
    assert len(pairs) == 1
    assert pairs[0].new.key == "pkg.m.b"
