from __future__ import annotations

import pytest

from pyapi_evolve.config import Config
from pyapi_evolve.extract import (
    discover_modules,
    extract_snapshot,
    normalize_root,
    parse_source_with_backend,
)
from pyapi_evolve.extract import ast_backend, libcst_backend
from pyapi_evolve.extract.common import finalize_symbols
from pyapi_evolve.extract.loader import is_public_module

from conftest import make_snapshot, write_package, write_tree

RICH_SOURCE = '''"""Demo module."""
from __future__ import annotations
from typing import overload
import warnings

__all__ = ["compute", "Client", "Exported", "CONST"]
from os.path import join as Exported

CONST: int = 1
_hidden_const = 2

@overload
def compute(x: int = 1) -> str: ...
@overload
def compute(x: str) -> str: ...
def compute(x=1, /, y: int = 2, *args: int, z=None, **kwargs: object) -> str:
    """Compute a value.

    More details here.
    """
    warnings.warn("compute is deprecated, use calc", DeprecationWarning)
    return str(x)


def _private_helper(a, b=2):
    return a + b


async def fetch(url: str) -> bytes:
    return b""


class Client:
    """A demo client."""
    attr: int = 3

    def __init__(self, host: str, port: int = 80):
        self.host = host

    @property
    def ready(self) -> bool:
        return True

    @ready.setter
    def ready(self, value: bool) -> None:
        pass

    @staticmethod
    def build(host: str) -> "Client":
        return Client(host)

    @classmethod
    def default(cls) -> "Client":
        return cls("localhost")

    async def send(self, path: str, *, timeout: float = 1.0) -> str:
        """Send a request."""
        return path

    def _internal(self):
        pass


class Legacy:
    """Deprecated helper.

    .. deprecated:: 0.9
    """
'''


def _symbols_by_backend(source: str):
    out = {}
    for be in ("libcst", "ast"):
        res, used, err = parse_source_with_backend(source, be)
        assert err is None and res is not None and used == be
        syms = finalize_symbols("pkg.mod", True, res.definitions, res.all_exports, Config())
        out[be] = {
            s.key: {**s.to_dict(), "lineno": None} for s in syms
        }
        out[be + "_exports"] = res.all_exports
    return out


def test_backend_parity_on_rich_source():
    data = _symbols_by_backend(RICH_SOURCE)
    assert data["libcst"] == data["ast"]
    assert data["libcst_exports"] == ["compute", "Client", "Exported", "CONST"]
    keys = set(data["libcst"])
    assert "pkg.mod.compute" in keys
    assert "pkg.mod.Client" in keys
    assert "pkg.mod.Client.ready" in keys
    assert "pkg.mod.Client.build" in keys
    assert "pkg.mod.Client.send" in keys
    assert "pkg.mod._private_helper" in keys
    assert "pkg.mod.Client._internal" not in keys  # private members are skipped
    assert "pkg.mod.Exported" in keys


