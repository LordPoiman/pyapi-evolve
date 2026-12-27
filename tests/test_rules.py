from __future__ import annotations

import pytest

from pyapi_evolve.config import Config

F = "def f(a): pass\n"


def rules(cs):
    return [c.rule_id for c in cs.changes]


def find(cs, rule_id):
    return [c for c in cs.changes if c.rule_id == rule_id]


# ---------------------------------------------------------------------------
# R01 / R02 / R12 / R03 (engine-level)
# ---------------------------------------------------------------------------

def test_module_removed_and_added(pair):
    cs = pair(
        {"__init__.py": "", "extra.py": "def g(): pass\n"},
        {"__init__.py": ""},
        new_version="2.0.0",
    )
    r01 = find(cs, "R01")
    assert [(c.symbol, c.severity) for c in r01] == [("pkg.extra", "BREAKING")]
    assert any(c.rule_id == "R02" and c.symbol == "pkg.extra.g" for c in cs.changes)

    cs2 = pair(
        {"__init__.py": ""},
        {"__init__.py": "", "extra.py": "def g(): pass\n"},
        old_version="1.0.0",
        new_version="1.1.0",
    )
    assert any(c.rule_id == "R12" and c.symbol == "pkg.extra" and c.severity == "COMPATIBLE" for c in cs2.changes)
    assert any(c.rule_id == "R12" and c.symbol == "pkg.extra.g" for c in cs2.changes)


def test_removed_public_function_and_new_public_symbol(pair):
    cs = pair(
        {"__init__.py": "", "mod.py": "def old_api(x):\n    '''Old.'''\n    return x\n\ndef keep(): pass\n"},
        {"__init__.py": "", "mod.py": "def keep(): pass\n\ndef new_api(x):\n    '''New.'''\n    return x\n"},
        new_version="2.0.0",
    )
    r02 = find(cs, "R02")
    assert [c.symbol for c in r02] == ["pkg.mod.old_api"]
    assert r02[0].severity == "BREAKING" and r02[0].confidence == "high"
    assert r02[0].deprecated_before is False
    r12 = find(cs, "R12")
    assert [c.symbol for c in r12] == ["pkg.mod.new_api"]
    assert r12[0].severity == "COMPATIBLE"
    assert "R03" not in rules(cs)  # docstrings/signatures differ enough


def test_removed_from_all_is_breaking_removal(pair):
    old = {"__init__.py": "", "mod.py": '__all__ = ["a", "b"]\ndef a(): pass\ndef b(): pass\n'}
    new = {"__init__.py": "", "mod.py": '__all__ = ["a"]\ndef a(): pass\ndef b(): pass\n'}
    cs = pair(old, new)
    r02 = find(cs, "R02")
    assert [c.symbol for c in r02] == ["pkg.mod.b"]
    assert "now private" in r02[0].message
    assert not find(cs, "R12")


def test_deprecated_symbol_removal_sets_flag(pair):
    old = {
        "__init__.py": "",
        "mod.py": 'def old():\n    """.. deprecated:: 1.0"""\n',
    }
    new = {"__init__.py": "", "mod.py": ""}
    cs = pair(old, new, new_version="2.0.0")
    r02 = find(cs, "R02")
    assert len(r02) == 1 and r02[0].deprecated_before is True


def test_rename_detected_with_similarity(pair):
    old = {
        "__init__.py": "",
        "core.py": 'def compute_sum(values, scale=1):\n    """Compute the scaled sum of values."""\n    return sum(values) * scale\n',
    }
    new = {
        "__init__.py": "",
        "core.py": 'def compute_total(values, scale=1):\n    """Compute the scaled sum of values."""\n    return sum(values) * scale\n',
    }
    cs = pair(old, new, new_version="2.0.0")
    r03 = find(cs, "R03")
    assert len(r03) == 1
    change = r03[0]
    assert change.symbol == "pkg.core.compute_total"
    assert change.before["key"] == "pkg.core.compute_sum"
    assert change.severity == "BREAKING"
    assert change.evidence["score"] >= 0.9
    assert change.confidence == "high"
    assert not find(cs, "R02") and not find(cs, "R12")


