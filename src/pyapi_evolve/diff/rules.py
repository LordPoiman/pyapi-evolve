"""Symbol-level change rules (R04-R14; R01-R03/R15 live in the engine)."""

from __future__ import annotations

from ..model import Change, Param, Symbol
from .deprecation import deprecation_change

_DISPATCH_DECORATORS = ("staticmethod", "classmethod", "property")
_WIDENING_KINDS = {
    ("posonly", "pos_or_kw"),
    ("kwonly", "pos_or_kw"),
}


def _base_name(p: Param) -> str:
    return p.name.lstrip("*")


def _param_desc(p: Param) -> dict:
    return {
        "name": p.name,
        "kind": p.kind,
        "has_default": p.has_default,
        "default": p.default_repr,
        "annotation": p.annotation,
    }


def _change(
    rule_id: str,
    category: str,
    symbol: str,
    severity: str,
    message: str,
    *,
    confidence: str = "high",
    before=None,
    after=None,
    evidence: dict | None = None,
) -> Change:
    return Change(
        rule_id=rule_id,
        category=category,
        symbol=symbol,
        severity=severity,
        confidence=confidence,
        message=message,
        before=before,
        after=after,
        evidence=evidence or {},
    )


def _dispatch_flags(sym: Symbol) -> set[str]:
    flags = {d for d in _DISPATCH_DECORATORS if sym.has_decorator(d)}
    if sym.kind == "property":
        flags.add("property")
    return flags


def _compare_param(
    op: Param, np: Param, key: str, changes: list[Change], annotation_diffs: list[dict]
) -> None:
    """Compare two parameters identified by the same base name."""
    if op.kind != np.kind:
        if (op.kind, np.kind) in _WIDENING_KINDS:
            changes.append(
                _change(
                    "R13",
                    "param",
                    key,
                    "COMPATIBLE",
                    f"{key}: parameter '{op.name}' widened from {op.kind} to {np.kind}",
                    before={"kind": op.kind},
                    after={"kind": np.kind},
                )
            )
        else:
            changes.append(
                _change(
                    "R07",
                    "param",
                    key,
                    "BREAKING",
                    f"{key}: parameter '{op.name}' narrowed from {op.kind} to {np.kind}",
                    before={"kind": op.kind},
                    after={"kind": np.kind},
                )
            )
    elif op.name != np.name:
        # Same kind and same base name but a different display name (e.g.
        # positional-only / *args / **kwargs rename).
        if op.kind in ("posonly", "vararg", "kwarg"):
            changes.append(
                _change(
                    "R14",
                    "type",
                    key,
                    "INFO",
                    f"{key}: parameter '{op.name}' renamed to '{np.name}' (not caller-visible)",
                    confidence="medium",
                    before={"name": op.name},
                    after={"name": np.name},
                )
            )
        else:
            changes.append(
                _change(
                    "R04",
                    "param",
                    key,
                    "BREAKING",
                    f"{key}: parameter renamed '{op.name}' -> '{np.name}'",
                    before={"name": op.name},
                    after={"name": np.name},
                )
            )
    elif op.has_default and not np.has_default:
        changes.append(
            _change(
                "R06",
                "param",
                key,
                "BREAKING",
                f"{key}: parameter '{op.name}' became required (default removed)",
                before=_param_desc(op),
                after=_param_desc(np),
            )
        )
    elif not op.has_default and np.has_default:
        changes.append(
            _change(
                "R13",
                "param",
                key,
                "COMPATIBLE",
                f"{key}: parameter '{op.name}' became optional",
                before=_param_desc(op),
                after=_param_desc(np),
            )
        )
    elif op.has_default and np.has_default and op.default_repr != np.default_repr:
        changes.append(
            _change(
                "R10",
                "behavior",
                key,
                "BREAKING",
                f"{key}: default of '{op.name}' changed "
                f"{op.default_repr!r} -> {np.default_repr!r}",
                confidence="medium",
                before=_param_desc(op),
                after=_param_desc(np),
            )
        )
    if op.annotation != np.annotation:
        annotation_diffs.append(
            {"param": op.name, "before": op.annotation, "after": np.annotation}
        )