def test_extraction_details_libcst():
    res, _, err = parse_source_with_backend(RICH_SOURCE, "libcst")
    assert err is None
    syms = {
        s.key: s
        for s in finalize_symbols("pkg.mod", True, res.definitions, res.all_exports, Config())
    }
    f = syms["pkg.mod.compute"]
    assert f.kind == "function" and f.is_public
    assert f.doc == "Compute a value."
    assert f.returns == "str"
    assert [(p.name, p.kind, p.has_default, p.default_repr) for p in f.params] == [
        ("x", "posonly", True, "1"),
        ("y", "pos_or_kw", True, "2"),
        ("*args", "vararg", False, None),
        ("z", "kwonly", True, "None"),
        ("**kwargs", "kwarg", False, None),
    ]
    assert f.params[1].annotation == "int"
    assert f.params[2].annotation == "int"
    assert f.params[4].annotation == "object"
    assert f.deprecated and f.deprecation_message == "compute is deprecated, use calc"
    assert not f.is_async

    client = syms["pkg.mod.Client"]
    assert client.kind == "class" and client.is_public
    assert [(p.name, p.kind) for p in client.params] == [("host", "pos_or_kw"), ("port", "pos_or_kw")]

    prop = syms["pkg.mod.Client.ready"]
    assert prop.kind == "property" and prop.params == []
    assert prop.decorators == ["property"]  # setter merged, setter not duplicated

    build = syms["pkg.mod.Client.build"]
    assert build.decorators == ["staticmethod"]
    assert [p.name for p in build.params] == ["host"]  # staticmethod keeps first param

    default = syms["pkg.mod.Client.default"]
    assert default.decorators == ["classmethod"]
    assert default.params == []  # cls dropped

    send = syms["pkg.mod.Client.send"]
    assert send.is_async and send.kind == "method"
    assert [p.name for p in send.params] == ["path", "timeout"]
    assert send.params[1].kind == "kwonly"

    fetch = syms["pkg.mod.fetch"]
    assert fetch.is_async and fetch.kind == "function"

    const = syms["pkg.mod.CONST"]
    assert const.kind == "attribute"
    hidden = syms["pkg.mod._hidden_const"]
    assert hidden.is_public is False
    assert syms["pkg.mod.Exported"].kind == "reexport"
    legacy = syms["pkg.mod.Legacy"]
    assert legacy.deprecated  # docstring marker
    assert syms["pkg.mod.compute"].lineno is not None


def test_all_restricts_public_api():
    source = '''
__all__ = ["public_fn"]
def public_fn(): pass
def other_fn(): pass
class Other: pass
'''
    res, _, _ = parse_source_with_backend(source, "ast")
    syms = {s.name: s for s in finalize_symbols("pkg.mod", True, res.definitions, res.all_exports, Config())}
    assert syms["public_fn"].is_public
    assert not syms["other_fn"].is_public
    assert not syms["Other"].is_public


def test_no_all_uses_underscore_rule():
    source = "def f(): pass\ndef _g(): pass\nclass C:\n    def m(self): pass\n    def _n(self): pass\n"
    res, _, _ = parse_source_with_backend(source, "ast")
    syms = {s.key: s for s in finalize_symbols("pkg.mod", True, res.definitions, None, Config())}
    assert syms["pkg.mod.f"].is_public
    assert not syms["pkg.mod._g"].is_public
    assert syms["pkg.mod.C.m"].is_public
    assert "pkg.mod.C._n" not in syms


def test_private_module_public_api_private():
    generated = "\n".join([f"def f{i}(): pass" for i in range(100)])
    res, _, _ = parse_source_with_backend(generated, "libcst")
    syms = finalize_symbols("pkg._internal", False, res.definitions, None, Config())
    assert all(not s.is_public for s in syms)
    # methods of private classes stay private
    res2, _, _ = parse_source_with_backend("class C:\n    def m(self): pass\n", "ast")
    syms2 = finalize_symbols("pkg._internal", False, res2.definitions, None, Config())
    assert all(not s.is_public for s in syms2)


def test_public_dunders_keep_selected_methods():
    src = """
class C:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def __init__(self): pass
    def __repr__(self): return "C"
"""
    res, _, _ = parse_source_with_backend(src, "libcst")
    syms = {s.key for s in finalize_symbols("pkg.mod", True, res.definitions, None, Config())}
    assert "pkg.mod.C.__enter__" in syms
    assert "pkg.mod.C.__exit__" in syms
    assert "pkg.mod.C.__repr__" in syms  # in default whitelist
    assert "pkg.mod.C.__init__" not in syms  # folded into class params


