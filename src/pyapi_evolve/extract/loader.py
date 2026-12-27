"""Discover Python modules inside an extracted source tree."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..config import Config

_STANDALONE_SKIP = {
    "setup.py",
    "conftest.py",
    "versioneer.py",
    "noxfile.py",
    "tasks.py",
    "fabfile.py",
    "docconf.py",
    "pavement.py",
}


@dataclass(frozen=True)
class SourceUnit:
    module: str
    path: Path
    rel_path: str


def _is_identifier(name: str) -> bool:
    return name.isidentifier() and not name.startswith(".")


def _contains_python(directory: Path) -> bool:
    for _ in directory.rglob("*.py"):
        return True
    return False


def normalize_root(source: str | Path) -> Path:
    """Locate the directory that contains either ``src/`` or the package."""
    root = Path(source).resolve()
    if not root.exists():
        raise FileNotFoundError(f"source path not found: {root}")
    if root.is_file():
        root = root.parent
    # Unwrap a single top-level directory (e.g. an sdist directory inside a
    # version folder) when the current root holds no Python files itself.
    # Never unwrap into a package: a wrapper directory has no ``__init__.py``,
    # while the package directory it contains does.
    for _ in range(2):
        has_py = any(root.glob("*.py")) or (root / "src").is_dir()
        if has_py:
            break
        children = [
            c
            for c in root.iterdir()
            if c.is_dir() and not c.name.startswith(".") and c.name != "__pycache__"
        ]
        if len(children) != 1:
            break
        child = children[0]
        if (child / "__init__.py").exists():
            break
        root = child
    return root


def _base_dir(root: Path) -> Path:
    """Use ``src/`` when it looks like a src-layout project."""
    src = root / "src"
    if src.is_dir() and any(p.is_dir() for p in src.iterdir()):
        return src
    return root


def _ignored(name: str, ignore_dirs: set[str]) -> bool:
    low = name.lower()
    if name.startswith("."):
        return True
    if name == "__pycache__":
        return True
    if low in ignore_dirs:
        return True
    if low.endswith((".egg-info", ".dist-info", ".egg", ".dist")):
        return True
    return False


def discover_modules(source: str | Path, cfg: Config | None = None) -> list[SourceUnit]:
    """Return all parsable modules under *source* in deterministic order."""
    cfg = cfg or Config()
    root = normalize_root(source)
    base = _base_dir(root)
    ignore = set(cfg.ignore_dirs)

    package_dirs: list[Path] = []
    for child in sorted(base.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or _ignored(child.name, ignore):
            continue
        if not _is_identifier(child.name):
            continue
        if _contains_python(child):
            package_dirs.append(child)

    units: list[SourceUnit] = []
    if package_dirs:
        for pkg in package_dirs:
            for path in sorted(pkg.rglob("*.py"), key=lambda p: str(p).lower()):
                rel = path.relative_to(base)
                if any(_ignored(part, ignore) for part in rel.parts[:-1]):
                    continue
                parts = list(rel.with_suffix("").parts)
                if parts and parts[-1] == "__init__":
                    parts = parts[:-1]
                if not parts or not all(_is_identifier(p) for p in parts):
                    continue
                units.append(SourceUnit(".".join(parts), path, rel.as_posix()))
    else:
        # Single-module distribution.
        for path in sorted(base.glob("*.py"), key=lambda p: p.name.lower()):
            if path.name.lower() in _STANDALONE_SKIP or path.name.startswith("."):
                continue
            module = path.stem
            if not _is_identifier(module):
                continue
            units.append(SourceUnit(module, path, path.name))

    # De-duplicate by module name (keep first) and sort.
    seen: set[str] = set()
    unique: list[SourceUnit] = []
    for u in sorted(units, key=lambda u: u.module):
        if u.module in seen:
            continue
        seen.add(u.module)
        unique.append(u)
    return unique


def is_public_module(module: str) -> bool:
    return all(not part.startswith("_") for part in module.split("."))
