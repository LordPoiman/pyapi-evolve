"""Configuration for extraction and diffing (TOML file + defaults)."""

from __future__ import annotations

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

DEFAULT_IGNORE_DIRS: tuple[str, ...] = (
    "tests",
    "test",
    "testing",
    "docs",
    "doc",
    "examples",
    "example",
    "samples",
    "benchmarks",
    "benchmark",
    "scripts",
    "tools",
    "vendor",
    "_vendor",
    "build",
    "dist",
    "site-packages",
    "node_modules",
    "migrations",
    "htmlcov",
)

DEFAULT_PUBLIC_DUNDERS: tuple[str, ...] = (
    "__call__",
    "__enter__",
    "__exit__",
    "__aenter__",
    "__aexit__",
    "__iter__",
    "__next__",
    "__aiter__",
    "__anext__",
    "__len__",
    "__contains__",
    "__getitem__",
    "__setitem__",
    "__delitem__",
    "__bool__",
    "__eq__",
    "__ne__",
    "__lt__",
    "__le__",
    "__gt__",
    "__ge__",
    "__hash__",
    "__str__",
    "__repr__",
    "__add__",
    "__sub__",
    "__mul__",
)


@dataclass
class Config:
    # extraction
    ignore_dirs: list[str] = field(default_factory=lambda: list(DEFAULT_IGNORE_DIRS))
    public_dunders: list[str] = field(default_factory=lambda: list(DEFAULT_PUBLIC_DUNDERS))
    backend: str = "auto"  # auto | libcst | ast
    # diff
    rename_detection: bool = True
    rename_threshold: float = 0.7
    zero_major_as_minor: bool = True
    # corpus
    index_url: str = "https://pypi.tuna.tsinghua.edu.cn/pypi"

    def __post_init__(self) -> None:
        self.ignore_dirs = [d.lower() for d in self.ignore_dirs]
        if self.backend not in ("auto", "libcst", "ast"):
            raise ValueError(f"unsupported backend: {self.backend!r}")
        if not 0.0 <= self.rename_threshold <= 1.0:
            raise ValueError("rename_threshold must be within [0, 1]")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        flat: dict[str, Any] = {}
        for section in ("extract", "diff", "corpus", "config"):
            part = data.get(section)
            if isinstance(part, dict):
                flat.update(part)
        flat.update({k: v for k, v in data.items() if k in {f.name for f in fields(cls)}})
        valid = {f.name for f in fields(cls)}
        unknown = set(flat) - valid
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        if "ignore_dirs" in flat:
            flat["ignore_dirs"] = list(flat["ignore_dirs"])
        if "public_dunders" in flat:
            flat["public_dunders"] = list(flat["public_dunders"])
        return cls(**flat)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Config":
        if path is None:
            return cls()
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"config file not found: {p}")
        data = tomllib.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)