def test_deprecation_signals():
    src = '''
import warnings
from deprecated import deprecated

@deprecated("use new")
def a(): pass

def b():
    warnings.warn("b is deprecated", DeprecationWarning)

def c():
    warnings.warn("c is old", category=PendingDeprecationWarning)

def d():
    warnings.warn("not an API deprecation", UserWarning)

def e():
    """.. deprecated:: 1.0"""
'''
    res, _, _ = parse_source_with_backend(src, "ast")
    syms = {s.name: s for s in finalize_symbols("pkg.mod", True, res.definitions, None, Config())}
    assert syms["a"].deprecated
    assert syms["b"].deprecated and syms["b"].deprecation_message == "b is deprecated"
    assert syms["c"].deprecated
    assert not syms["d"].deprecated
    assert syms["e"].deprecated


def test_compound_statements_are_skipped():
    src = """
import sys
if sys.version_info >= (3, 8):
    def cond(): pass
try:
    def in_try(): pass
except Exception:
    pass
def top(): pass
"""
    res, _, _ = parse_source_with_backend(src, "libcst")
    names = {s.name for s in finalize_symbols("pkg.mod", True, res.definitions, None, Config())}
    assert names == {"top"}


def test_backend_fallback_auto(monkeypatch):
    def boom(source, is_package_init=False):
        raise RuntimeError("libcst unavailable")

    monkeypatch.setattr(libcst_backend, "parse_module", boom)
    res, used, err = parse_source_with_backend("def f(): pass\n", "auto")
    assert err is None and used == "ast"
    assert res is not None and [d.name for d in res.definitions] == ["f"]

    # explicit libcst backend surfaces the error instead of silently falling back
    res2, used2, err2 = parse_source_with_backend("def f(): pass\n", "libcst")
    assert res2 is None and used2 is None and "libcst unavailable" in err2


def test_syntax_error_reported_both_backends():
    res, used, err = parse_source_with_backend("def broken(:\n", "auto")
    assert res is None and used is None
    assert "libcst:" in err and "ast:" in err


def test_discover_modules_layouts(tmp_path):
    # src layout with ignored dirs
    write_tree(
        tmp_path / "a",
        {
            "src/pkg/__init__.py": "",
            "src/pkg/core.py": "x = 1",
            "src/pkg/sub/__init__.py": "",
            "src/pkg/sub/mod.py": "y = 2",
            "tests/test_core.py": "def test_x(): pass",
            "docs/conf.py": "x = 1",
            "setup.py": "x = 1",
        },
    )
    mods = [u.module for u in discover_modules(tmp_path / "a")]
    assert mods == ["pkg", "pkg.core", "pkg.sub", "pkg.sub.mod"]

    # wrapper directory around the extracted sdist directory
    write_tree(
        tmp_path / "wrap" / "demo-1.0.0",
        {"demo/__init__.py": "", "demo/mod.py": "x = 1", "setup.py": "x = 1"},
    )
    root = normalize_root(tmp_path / "wrap")
    assert root.name == "demo-1.0.0"
    assert [u.module for u in discover_modules(tmp_path / "wrap")] == ["demo", "demo.mod"]


def test_discover_single_module_package(tmp_path):
    write_tree(
        tmp_path / "single",
        {"six.py": "def f(): pass", "setup.py": "x = 1", "conftest.py": "x = 1"},
    )
    mods = [u.module for u in discover_modules(tmp_path / "single")]
    assert mods == ["six"]


def test_normalize_root_does_not_unwrap_package(tmp_path):
    write_package(tmp_path / "root", {"core.py": "x = 1"}, package="pkg")
    assert normalize_root(tmp_path / "root").name == "root"


def test_is_public_module():
    assert is_public_module("pkg.mod")
    assert not is_public_module("pkg._internal")
    assert not is_public_module("_private.mod")


def test_extract_snapshot_basic_and_errors(tmp_path):
    write_package(
        tmp_path / "proj",
        {
            "good.py": "def f(a, b=1): pass\n",
            "bad.py": "def broken(:\n",
            "__init__.py": "__all__ = ['f']\nfrom .good import f\n",
        },
    )
    snap = extract_snapshot(tmp_path / "proj", "demo", "1.0.0")
    assert snap.project == "demo" and snap.version == "1.0.0"
    assert snap.modules == ["pkg", "pkg.bad", "pkg.good"]  # bad module still exists
    assert len(snap.parse_errors) == 1
    assert snap.parse_errors[0]["module"] == "pkg.bad"
    assert "pkg.good.f" in snap.symbols
    assert snap.extracted_at.endswith("Z")