def test_rename_not_detected_when_dissimilar(pair):
    old = {
        "__init__.py": "",
        "core.py": 'def alpha(a, b, c):\n    """Alpha helper."""\n    return a\n',
    }
    new = {
        "__init__.py": "",
        "core.py": 'def beta(x, y):\n    """Completely different purpose."""\n    return x\n',
    }
    cs = pair(old, new, new_version="2.0.0")
    assert not find(cs, "R03")
    assert [c.symbol for c in find(cs, "R02")] == ["pkg.core.alpha"]
    assert [c.symbol for c in find(cs, "R12")] == ["pkg.core.beta"]


def test_rename_not_detected_across_modules(pair):
    old = {"__init__.py": "", "a.py": 'def compute(x):\n    """Same doc."""\n    return x\n'}
    new = {"__init__.py": "", "b.py": 'def compute(x):\n    """Same doc."""\n    return x\n'}
    cs = pair(old, new, new_version="2.0.0")
    assert not find(cs, "R03")
    assert any(c.symbol == "pkg.a.compute" for c in find(cs, "R02"))
    assert any(c.symbol == "pkg.b.compute" for c in find(cs, "R12"))


def test_rename_detection_can_be_disabled(pair):
    old = {"__init__.py": "", "m.py": 'def aaa(x):\n    """Doc."""\n    return x\n'}
    new = {"__init__.py": "", "m.py": 'def bbb(x):\n    """Doc."""\n    return x\n'}
    cfg = Config(rename_detection=False)
    cs = pair(old, new, new_version="2.0.0", cfg=cfg)
    assert not find(cs, "R03")
    assert find(cs, "R02") and find(cs, "R12")


# ---------------------------------------------------------------------------
# Parameter rules: R04 - R07, R10, R13
# ---------------------------------------------------------------------------

def test_r04_param_removed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a, b, c=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a, c=1): pass\n"})
    r04 = find(cs, "R04")
    assert len(r04) == 1 and r04[0].severity == "BREAKING"
    assert "'b' was removed" in r04[0].message


def test_r04_kwonly_param_removed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a, *, b=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a): pass\n"})
    assert [c.rule_id for c in cs.changes] == ["R04"]


def test_r04_param_renamed_positional_or_keyword(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a, old=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a, new=1): pass\n"})
    r04 = find(cs, "R04")
    assert len(r04) == 1 and "renamed" in r04[0].message
    assert not find(cs, "R05") and not find(cs, "R13")


def test_r04_kwonly_param_renamed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a, *, old=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a, *, new=1): pass\n"})
    r04 = find(cs, "R04")
    assert len(r04) == 1 and "'old' -> 'new'" in r04[0].message


def test_posonly_and_vararg_renames_are_info_only(pair):
    cs = pair(
        {"__init__.py": "", "m.py": "def f(x, /, *args): pass\n"},
        {"__init__.py": "", "m.py": "def f(z, /, *items): pass\n"},
    )
    assert "R04" not in rules(cs)
    r14 = find(cs, "R14")
    assert len(r14) == 2 and all(c.severity == "INFO" for c in r14)


def test_r05_required_parameter_added(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b): pass\n"})
    r05 = find(cs, "R05")
    assert len(r05) == 1 and r05[0].severity == "BREAKING"
    assert "'b'" in r05[0].message


def test_r05_required_kwonly_parameter_added(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, *, flag): pass\n"})
    assert [c.rule_id for c in cs.changes] == ["R05"]


def test_r13_optional_parameter_added(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b=1): pass\n"})
    r13 = find(cs, "R13")
    assert len(r13) == 1 and r13[0].severity == "COMPATIBLE"
    assert "new optional parameter" in r13[0].message


