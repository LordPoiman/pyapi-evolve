"""Heuristic rename detection for removed + added symbol pairs."""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field

from ..model import Param, Symbol


@dataclass
class RenamePair:
    old: Symbol
    new: Symbol
    score: float
    details: dict[str, float] = field(default_factory=dict)


_SIMILAR_KINDS = {"function", "class", "method", "property"}


def _scope(sym: Symbol) -> str:
    """Module scope for top-level symbols, class scope for methods."""
    if sym.kind in ("method", "property") and "." in sym.qualname:
        return f"{sym.module}.{sym.qualname.rsplit('.', 1)[0]}"
    return sym.module


def _param_names(sym: Symbol) -> list[str]:
    return [p.name.lstrip("*") for p in sym.params]


def _sig_text(params: list[Param]) -> str:
    parts: list[str] = []
    for p in params:
        default = p.default_repr if p.has_default else "<req>"
        parts.append(f"{p.kind}:{p.name}={default}:{p.annotation or ''}")
    return "|".join(parts)


def _ratio(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def similarity(old: Symbol, new: Symbol) -> tuple[float, dict[str, float]]:
    """Score in [0, 1] for ``old`` being a rename of ``new``."""
    names_a, names_b = _param_names(old), _param_names(new)
    if names_a or names_b:
        inter = len(set(names_a) & set(names_b))
        union = len(set(names_a) | set(names_b))
        jaccard = inter / union if union else 0.0
    else:
        jaccard = 0.5  # neutral when neither side has parameters
    sig_a, sig_b = _sig_text(old.params), _sig_text(new.params)
    sig_ratio = _ratio(sig_a, sig_b)
    doc_a, doc_b = old.doc or "", new.doc or ""
    doc_ratio = _ratio(doc_a, doc_b) if (doc_a or doc_b) else 0.0
    score = 0.4 * jaccard + 0.3 * sig_ratio + 0.3 * doc_ratio
    return score, {
        "param_jaccard": round(jaccard, 4),
        "sig_ratio": round(sig_ratio, 4),
        "doc_ratio": round(doc_ratio, 4),
    }


def detect_renames(
    removed: dict[str, Symbol],
    added: dict[str, Symbol],
    threshold: float = 0.7,
) -> list[RenamePair]:
    """Greedily pair removed/added symbols that look like renames.

    Only symbols from the same scope, same kind and a similarity score of at
    least *threshold* are paired; each symbol can be used once.
    """
    candidates: list[RenamePair] = []
    for old in removed.values():
        if old.kind not in _SIMILAR_KINDS:
            continue
        old_scope = _scope(old)
        for new in added.values():
            if new.kind != old.kind or _scope(new) != old_scope:
                continue
            score, details = similarity(old, new)
            # Require docs to be reasonably similar when both sides have one;
            # otherwise two unrelated helpers with the same parameter shape
            # would be paired just because their signatures match.
            if old.doc and new.doc and details["doc_ratio"] < 0.5:
                continue
            if score >= threshold:
                candidates.append(RenamePair(old=old, new=new, score=score, details=details))
    candidates.sort(key=lambda p: (-p.score, p.old.key, p.new.key))
    used_old: set[str] = set()
    used_new: set[str] = set()
    pairs: list[RenamePair] = []
    for cand in candidates:
        if cand.old.key in used_old or cand.new.key in used_new:
            continue
        used_old.add(cand.old.key)
        used_new.add(cand.new.key)
        pairs.append(cand)
    return pairs