def test_extract_str_and_encoding_error(tmp_path):
    write_package(tmp_path / "proj", {"__init__.py": ""})
    bad = tmp_path / "proj" / "pkg" / "latin.py"
    bad.write_bytes("# -*- coding: latin-1 -*-\nname = '\xe9'\n".encode("latin-1"))
    snap = extract_snapshot(tmp_path / "proj", "demo", "1.0.0")
    assert snap.parse_errors and snap.parse_errors[0]["path"].endswith("latin.py")


def test_config_customization(tmp_path):
    cfg = Config(ignore_dirs=["extra"], public_dunders=["__call__"])
    write_package(
        tmp_path / "proj",
        {"extra/skip.py": "def gone(): pass", "__init__.py": "class C:\n    def __enter__(self): pass\n    def __call__(self): pass\n"},
    )
    snap = make_snapshot(tmp_path, {"__init__.py": "x=1"}, cfg=cfg)  # sanity
    root = write_tree(
        tmp_path / "proj2",
        {
            "pkg/__init__.py": "",
            "pkg/extra/skip.py": "def gone(): pass",
            "pkg/mod.py": "class C:\n    def __enter__(self): pass\n    def __call__(self): pass\n",
        },
    )
    snap = extract_snapshot(root, "demo", "1.0.0", cfg)
    keys = set(snap.symbols)
    assert "pkg.mod.C.__call__" in keys
    assert "pkg.mod.C.__enter__" not in keys
    assert not any("skip" in k for k in keys)


def test_config_validation_and_toml(tmp_path):
    with pytest.raises(ValueError):
        Config(backend="nope")
    with pytest.raises(ValueError):
        Config(rename_threshold=2)
    cfg_path = tmp_path / "pyapi.toml"
    cfg_path.write_text(
        """
[extract]
ignore_dirs = ["tests", "vendor"]
backend = "ast"

[diff]
rename_detection = false
rename_threshold = 0.8
zero_major_as_minor = false
""",
        encoding="utf-8",
    )
    cfg = Config.load(cfg_path)
    assert cfg.backend == "ast" and cfg.rename_detection is False
    assert cfg.rename_threshold == 0.8 and cfg.zero_major_as_minor is False
    assert "vendor" in cfg.ignore_dirs
    with pytest.raises(ValueError):
        Config.from_dict({"extract": {"unknown_key": 1}})


def test_package_init_without_all_reexports_relative_imports():
    src = (
        "from .core import Command\n"
        "from .utils import helper as h\n"
        "from os import path\n"
        "from typing import Optional\n"
        "_private = 1\n"
    )
    for be in ("libcst", "ast"):
        res, _, err = parse_source_with_backend(src, be, is_package_init=True)
        assert err is None and res is not None
        syms = {
            s.name: s
            for s in finalize_symbols("pkg", True, res.definitions, res.all_exports, Config())
        }
        assert syms["Command"].kind == "reexport" and syms["Command"].is_public
        assert syms["h"].kind == "reexport" and syms["h"].is_public
        assert "path" not in syms and "Optional" not in syms
        assert syms["_private"].is_public is False
        # non-init modules ignore bare imports when there is no __all__
        res2, _, _ = parse_source_with_backend(src, be, is_package_init=False)
        names = {
            s.name
            for s in finalize_symbols("pkg.mod", True, res2.definitions, res2.all_exports, Config())
        }
        assert names == {"_private"}