@pytest.mark.parametrize(
    "new_sig, fragment",
    [
        ("def f(a, *, b=1): pass", "new optional parameter 'b'"),
        ("def f(a, *args): pass", "new optional parameter '*args'"),
        ("def f(a, **kwargs): pass", "new optional parameter '**kwargs'"),
        ("def f(a=1): pass", "became optional"),
    ],
)
def test_r13_various_compatible_signature_changes(pair, new_sig, fragment):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": new_sig + "\n"})
    r13 = find(cs, "R13")
    assert len(r13) == 1 and fragment in r13[0].message
    assert "R05" not in rules(cs)


def test_r06_default_removed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a): pass\n"})
    r06 = find(cs, "R06")
    assert len(r06) == 1 and r06[0].severity == "BREAKING"
    assert "became required" in r06[0].message


def test_r06_kwonly_default_removed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(*, a=1): pass\n"}, {"__init__.py": "", "m.py": "def f(*, a): pass\n"})
    assert [c.rule_id for c in cs.changes] == ["R06"]


def test_r07_narrowing_pos_or_kw_to_posonly(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1): pass\n"}, {"__init__.py": "", "m.py": "def f(a=1, /): pass\n"})
    r07 = find(cs, "R07")
    assert len(r07) == 1 and r07[0].severity == "BREAKING"
    assert "narrowed" in r07[0].message


def test_r07_narrowing_pos_or_kw_to_kwonly(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1): pass\n"}, {"__init__.py": "", "m.py": "def f(*, a=1): pass\n"})
    assert [c.rule_id for c in cs.changes] == ["R07"]


def test_r07_posonly_to_kwonly_is_breaking(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1, /): pass\n"}, {"__init__.py": "", "m.py": "def f(*, a=1): pass\n"})
    assert [c.rule_id for c in cs.changes] == ["R07"]


def test_r13_widening_kinds_is_compatible(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1, /): pass\n"}, {"__init__.py": "", "m.py": "def f(a=1): pass\n"})
    r13 = find(cs, "R13")
    assert len(r13) == 1 and "widened" in r13[0].message
    assert "R07" not in rules(cs)


