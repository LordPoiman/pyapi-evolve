"""Snapshot diff engine: modules, symbols, renames and SemVer verdict."""

from __future__ import annotations

from ..config import Config
from ..model import Change, ChangeSet, Snapshot, Symbol
from .matcher import detect_renames
from .rules import compare_symbols
from .semver import evaluate_semver

_SEVERITY_ORDER = {
    "BREAKING": 0,
    "DEPRECATION": 1,
    "COMPATIBLE": 2,
    "INFO": 3,
    "INTERNAL": 4,
}


def _symbol_brief(sym: Symbol) -> dict:
    return {
        "key": sym.key,
        "kind": sym.kind,
        "signature": sym.signature() if sym.kind in ("function", "method", "property", "class") else None,
        "lineno": sym.lineno,
        "deprecated": sym.deprecated,
    }


def diff_snapshots(
    old: Snapshot, new: Snapshot, cfg: Config | None = None
) -> ChangeSet:
    """Compute all API changes between two snapshots of the same project."""
    cfg = cfg or Config()
    changes: list[Change] = []

    old_pub, new_pub = old.public_symbols(), new.public_symbols()
    old_priv, new_priv = old.private_symbols(), new.private_symbols()

    # --- modules (R01 / R12) -------------------------------------------------
    old_modules, new_modules = set(old.modules), set(new.modules)
    for m in sorted(old_modules - new_modules):
        changes.append(
            Change(
                rule_id="R01",
                category="module",
                symbol=m,
                severity="BREAKING",
                confidence="high",
                message=f"public module '{m}' was removed",
            )
        )
    for m in sorted(new_modules - old_modules):
        changes.append(
            Change(
                rule_id="R12",
                category="module",
                symbol=m,
                severity="COMPATIBLE",
                confidence="high",
                message=f"new public module '{m}'",
            )
        )

    # --- removed / added public symbols --------------------------------------
    old_keys, new_keys = set(old_pub), set(new_pub)
    # Inherited members are materialized on subclasses to keep API continuity,
    # but each change is reported once at the class that defines it: inherited
    # symbols never generate their own add/remove entries.
    removed = {
        k: old_pub[k]
        for k in old_keys - new_keys
        if not old_pub[k].inherited
    }
    added = {
        k: new_pub[k]
        for k in new_keys - old_keys
        if not new_pub[k].inherited
    }

    pairs = (
        detect_renames(removed, added, threshold=cfg.rename_threshold)
        if cfg.rename_detection
        else []
    )
    used_removed: set[str] = set()
    used_added: set[str] = set()
    for pair in pairs:
        used_removed.add(pair.old.key)
        used_added.add(pair.new.key)
        changes.append(
            Change(
                rule_id="R03",
                category="rename",
                symbol=pair.new.key,
                severity="BREAKING",
                confidence="high" if pair.score >= 0.9 else "medium",
                message=(
                    f"possible rename of '{pair.old.key}' to '{pair.new.key}' "
                    f"(similarity {pair.score:.2f})"
                ),
                before=_symbol_brief(pair.old),
                after=_symbol_brief(pair.new),
                evidence={"score": round(pair.score, 4), **pair.details},
            )
        )

    for key in sorted(removed):
        if key in used_removed:
            continue
        sym = removed[key]
        note = " (now private)" if key in new.symbols else ""
        changes.append(
            Change(
                rule_id="R02",
                category="symbol",
                symbol=key,
                severity="BREAKING",
                confidence="high",
                message=f"{sym.kind} '{key}' was removed{note}",
                before=_symbol_brief(sym),
                deprecated_before=sym.deprecated,
            )
        )

    for key in sorted(added):
        if key in used_added:
            continue
        sym = added[key]
        changes.append(
            Change(
                rule_id="R12",
                category="symbol",
                symbol=key,
                severity="COMPATIBLE",
                confidence="high",
                message=f"new public {sym.kind} '{key}'",
                after=_symbol_brief(sym),
            )
        )

    # --- symbols present in both versions ------------------------------------
    for key in sorted(old_keys & new_keys):
        old_sym, new_sym = old_pub[key], new_pub[key]
        if old_sym.inherited and new_sym.inherited:
            # Both versions only inherit this member; the defining base class
            # reports any signature change once.
            continue
        changes.extend(compare_symbols(old_sym, new_sym))

    # --- internal (private) churn, counted only ------------------------------
    internal = {
        "added_private": len(set(new_priv) - set(old_priv)),
        "removed_private": len(set(old_priv) - set(new_priv)),
    }

    changes.sort(key=lambda c: (_SEVERITY_ORDER.get(c.severity, 9), c.symbol, c.rule_id))

    verdict = evaluate_semver(
        changes,
        old.version,
        new.version,
        zero_major_as_minor=cfg.zero_major_as_minor,
    )
    cs = ChangeSet(
        project=new.project or old.project,
        from_version=old.version,
        to_version=new.version,
        changes=changes,
        actual_bump=str(verdict["actual_bump"]),
        expected_bump=str(verdict["expected_bump"]),
        is_violation=bool(verdict["is_violation"]),
        zero_major_as_minor=cfg.zero_major_as_minor,
        internal=internal,
    )
    cs.recompute_summary()
    cs.summary["INTERNAL"] = internal["added_private"] + internal["removed_private"]
    return cs