def test_object_base_is_normalized_away():
    for be in ("libcst", "ast"):
        res, _, _ = parse_source_with_backend(
            "class A(object): pass\nclass B(Base, object): pass\n", be
        )
        syms = {s.name: s for s in finalize_symbols("pkg.m", True, res.definitions, None, Config())}
        assert syms["A"].bases == []
        assert syms["B"].bases == ["Base"]


def test_all_exports_lazy_names_become_public_reexports():
    src = (
        "import typing\n"
        "__all__ = ['Real', 'Lazy', 'Attr', 'lazy_func']\n"
        "class Real:\n    pass\n"
        "if typing.TYPE_CHECKING:\n"
        "    from ._impl import Lazy, lazy_func\n"
        "Attr = 1\n"
    )
    for be in ("libcst", "ast"):
        res, _, err = parse_source_with_backend(src, be, is_package_init=True)
        assert err is None and res is not None
        syms = {
            s.name: s
            for s in finalize_symbols("pkg", True, res.definitions, res.all_exports, Config())
        }
        assert syms["Real"].kind == "class" and syms["Real"].is_public
        assert syms["Attr"].kind == "attribute" and syms["Attr"].is_public
        assert syms["Lazy"].kind == "reexport" and syms["Lazy"].is_public
        assert syms["lazy_func"].kind == "reexport" and syms["lazy_func"].is_public


def test_inheritance_resolves_init_and_members(tmp_path):
    files = {
        "__init__.py": "",
        "m.py": (
            "class _Base:\n"
            "    def __init__(self, a, b=1): pass\n"
            "    def run(self, x): pass\n"
            "    @property\n"
            "    def ready(self): return True\n"
            "class Child(_Base):\n"
            "    def own(self): pass\n"
            "class Explicit(_Base):\n"
            "    def __init__(self): pass\n"
        ),
    }
    snap = make_snapshot(tmp_path, files)
    syms = snap.symbols
    assert [p.name for p in syms["pkg.m.Child"].params] == ["a", "b"]
    assert syms["pkg.m.Child.run"].kind == "method"
    assert syms["pkg.m.Child.ready"].kind == "property"
    assert "pkg.m._Base" in syms and not syms["pkg.m._Base"].is_public
    assert "pkg.m._Base.run" not in syms  # private-base members are not public API
    assert syms["pkg.m.Explicit"].params == []  # own __init__ wins
    assert syms["pkg.m.Explicit.run"].kind == "method"  # methods still inherited
    # private bases are materialized for inheritance but not shown as public bases
    assert syms["pkg.m.Child"].bases == []


def test_cross_module_inheritance_within_same_package(tmp_path):
    files = {
        "__init__.py": "",
        "base.py": (
            "class Scaffold:\n"
            "    def __init__(self, name, static_folder='static'): pass\n"
            "    def route(self, rule): pass\n"
        ),
        "app.py": "from pkg.base import Scaffold\nclass App(Scaffold):\n    def run(self): pass\n",
        "other.py": "class Base:\n    def ping(self): pass\n",
    }
    snap = make_snapshot(tmp_path, files)
    syms = snap.symbols
    app = syms["pkg.app.App"]
    assert [p.name for p in app.params] == ["name", "static_folder"]
    assert syms["pkg.app.App.route"].kind == "method"
    assert syms["pkg.app.App.route"].inherited is True
    assert syms["pkg.app.App.run"].inherited is False
    # the inherited member is not exposed as a new public symbol of the base module
    assert syms["pkg.base.Scaffold.route"].inherited is False


def test_ambiguous_cross_module_base_is_not_guessed(tmp_path):
    files = {
        "__init__.py": "",
        "a.py": "class Base:\n    def a(self): pass\n",
        "b.py": "class Base:\n    def b(self): pass\n",
        "c.py": "class Child(Base):\n    pass\n",
    }
    snap = make_snapshot(tmp_path, files)
    child = snap.symbols["pkg.c.Child"]
    assert child.params == []
    assert "pkg.c.Child.a" not in snap.symbols and "pkg.c.Child.b" not in snap.symbols