def test_r10_default_value_changed(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(x=1): pass\n"}, {"__init__.py": "", "m.py": "def f(x=2): pass\n"})
    r10 = find(cs, "R10")
    assert len(r10) == 1
    assert r10[0].severity == "BREAKING" and r10[0].confidence == "medium"
    assert "1 -> 2" in r10[0].message or "'1' -> '2'" in r10[0].message


def test_r10_equivalent_default_literal_is_not_reported(pair):
    cs = pair({"__init__.py": "", "m.py": 'def f(x="a"): pass\n'}, {"__init__.py": "", "m.py": "def f(x='a'): pass\n"})
    assert cs.changes == []


def test_class_constructor_signature_changes(pair):
    old = {"__init__.py": "", "m.py": "class C:\n    def __init__(self, host, port=80): pass\n"}
    new = {"__init__.py": "", "m.py": "class C:\n    def __init__(self, host, port=80, *, verify=True): pass\n"}
    cs = pair(old, new)
    r13 = find(cs, "R13")
    assert len(r13) == 1 and r13[0].symbol == "pkg.m.C" and "verify" in r13[0].message
    # __init__ itself is not duplicated as a method symbol
    assert not any(c.symbol.endswith(".__init__") for c in cs.changes)


# ---------------------------------------------------------------------------
# R08 calling conventions
# ---------------------------------------------------------------------------

def test_r08_async_flip(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a=1): pass\n"}, {"__init__.py": "", "m.py": "async def f(a=1): pass\n"})
    r08 = find(cs, "R08")
    assert len(r08) == 1 and "sync and async" in r08[0].message


def test_r08_property_to_method(pair):
    old = {"__init__.py": "", "m.py": "class C:\n    @property\n    def x(self):\n        return 1\n"}
    new = {"__init__.py": "", "m.py": "class C:\n    def x(self):\n        return 1\n"}
    cs = pair(old, new)
    assert [c.rule_id for c in cs.changes] == ["R08"]


def test_r08_method_to_property(pair):
    old = {"__init__.py": "", "m.py": "class C:\n    def x(self):\n        return 1\n"}
    new = {"__init__.py": "", "m.py": "class C:\n    @property\n    def x(self):\n        return 1\n"}
    cs = pair(old, new)
    assert [c.rule_id for c in cs.changes] == ["R08"]


def test_r08_staticmethod_to_classmethod_no_param_noise(pair):
    old = {"__init__.py": "", "m.py": "class C:\n    @staticmethod\n    def f(x): pass\n"}
    new = {"__init__.py": "", "m.py": "class C:\n    @classmethod\n    def f(cls, x): pass\n"}
    cs = pair(old, new, old_version="1.0.0", new_version="2.0.0")
    assert [c.rule_id for c in cs.changes] == ["R08"]


# ---------------------------------------------------------------------------
# R09, R11, R14
# ---------------------------------------------------------------------------

def test_r09_base_removed(pair):
    cs = pair(
        {"__init__.py": "", "m.py": "class C(Base, Mixin): pass\n"},
        {"__init__.py": "", "m.py": "class C(Mixin): pass\n"},
    )
    r09 = find(cs, "R09")
    assert len(r09) == 1 and r09[0].severity == "BREAKING"
    assert r09[0].confidence == "medium" and "Base" in r09[0].message


def test_r09_base_added_is_not_breaking(pair):
    cs = pair({"__init__.py": "", "m.py": "class C: pass\n"}, {"__init__.py": "", "m.py": "class C(Base): pass\n"})
    assert cs.changes == []


def test_r11_new_deprecation_warning(pair):
    old = {"__init__.py": "", "m.py": "def f(a=1):\n    return a\n"}
    new = {
        "__init__.py": "",
        "m.py": 'import warnings\ndef f(a=1):\n    warnings.warn("use g", DeprecationWarning)\n    return a\n',
    }
    cs = pair(old, new)
    r11 = find(cs, "R11")
    assert len(r11) == 1
    assert r11[0].severity == "DEPRECATION" and r11[0].symbol == "pkg.m.f"
    assert r11[0].evidence["message"] == "use g"


def test_r11_docstring_and_decorator_deprecation(pair):
    old = {"__init__.py": "", "m.py": "def f():\n    pass\n\ndef g():\n    pass\n"}
    new = {
        "__init__.py": "",
        "m.py": 'from deprecated import deprecated\n\n@deprecated("use h")\ndef f():\n    pass\n\ndef g():\n    """.. deprecated:: 2.0"""\n',
    }
    cs = pair(old, new)
    assert sorted(c.symbol for c in find(cs, "R11")) == ["pkg.m.f", "pkg.m.g"]


def test_r11_not_emitted_when_already_deprecated(pair):
    src = 'import warnings\ndef f():\n    warnings.warn("old", DeprecationWarning)\n'
    cs = pair({"__init__.py": "", "m.py": src}, {"__init__.py": "", "m.py": src + "\n# comment only\n"})
    assert cs.changes == []


def test_r14_annotation_changes(pair):
    old = {"__init__.py": "", "m.py": "def f(x: int) -> int:\n    return x\n"}
    new = {"__init__.py": "", "m.py": "def f(x: str) -> str:\n    return x\n"}
    cs = pair(old, new)
    r14 = find(cs, "R14")
    assert len(r14) == 1 and r14[0].severity == "INFO"
    diffs = {d["param"]: d for d in r14[0].evidence["diffs"]}
    assert diffs["x"] == {"param": "x", "before": "int", "after": "str"}
    assert diffs["<return>"] == {"param": "<return>", "before": "int", "after": "str"}
    assert "BREAKING" not in [c.severity for c in cs.changes]


def test_r14_equivalent_annotation_formatting_ignored(pair):
    old = {"__init__.py": "", "m.py": "from typing import List\ndef f(x: List[int]) -> int: pass\n"}
    new = {"__init__.py": "", "m.py": "from typing import List\ndef f(x: List[ int ]) -> int: pass\n"}
    cs = pair(old, new)
    assert cs.changes == []


# ---------------------------------------------------------------------------
# Internal churn & no-change cases
# ---------------------------------------------------------------------------

def test_internal_private_churn_counted_not_listed(pair):
    old = {"__init__.py": "", "m.py": "def f(): pass\ndef _secret(): pass\n"}
    new = {"__init__.py": "", "m.py": "def f(): pass\ndef _new_private(): pass\n"}
    cs = pair(old, new)
    assert cs.changes == []
    assert cs.internal == {"added_private": 1, "removed_private": 1}
    assert cs.summary["INTERNAL"] == 2


def test_unchanged_sources_produce_no_changes(pair):
    src = 'def f(a, b: int = 2) -> str:\n    """Doc."""\n    return str(a)\n'
    cs = pair(
        {"__init__.py": "", "m.py": src},
        {"__init__.py": "", "m.py": src + "\n# trailing comment\n"},
        new_version="1.0.1",
    )
    assert cs.changes == []
    assert cs.summary["BREAKING"] == 0
    assert cs.actual_bump == "patch" and cs.expected_bump == "patch"
    assert cs.is_violation is False


# ---------------------------------------------------------------------------
# SemVer reconciliation
# ---------------------------------------------------------------------------

def test_semver_breaking_in_minor_is_violation(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b): pass\n"}, old_version="1.0.0", new_version="1.1.0")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("minor", "major", True)


def test_semver_breaking_in_major_is_ok(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b): pass\n"}, old_version="1.0.0", new_version="2.0.0")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("major", "major", False)


def test_semver_compatible_in_patch_is_violation(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b=1): pass\n"}, old_version="1.0.0", new_version="1.0.1")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("patch", "minor", True)


def test_semver_compatible_in_minor_is_ok(pair):
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b=1): pass\n"}, old_version="1.0.0", new_version="1.1.0")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("minor", "minor", False)