def compare_symbols(old: Symbol, new: Symbol) -> list[Change]:
    """Compare one public symbol that exists in both versions."""
    changes: list[Change] = []
    key = new.key

    # --- R08: calling-convention / kind changes ---------------------------
    old_is_prop = old.kind == "property"
    new_is_prop = new.kind == "property"
    if old_is_prop != new_is_prop:
        changes.append(
            _change(
                "R08",
                "calling",
                key,
                "BREAKING",
                f"{key}: changed between property and method",
                before={"kind": old.kind},
                after={"kind": new.kind},
            )
        )
        return changes
    if old.kind != new.kind:
        changes.append(
            _change(
                "R08",
                "calling",
                key,
                "BREAKING",
                f"{key}: symbol kind changed from {old.kind} to {new.kind}",
                before={"kind": old.kind},
                after={"kind": new.kind},
            )
        )
        return changes

    old_flags = _dispatch_flags(old) - {"property"}
    new_flags = _dispatch_flags(new) - {"property"}
    if old_flags != new_flags:
        changes.append(
            _change(
                "R08",
                "calling",
                key,
                "BREAKING",
                f"{key}: descriptor changed from {sorted(old_flags) or ['instance method']} "
                f"to {sorted(new_flags) or ['instance method']}",
                before={"descriptors": sorted(old_flags)},
                after={"descriptors": sorted(new_flags)},
            )
        )
        # Parameter lists shift (self/cls) when the descriptor changes; avoid
        # reporting derivative parameter noise.
        return changes

    if old.is_async != new.is_async:
        changes.append(
            _change(
                "R08",
                "calling",
                key,
                "BREAKING",
                f"{key}: changed between sync and async",
                before={"is_async": old.is_async},
                after={"is_async": new.is_async},
            )
        )

    # --- Parameter comparison ---------------------------------------------
    old_by_base = {_base_name(p): p for p in old.params}
    new_by_base = {_base_name(p): p for p in new.params}
    common_bases = [b for b in old_by_base if b in new_by_base]
    annotation_diffs: list[dict] = []

    for base in common_bases:
        _compare_param(
            old_by_base[base], new_by_base[base], key, changes, annotation_diffs
        )

    old_only = [p for p in old.params if _base_name(p) not in new_by_base]
    new_only = [p for p in new.params if _base_name(p) not in old_by_base]

    paired_new: set[int] = set()
    unmatched_old: list[Param] = []
    for op in old_only:
        partner_idx = next(
            (
                i
                for i, np in enumerate(new_only)
                if i not in paired_new and np.kind == op.kind
            ),
            None,
        )
        if partner_idx is None:
            unmatched_old.append(op)
            continue
        paired_new.add(partner_idx)
        np = new_only[partner_idx]
        if op.kind in ("posonly", "vararg", "kwarg"):
            changes.append(
                _change(
                    "R14",
                    "type",
                    key,
                    "INFO",
                    f"{key}: parameter '{op.name}' renamed to '{np.name}' (not caller-visible)",
                    confidence="medium",
                    before={"name": op.name},
                    after={"name": np.name},
                )
            )
        else:
            changes.append(
                _change(
                    "R04",
                    "param",
                    key,
                    "BREAKING",
                    f"{key}: parameter renamed '{op.name}' -> '{np.name}'",
                    before={"name": op.name},
                    after={"name": np.name},
                )
            )

    for op in unmatched_old:
        changes.append(
            _change(
                "R04",
                "param",
                key,
                "BREAKING",
                f"{key}: parameter '{op.name}' was removed",
                before=_param_desc(op),
            )
        )

    for i, np in enumerate(new_only):
        if i in paired_new:
            continue
        if np.kind in ("vararg", "kwarg") or np.has_default:
            changes.append(
                _change(
                    "R13",
                    "param",
                    key,
                    "COMPATIBLE",
                    f"{key}: new optional parameter '{np.name}'",
                    after=_param_desc(np),
                )
            )
        else:
            changes.append(
                _change(
                    "R05",
                    "param",
                    key,
                    "BREAKING",
                    f"{key}: new required parameter '{np.name}'",
                    after=_param_desc(np),
                )
            )

    # --- R09: base-class removals -----------------------------------------
    if old.kind == "class":
        removed_bases = [b for b in old.bases if b not in new.bases]
        if removed_bases:
            changes.append(
                _change(
                    "R09",
                    "class",
                    key,
                    "BREAKING",
                    f"{key}: base class(es) removed: {', '.join(removed_bases)}",
                    confidence="medium",
                    before={"bases": list(old.bases)},
                    after={"bases": list(new.bases)},
                )
            )

    # --- R11: newly deprecated ---------------------------------------------
    dep = deprecation_change(old, new)
    if dep is not None:
        changes.append(dep)

    # --- R14: annotation changes --------------------------------------------
    if old.returns != new.returns:
        annotation_diffs.append(
            {"param": "<return>", "before": old.returns, "after": new.returns}
        )
    if annotation_diffs:
        changes.append(
            _change(
                "R14",
                "type",
                key,
                "INFO",
                f"{key}: type annotations changed",
                confidence="medium",
                before=[d["before"] for d in annotation_diffs],
                after=[d["after"] for d in annotation_diffs],
                evidence={"diffs": annotation_diffs},
            )
        )
    return changes
