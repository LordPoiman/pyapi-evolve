"""Semantic-version reconciliation helpers."""

from __future__ import annotations

from ..model import (
    Change,
    expected_bump_from_changes,
    is_violation,
    version_bump,
)


def evaluate_semver(
    changes: list[Change],
    from_version: str,
    to_version: str,
    zero_major_as_minor: bool = True,
) -> dict[str, object]:
    """Compare the actual version bump with the one implied by the changes."""
    actual = version_bump(from_version, to_version)
    expected = expected_bump_from_changes(
        changes,
        from_version=from_version,
        zero_major_as_minor=zero_major_as_minor,
    )
    return {
        "actual_bump": actual,
        "expected_bump": expected,
        "is_violation": is_violation(actual, expected),
    }