def test_semver_deprecation_only_in_minor_ok(pair):
    old = {"__init__.py": "", "m.py": "def f(a): pass\n"}
    new = {"__init__.py": "", "m.py": 'def f(a):\n    """.. deprecated:: 1.1"""\n'}
    cs = pair(old, new, old_version="1.0.0", new_version="1.1.0")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("minor", "minor", False)


def test_semver_zero_major_policy(pair):
    # 0.1.0 -> 0.2.0 with a breaking change is allowed under the default policy
    cs = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b): pass\n"}, old_version="0.1.0", new_version="0.2.0")
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("minor", "minor", False)

    # ... but a breaking change in a 0.x patch release is still flagged
    cs2 = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b): pass\n"}, old_version="0.1.0", new_version="0.1.1")
    assert (cs2.actual_bump, cs2.expected_bump, cs2.is_violation) == ("patch", "minor", True)

    # ... and compatible additions in a 0.x patch are not flagged either
    cs3 = pair({"__init__.py": "", "m.py": "def f(a): pass\n"}, {"__init__.py": "", "m.py": "def f(a, b=1): pass\n"}, old_version="0.1.0", new_version="0.1.1")
    assert (cs3.actual_bump, cs3.expected_bump, cs3.is_violation) == ("patch", "none", False)


def test_semver_strict_mode_for_zero_major(pair):
    cfg = Config(zero_major_as_minor=False)
    cs = pair(
        {"__init__.py": "", "m.py": "def f(a): pass\n"},
        {"__init__.py": "", "m.py": "def f(a, b): pass\n"},
        old_version="0.1.0",
        new_version="0.2.0",
        cfg=cfg,
    )
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("minor", "major", True)
    assert cs.zero_major_as_minor is False


def test_non_breaking_changes_never_violate_except_additive_in_patch_1x(pair):
    # only INFO changes in a patch release -> expected PATCH, not a violation
    cs = pair(
        {"__init__.py": "", "m.py": "def f(x: int): pass\n"},
        {"__init__.py": "", "m.py": "def f(x: str): pass\n"},
        old_version="1.0.0",
        new_version="1.0.1",
    )
    assert [c.rule_id for c in cs.changes] == ["R14"]
    assert (cs.actual_bump, cs.expected_bump, cs.is_violation) == ("patch", "patch", False)


