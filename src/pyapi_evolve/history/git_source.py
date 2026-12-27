"""Git-based source access (optional helper for local clones)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _git(repo: str | Path, *args: str, timeout: float = 60.0) -> str:
    exe = shutil.which("git")
    if exe is None:
        raise RuntimeError("git executable not found")
    proc = subprocess.run(
        [exe, *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def list_tags(repo: str | Path) -> list[str]:
    out = _git(repo, "tag", "--sort=v:refname")
    return [line.strip() for line in out.splitlines() if line.strip()]


def export_tag(repo: str | Path, tag: str, dest: str | Path) -> Path:
    """Export the tree of *tag* into *dest* using ``git archive``."""
    target = Path(dest)
    target.mkdir(parents=True, exist_ok=True)
    exe = shutil.which("git")
    if exe is None:
        raise RuntimeError("git executable not found")
    proc = subprocess.run(
        [exe, "archive", "--format=tar", tag],
        cwd=str(repo),
        capture_output=True,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"git archive {tag} failed: {proc.stderr.decode('utf-8', 'replace').strip()}"
        )
    import io
    import tarfile

    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:") as tf:
        try:
            tf.extractall(target, filter="data")
        except TypeError:  # pragma: no cover
            tf.extractall(target)
    return target
