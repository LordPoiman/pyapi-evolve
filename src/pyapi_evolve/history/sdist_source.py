"""Fetch and cache release source distributions (sdists) from a PyPI mirror."""

from __future__ import annotations

import json
import shutil
import tarfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

from ..config import Config

DEFAULT_INDEX_URL = "https://pypi.tuna.tsinghua.edu.cn/pypi"
_MARKER = ".fetched.json"


def load_corpus(path: str | Path) -> dict[str, list[str]]:
    """Load a ``corpus.toml`` file: ``[projects] name = ["1.0", ...]``."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    projects = data.get("projects", {})
    if not isinstance(projects, dict):
        raise ValueError("corpus file must contain a [projects] table")
    out: dict[str, list[str]] = {}
    for name, versions in projects.items():
        if not isinstance(versions, list) or not all(isinstance(v, str) for v in versions):
            raise ValueError(f"versions for {name!r} must be a list of strings")
        out[str(name)] = list(versions)
    return out


def rewrite_for_mirror(url: str, index_url: str) -> str:
    """Rewrite files.pythonhosted.org URLs to the configured mirror host."""
    idx = urlsplit(index_url)
    src = urlsplit(url)
    if idx.netloc and "pypi.org" not in idx.netloc and src.netloc.endswith("pythonhosted.org"):
        return urlunsplit((idx.scheme, idx.netloc, src.path, src.query, ""))
    return url


@dataclass
class ReleaseFile:
    filename: str
    url: str
    packagetype: str


def _get_json(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "pyapi-evolve/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download(url: str, dest: Path, timeout: float) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "pyapi-evolve/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as fh:
        shutil.copyfileobj(resp, fh)
    tmp.replace(dest)


def _safe_extract_tar(archive: Path, dest: Path) -> None:
    with tarfile.open(archive, "r:*") as tf:
        dest_resolved = dest.resolve()
        for member in tf.getmembers():
            target = (dest / member.name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise ValueError(f"unsafe path in archive: {member.name}")
        try:
            tf.extractall(dest, filter="data")  # Python 3.12+
        except TypeError:  # pragma: no cover - older Python
            tf.extractall(dest)


def _safe_extract_zip(archive: Path, dest: Path) -> None:
    with zipfile.ZipFile(archive) as zf:
        dest_resolved = dest.resolve()
        for name in zf.namelist():
            target = (dest / name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise ValueError(f"unsafe path in archive: {name}")
        zf.extractall(dest)


def pick_sdist(metadata: dict, version: str) -> ReleaseFile:
    """Pick the best sdist file (prefer .tar.gz) for a version."""
    releases = metadata.get("releases", {})
    files = releases.get(version) or []
    candidates: list[ReleaseFile] = []
    for f in files:
        if f.get("packagetype") != "sdist" and not str(f.get("filename", "")).endswith(
            (".tar.gz", ".zip")
        ):
            continue
        filename = str(f.get("filename", ""))
        if not filename or not f.get("url"):
            continue
        candidates.append(
            ReleaseFile(filename=filename, url=str(f["url"]), packagetype="sdist")
        )
    if not candidates:
        raise LookupError(f"no sdist found for version {version!r}")
    candidates.sort(key=lambda f: (0 if f.filename.endswith(".tar.gz") else 1, f.filename))
    return candidates[0]


def _find_extracted_root(version_dir: Path) -> Path:
    entries = [p for p in version_dir.iterdir() if p.name != _MARKER]
    dirs = [p for p in entries if p.is_dir()]
    files = [p for p in entries if p.is_file()]
    if len(dirs) == 1 and not files:
        return dirs[0]
    return version_dir


def fetch_sdist(
    project: str,
    version: str,
    out_dir: str | Path,
    *,
    index_url: str | None = None,
    timeout: float = 60.0,
) -> Path:
    """Download and extract *project*==*version*; return extracted source dir.

    Results are cached under ``<out_dir>/<project>/{sdists,versions}``.
    """
    out = Path(out_dir)
    cfg = Config.load()
    index = (index_url or cfg.index_url or DEFAULT_INDEX_URL).rstrip("/")
    proj_dir = out / project
    version_dir = proj_dir / "versions" / version
    marker = version_dir / _MARKER
    if marker.exists():
        try:
            info = json.loads(marker.read_text(encoding="utf-8"))
            root = version_dir / info.get("root", ".")
            if root.exists():
                return root
        except Exception:
            shutil.rmtree(version_dir, ignore_errors=True)

    meta = _get_json(f"{index}/{project}/json", timeout=timeout)
    rf = pick_sdist(meta, version)
    url = rewrite_for_mirror(rf.url, index)
    archive = proj_dir / "sdists" / rf.filename
    if not archive.exists():
        _download(url, archive, timeout=timeout)

    tmp_dir = proj_dir / "versions" / (version + ".extracting")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        if rf.filename.endswith(".zip"):
            _safe_extract_zip(archive, tmp_dir)
        else:
            _safe_extract_tar(archive, tmp_dir)
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise

    if version_dir.exists():
        shutil.rmtree(version_dir)
    tmp_dir.rename(version_dir)
    root = _find_extracted_root(version_dir)
    marker.write_text(
        json.dumps(
            {
                "project": project,
                "version": version,
                "sdist": rf.filename,
                "source_url": url,
                "root": root.relative_to(version_dir).as_posix(),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return root


def fetch_corpus(
    projects: dict[str, list[str]],
    out_dir: str | Path,
    *,
    index_url: str | None = None,
    limit: int | None = None,
    timeout: float = 60.0,
) -> list[dict[str, str]]:
    """Fetch every project/version pair in *projects* (optionally limiting)."""
    results: list[dict[str, str]] = []
    count = 0
    for project, versions in projects.items():
        for version in versions:
            if limit is not None and count >= limit:
                return results
            try:
                root = fetch_sdist(
                    project, version, out_dir, index_url=index_url, timeout=timeout
                )
                results.append(
                    {
                        "project": project,
                        "version": version,
                        "path": str(root),
                        "status": "ok",
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "project": project,
                        "version": version,
                        "path": "",
                        "status": f"error: {type(exc).__name__}: {exc}",
                    }
                )
            count += 1
    return results
