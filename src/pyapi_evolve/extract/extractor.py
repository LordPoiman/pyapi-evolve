"""Snapshot extraction orchestration."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import ast_backend, libcst_backend
from .common import ModuleParseResult, RawDef, apply_inheritance, finalize_symbols
from .loader import SourceUnit, discover_modules, is_public_module, normalize_root
from ..config import Config
from ..model import Snapshot


def _read_source(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def parse_source_with_backend(
    source: str, backend: str, is_package_init: bool = False
) -> tuple[ModuleParseResult | None, str | None, str | None]:
    """Parse *source* with the requested backend.

    Returns ``(result, used_backend, error)``. With ``auto`` libcst is tried
    first and the stdlib ``ast`` parser is used as a fallback.
    """
    errors: list[str] = []
    order = ["libcst", "ast"] if backend == "auto" else [backend]
    for name in order:
        try:
            if name == "libcst":
                res = libcst_backend.parse_module(
                    source, is_package_init=is_package_init
                )
            else:
                res = ast_backend.parse_module(
                    source, is_package_init=is_package_init
                )
            return res, name, None
        except Exception as exc:  # parser errors / recursion limits etc.
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
    return None, None, " | ".join(errors)


def extract_snapshot(
    source_dir: str | Path,
    project: str,
    version: str,
    cfg: Config | None = None,
) -> Snapshot:
    cfg = cfg or Config()
    root = normalize_root(source_dir)
    units = discover_modules(root, cfg)

    parse_errors: list[dict[str, str]] = []
    symbols: dict[str, object] = {}
    used_backends: set[str] = set()

    parsed: list[tuple[SourceUnit, list[RawDef], list[str] | None]] = []
    defs_by_module: dict[str, list[RawDef]] = {}

    for unit in units:
        try:
            source = _read_source(unit.path)
        except Exception as exc:
            parse_errors.append(
                {
                    "module": unit.module,
                    "path": unit.rel_path,
                    "backend": "",
                    "error": f"read: {type(exc).__name__}: {exc}",
                }
            )
            continue
        res, used, error = parse_source_with_backend(
            source, cfg.backend, is_package_init=unit.path.name == "__init__.py"
        )
        if res is None:
            parse_errors.append(
                {
                    "module": unit.module,
                    "path": unit.rel_path,
                    "backend": cfg.backend,
                    "error": (error or "unknown parse error")[:500],
                }
            )
            continue
        if used:
            used_backends.add(used)
        parsed.append((unit, res.definitions, res.all_exports))
        defs_by_module[unit.module] = res.definitions

    # Resolve inheritance across all parsed modules before turning raw
    # definitions into the final symbol table.
    apply_inheritance(defs_by_module)

    for unit, _defs, all_exports in parsed:
        for sym in finalize_symbols(
            unit.module,
            is_public_module(unit.module),
            defs_by_module[unit.module],
            all_exports,
            cfg,
        ):
            symbols[sym.key] = sym

    modules = sorted({u.module for u in units if is_public_module(u.module)})
    return Snapshot(
        project=project,
        version=version,
        source_path=str(root),
        backend=cfg.backend,
        extracted_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        modules=modules,
        symbols=symbols,  # type: ignore[arg-type]
        parse_errors=parse_errors,
    )
