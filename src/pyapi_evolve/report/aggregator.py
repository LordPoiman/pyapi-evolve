"""Aggregate snapshots and changesets into corpus-level metrics."""

from __future__ import annotations

import json
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from packaging.version import InvalidVersion, Version

from ..config import Config
from ..diff import diff_snapshots
from ..model import Change, ChangeSet, Snapshot


def _version_key(version: str):
    try:
        return (1, Version(version))
    except InvalidVersion:
        return (0, version)


def load_snapshots(directory: str | Path) -> list[Snapshot]:
    """Recursively load every snapshot JSON under *directory*."""
    root = Path(directory)
    snapshots: list[Snapshot] = []
    for path in sorted(root.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        if not {"project", "version", "symbols", "modules"}.issubset(data.keys()):
            continue
        try:
            snapshots.append(Snapshot.from_dict(data))
        except Exception:
            continue
    return snapshots


def module_bucket(symbol: str) -> str:
    parts = symbol.split(".")
    return ".".join(parts[:2]) if len(parts) >= 2 else symbol


def compute_deprecation_lags(snapshots: list[Snapshot]) -> tuple[list[int], int]:
    """Return (lag samples in release intervals, pending deprecated count)."""
    first_dep: dict[str, int] = {}
    public_maps: list[dict] = []
    for idx, snap in enumerate(snapshots):
        pub = snap.public_symbols()
        public_maps.append(pub)
        for key, sym in pub.items():
            if sym.deprecated and key not in first_dep:
                first_dep[key] = idx
    lags: list[int] = []
    pending = 0
    last_map = public_maps[-1] if public_maps else {}
    for key, start in first_dep.items():
        removed_at = None
        for j in range(start + 1, len(public_maps)):
            if key not in public_maps[j]:
                removed_at = j
                break
        if removed_at is not None:
            lags.append(removed_at - start)
        elif key in last_map:
            pending += 1
    return lags, pending


@dataclass
class ProjectReport:
    project: str
    snapshots: list[Snapshot] = field(default_factory=list)
    changesets: list[ChangeSet] = field(default_factory=list)
    deprecation_lags: list[int] = field(default_factory=list)
    pending_deprecated: int = 0
    hotspots: list[tuple[str, int]] = field(default_factory=list)

    @property
    def versions(self) -> list[str]:
        return [s.version for s in self.snapshots]

    def count(self, severity: str) -> int:
        return sum(cs.summary.get(severity, 0) for cs in self.changesets)

    @property
    def api_symbols_first(self) -> int:
        return len(self.snapshots[0].public_symbols()) if self.snapshots else 0

    @property
    def api_symbols_last(self) -> int:
        return len(self.snapshots[-1].public_symbols()) if self.snapshots else 0

    @property
    def violation_count(self) -> int:
        return sum(1 for cs in self.changesets if cs.is_violation)

    @property
    def violation_rate(self) -> float:
        return self.violation_count / len(self.changesets) if self.changesets else 0.0

    @property
    def lag_mean(self) -> float | None:
        return statistics.mean(self.deprecation_lags) if self.deprecation_lags else None

    @property
    def lag_median(self) -> float | None:
        return statistics.median(self.deprecation_lags) if self.deprecation_lags else None

    def metrics(self) -> dict:
        return {
            "project": self.project,
            "versions": len(self.snapshots),
            "transitions": len(self.changesets),
            "modules_last": len(self.snapshots[-1].modules) if self.snapshots else 0,
            "api_symbols_first": self.api_symbols_first,
            "api_symbols_last": self.api_symbols_last,
            "breaking": self.count("BREAKING"),
            "deprecation": self.count("DEPRECATION"),
            "compatible": self.count("COMPATIBLE"),
            "info": self.count("INFO"),
            "internal": self.count("INTERNAL"),
            "violations": self.violation_count,
            "violation_rate": self.violation_rate,
            "deprecation_lag_mean": self.lag_mean,
            "deprecation_lag_median": self.lag_median,
            "deprecation_lag_samples": len(self.deprecation_lags),
            "pending_deprecated": self.pending_deprecated,
        }

    def transition_rows(self) -> list[dict]:
        rows: list[dict] = []
        for cs in self.changesets:
            rows.append(
                {
                    "project": self.project,
                    "from_version": cs.from_version,
                    "to_version": cs.to_version,
                    "actual_bump": cs.actual_bump,
                    "expected_bump": cs.expected_bump,
                    "violation": int(cs.is_violation),
                    "breaking": cs.summary.get("BREAKING", 0),
                    "deprecation": cs.summary.get("DEPRECATION", 0),
                    "compatible": cs.summary.get("COMPATIBLE", 0),
                    "info": cs.summary.get("INFO", 0),
                    "internal_changes": cs.summary.get("INTERNAL", 0),
                    "api_symbols_from": len(
                        next(
                            (s for s in self.snapshots if s.version == cs.from_version),
                            Snapshot("", ""),
                        ).public_symbols()
                    ),
                    "api_symbols_to": len(
                        next(
                            (s for s in self.snapshots if s.version == cs.to_version),
                            Snapshot("", ""),
                        ).public_symbols()
                    ),
                }
            )
        return rows

    def breaking_changes(self, limit: int | None = None) -> list[tuple[ChangeSet, Change]]:
        out: list[tuple[ChangeSet, Change]] = []
        for cs in self.changesets:
            for ch in cs.by_severity("BREAKING"):
                out.append((cs, ch))
                if limit is not None and len(out) >= limit:
                    return out
        return out


@dataclass
class CorpusReport:
    projects: list[ProjectReport] = field(default_factory=list)
    zero_major_as_minor: bool = True

    def overview_rows(self) -> list[dict]:
        return [p.metrics() for p in self.projects]

    def transition_rows(self) -> list[dict]:
        rows: list[dict] = []
        for p in self.projects:
            rows.extend(p.transition_rows())
        return rows

    @property
    def total_transitions(self) -> int:
        return sum(len(p.changesets) for p in self.projects)

    @property
    def total_violations(self) -> int:
        return sum(p.violation_count for p in self.projects)

    @property
    def total_versions(self) -> int:
        return sum(len(p.snapshots) for p in self.projects)


def build_report(
    snapshots: list[Snapshot], cfg: Config | None = None
) -> CorpusReport:
    """Group snapshots by project and compute adjacent-version diffs."""
    cfg = cfg or Config()
    grouped: dict[str, list[Snapshot]] = {}
    for snap in snapshots:
        grouped.setdefault(snap.project, []).append(snap)

    projects: list[ProjectReport] = []
    for name in sorted(grouped):
        snaps = sorted(grouped[name], key=lambda s: _version_key(s.version))
        changesets: list[ChangeSet] = []
        for old, new in zip(snaps, snaps[1:]):
            changesets.append(diff_snapshots(old, new, cfg))
        lags, pending = compute_deprecation_lags(snaps)
        counter: Counter[str] = Counter()
        for cs in changesets:
            for ch in cs.changes:
                if ch.severity in ("BREAKING", "COMPATIBLE", "DEPRECATION"):
                    counter[module_bucket(ch.symbol)] += 1
        hotspots = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
        projects.append(
            ProjectReport(
                project=name,
                snapshots=snaps,
                changesets=changesets,
                deprecation_lags=lags,
                pending_deprecated=pending,
                hotspots=hotspots,
            )
        )
    return CorpusReport(projects=projects, zero_major_as_minor=cfg.zero_major_as_minor)
