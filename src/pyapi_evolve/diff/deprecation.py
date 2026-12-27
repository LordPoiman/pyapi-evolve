"""Deprecation transition helper."""

from __future__ import annotations

from ..model import Change, Symbol


def deprecation_change(old: Symbol, new: Symbol) -> Change | None:
    """Emit a DEPRECATION change when a symbol becomes deprecated."""
    if old.deprecated or not new.deprecated:
        return None
    msg = new.deprecation_message or "symbol marked as deprecated"
    return Change(
        rule_id="R11",
        category="deprecation",
        symbol=new.key,
        severity="DEPRECATION",
        confidence="high",
        message=f"{new.kind} '{new.key}' is now deprecated: {msg}",
        before={"deprecated": False},
        after={"deprecated": True},
        evidence={"message": new.deprecation_message},
    )
