"""Shared pytest helpers for synthetic projects."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from pyapi_evolve.config import Config
from pyapi_evolve.diff import diff_snapshots
from pyapi_evolve.extract import extract_snapshot
from pyapi_evolve.model import Snapshot


def write_tree(root: Path, files: dict[str, str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return root


def write_package(root: Path, files: dict[str, str], package: str = "pkg") -> Path:
    """Write files under ``root/<package>/``; ``__init__.py`` is auto-added."""
    files = dict(files)
    files.setdefault("__init__.py", "")
    prefixed = {f"{package}/{rel}": content for rel, content in files.items()}
    return write_tree(root, prefixed)


def make_snapshot(
    tmp_path: Path,
    files: dict[str, str],
    *,
    project: str = "demo",
    version: str = "1.0.0",
    cfg: Config | None = None,
    tag: str = "snap",
) -> Snapshot:
    root = write_package(tmp_path / tag, files)
    return extract_snapshot(root, project, version, cfg or Config())


def diff_pair(
    tmp_path: Path,
    old_files: dict[str, str],
    new_files: dict[str, str],
    *,
    old_version: str = "1.0.0",
    new_version: str = "1.1.0",
    cfg: Config | None = None,
):
    # Every call gets a fresh directory so multiple pairs can be built inside
    # a single test without files from earlier calls leaking in.
    case_dir = tmp_path / f"case_{uuid.uuid4().hex[:8]}"
    old = make_snapshot(
        case_dir / "old", old_files, version=old_version, cfg=cfg, tag="src"
    )
    new = make_snapshot(
        case_dir / "new", new_files, version=new_version, cfg=cfg, tag="src"
    )
    return diff_snapshots(old, new, cfg or Config())


@pytest.fixture
def pair(tmp_path):
    """Return a factory ``pair(old_files, new_files, **kwargs)``."""

    def _factory(old_files, new_files, **kwargs):
        return diff_pair(tmp_path, old_files, new_files, **kwargs)

    return _factory