def test_implicit_object_base_is_not_a_breaking_change(pair):
    cs = pair(
        {"__init__.py": "", "m.py": "class A(object): pass\nclass B(Base, object): pass\n"},
        {"__init__.py": "", "m.py": "class A: pass\nclass B(Base): pass\n"},
    )
    assert cs.changes == []


def test_inheritance_avoids_false_breaking_reports(pair):
    base = (
        "class Base:\n"
        "    def __init__(self, a, b=1): pass\n"
        "    def run(self, x): pass\n"
    )
    old = {"__init__.py": "", "m.py": base + "class C(Base):\n    pass\n"}
    new = {
        "__init__.py": "",
        "m.py": base + "class Mid(Base):\n    pass\nclass C(Mid):\n    pass\n",
    }
    cs = pair(old, new)
    assert {c.rule_id for c in cs.changes} == {"R12"}
    assert {c.symbol for c in cs.changes} == {"pkg.m.Mid"}


def test_inherited_member_changes_are_reported_once_at_defining_class(pair):
    base_old = "class Base:\n    def run(self, x): pass\n"
    base_new = "class Base:\n    def run(self, x, y): pass\n"
    old = {"__init__.py": "", "m.py": base_old + "class C(Base):\n    pass\n"}
    new = {"__init__.py": "", "m.py": base_new + "class C(Base):\n    pass\n"}
    cs = pair(old, new)
    r05 = find(cs, "R05")
    assert [c.symbol for c in r05] == ["pkg.m.Base.run"]
    assert not find(cs, "R12") and not find(cs, "R02")


def test_inherited_method_removed_from_base_reported_once(pair):
    old = {
        "__init__.py": "",
        "m.py": "class Base:\n    def run(self, x): pass\nclass C(Base):\n    pass\n",
    }
    new = {
        "__init__.py": "",
        "m.py": "class Base:\n    pass\nclass C(Base):\n    pass\n",
    }
    cs = pair(old, new, new_version="2.0.0")
    r02 = find(cs, "R02")
    assert [c.symbol for c in r02] == ["pkg.m.Base.run"]
    assert "pkg.m.C.run" not in [c.symbol for c in cs.changes]


def test_inherited_method_added_to_base_reported_once(pair):
    old = {
        "__init__.py": "",
        "m.py": "class Base:\n    pass\nclass C(Base):\n    pass\n",
    }
    new = {
        "__init__.py": "",
        "m.py": "class Base:\n    def run(self, x): pass\nclass C(Base):\n    pass\n",
    }
    cs = pair(old, new)
    r12 = find(cs, "R12")
    assert [c.symbol for c in r12] == ["pkg.m.Base.run"]
    assert not find(cs, "R02")


def test_removing_private_base_class_is_not_r09(pair):
    cs = pair(
        {"__init__.py": "", "m.py": "class _Internal:\n    pass\nclass C(_Internal):\n    pass\n"},
        {"__init__.py": "", "m.py": "class C:\n    pass\n"},
        old_version="1.0.0",
        new_version="2.0.0",
    )
    assert not find(cs, "R09")
    assert cs.changes == []


def test_cross_module_inheritance_keeps_public_methods(pair):
    old = {
        "__init__.py": "",
        "base.py": "class Scaffold:\n    def route(self, rule): pass\n",
        "app.py": "from .base import Scaffold\nclass App(Scaffold):\n    pass\n",
    }
    new = {
        "__init__.py": "",
        "base.py": "class Scaffold:\n    def route(self, rule, **options): pass\n",
        "app.py": "from .base import Scaffold\nclass App(Scaffold):\n    pass\n",
    }
    cs = pair(old, new)
    # App.route is inherited on both sides: only the defining class reports R13
    r13 = find(cs, "R13")
    assert [c.symbol for c in r13] == ["pkg.base.Scaffold.route"]
    assert not find(cs, "R02")
