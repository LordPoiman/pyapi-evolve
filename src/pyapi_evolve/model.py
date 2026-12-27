"""Core data model for snapshots, changes and semantic-version checks."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from packaging.version import InvalidVersion, Version

SEVERITIES = ("BREAKING", "DEPRECATION", "COMPATIBLE", "INFO", "INTERNAL")
BUMP_RANK = {"none": 0, "patch": 1, "minor": 2, "major": 3}


@dataclass
class Param:
    """A single function / method parameter."""

    name: str
    kind: str  # posonly | pos_or_kw | vararg | kwonly | kwarg
    has_default: bool = False
    default_repr: str | None = None
    annotation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Param":
        return cls(**data)


@dataclass
class Symbol:
    """A public (or private) API symbol extracted from one module."""

    key: str
    kind: str  # module | function | class | method | property | attribute | reexport
    module: str
    qualname: str
    name: str
    is_public: bool = True
    params: list[Param] = field(default_factory=list)
    returns: str | None = None
    is_async: bool = False
    decorators: list[str] = field(default_factory=list)
    bases: list[str] = field(default_factory=list)
    doc: str | None = None
    lineno: int | None = None
    deprecated: bool = False
    deprecation_message: str | None = None
    inherited: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "kind": self.kind,
            "module": self.module,
            "qualname": self.qualname,
            "name": self.name,
            "is_public": self.is_public,
            "params": [p.to_dict() for p in self.params],
            "returns": self.returns,
            "is_async": self.is_async,
            "decorators": list(self.decorators),
            "bases": list(self.bases),
            "doc": self.doc,
            "lineno": self.lineno,
            "deprecated": self.deprecated,
            "deprecation_message": self.deprecation_message,
            "inherited": self.inherited,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Symbol":
        obj = cls(**{k: v for k, v in data.items() if k != "params"})
        obj.params = [Param.from_dict(p) for p in data.get("params", [])]
        return obj

    # -- convenience helpers -------------------------------------------------
    def param_names(self) -> list[str]:
        return [p.name for p in self.params]

    def signature(self) -> str:
        parts: list[str] = []
        for p in self.params:
            text = p.name
            if p.annotation:
                text += f": {p.annotation}"
            if p.has_default:
                text += f" = {p.default_repr}" if p.default_repr is not None else "="
            parts.append(text)
        prefix = "async " if self.is_async else ""
        return f"{prefix}{self.name}({', '.join(parts)})"

    def has_decorator(self, name: str) -> bool:
        return any(_last_dotted(d) == name for d in self.decorators)


def _last_dotted(name: str) -> str:
    return name.rsplit(".", 1)[-1]


@dataclass
class Snapshot:
    """API snapshot of one release of a project."""

    project: str
    version: str
    source_path: str | None = None
    backend: str = "auto"
    extracted_at: str = ""
    modules: list[str] = field(default_factory=list)
    symbols: dict[str, Symbol] = field(default_factory=dict)
    parse_errors: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "project": self.project,
            "version": self.version,
            "source_path": self.source_path,
            "backend": self.backend,
            "extracted_at": self.extracted_at,
            "modules": list(self.modules),
            "symbols": {k: s.to_dict() for k, s in self.symbols.items()},
            "parse_errors": list(self.parse_errors),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Snapshot":
        symbols = {
            k: Symbol.from_dict(v) for k, v in data.get("symbols", {}).items()
        }
        return cls(
            project=data.get("project", ""),
            version=data.get("version", ""),
            source_path=data.get("source_path"),
            backend=data.get("backend", "auto"),
            extracted_at=data.get("extracted_at", ""),
            modules=list(data.get("modules", [])),
            symbols=symbols,
            parse_errors=list(data.get("parse_errors", [])),
        )

    def save(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return out

    @classmethod
    def load(cls, path: str | Path) -> "Snapshot":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    # -- views ---------------------------------------------------------------
    def public_symbols(self) -> dict[str, Symbol]:
        return {k: s for k, s in self.symbols.items() if s.is_public}

    def private_symbols(self) -> dict[str, Symbol]:
        return {k: s for k, s in self.symbols.items() if not s.is_public}

    def stats(self) -> dict[str, int]:
        pub = len(self.public_symbols())
        return {
            "modules": len(self.modules),
            "public_symbols": pub,
            "private_symbols": len(self.symbols) - pub,
            "parse_errors": len(self.parse_errors),
        }


@dataclass
class Change:
    """A single detected API change between two versions."""

    rule_id: str
    category: str
    symbol: str
    severity: str
    confidence: str = "high"
    message: str = ""
    before: Any = None
    after: Any = None
    evidence: dict[str, Any] = field(default_factory=dict)
    deprecated_before: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Change":
        return cls(**data)


@dataclass
class ChangeSet:
    """Result of diffing two snapshots including the SemVer verdict."""

    project: str
    from_version: str
    to_version: str
    changes: list[Change] = field(default_factory=list)
    actual_bump: str = "none"
    expected_bump: str = "none"
    is_violation: bool = False
    zero_major_as_minor: bool = True
    internal: dict[str, int] = field(default_factory=dict)
    summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "project": self.project,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "actual_bump": self.actual_bump,
            "expected_bump": self.expected_bump,
            "is_violation": self.is_violation,
            "zero_major_as_minor": self.zero_major_as_minor,
            "internal": dict(self.internal),
            "summary": dict(self.summary),
            "changes": [c.to_dict() for c in self.changes],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChangeSet":
        return cls(
            project=data.get("project", ""),
            from_version=data.get("from_version", ""),
            to_version=data.get("to_version", ""),
            changes=[Change.from_dict(c) for c in data.get("changes", [])],
            actual_bump=data.get("actual_bump", "none"),
            expected_bump=data.get("expected_bump", "none"),
            is_violation=bool(data.get("is_violation", False)),
            zero_major_as_minor=bool(data.get("zero_major_as_minor", True)),
            internal=dict(data.get("internal", {})),
            summary=dict(data.get("summary", {})),
        )

    def save(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return out

    @classmethod
    def load(cls, path: str | Path) -> "ChangeSet":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def by_severity(self, severity: str) -> list[Change]:
        return [c for c in self.changes if c.severity == severity]

    def public_changes(self) -> list[Change]:
        return [c for c in self.changes if c.severity != "INTERNAL"]

    def recompute_summary(self) -> None:
        summary = {s: 0 for s in SEVERITIES}
        for c in self.changes:
            summary[c.severity] = summary.get(c.severity, 0) + 1
        self.summary = summary


def parse_version(text: str) -> Version | None:
    """Parse a PEP 440 version, tolerating a leading ``v``."""
    raw = str(text).strip()
    if raw.lower().startswith("v"):
        raw = raw[1:]
    try:
        return Version(raw)
    except InvalidVersion:
        return None


def version_bump(from_version: str, to_version: str) -> str:
    """Return the bump level implied purely by two version numbers."""
    a = parse_version(from_version)
    b = parse_version(to_version)
    if a is None or b is None:
        return "none"
    if a == b:
        return "none"
    ra = (list(a.release) + [0, 0, 0])[:3]
    rb = (list(b.release) + [0, 0, 0])[:3]
    if rb[0] != ra[0]:
        return "major"
    if rb[1] != ra[1]:
        return "minor"
    if rb[2] != ra[2]:
        return "patch"
    return "none"


def expected_bump_from_changes(
    changes: list[Change], *, from_version: str, zero_major_as_minor: bool = True
) -> str:
    """Derive the minimum SemVer bump implied by the detected changes."""
    has_breaking = any(c.severity == "BREAKING" for c in changes)
    has_additive = any(c.severity in ("COMPATIBLE", "DEPRECATION") for c in changes)
    ver = parse_version(from_version)
    major = ver.major if ver is not None else 1
    in_zero = major == 0
    if has_breaking:
        if in_zero and zero_major_as_minor:
            return "minor"
        return "major"
    if has_additive:
        if in_zero and zero_major_as_minor:
            return "none"
        return "minor"
    return "patch"


def is_violation(actual_bump: str, expected_bump: str) -> bool:
    return BUMP_RANK.get(actual_bump, 0) < BUMP_RANK.get(expected_bump, 0)
