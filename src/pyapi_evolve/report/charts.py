"""Chart generation with matplotlib (offline, English labels for portability)."""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from .aggregator import CorpusReport, ProjectReport  # noqa: E402

COLOR_BREAKING = "#c0392b"
COLOR_COMPATIBLE = "#2e86ab"
COLOR_DEPRECATION = "#e67e22"
COLOR_VIOLATION = "#111111"
COLOR_LINE = "#1f4e79"


def _slug(text: str) -> str:
    return re.sub(r"[^0-9A-Za-z_.-]+", "_", text).strip("_") or "project"


def _style(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#dddddd", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)


def plot_api_growth(project: ProjectReport, path: Path) -> Path:
    versions = project.versions
    values = [len(s.public_symbols()) for s in project.snapshots]
    fig, ax = plt.subplots(figsize=(8.0, 3.2), dpi=130)
    x = list(range(len(versions)))
    ax.plot(x, values, color=COLOR_LINE, marker="o", markersize=3.5, linewidth=1.6)
    if values:
        ax.annotate(
            str(values[-1]),
            xy=(x[-1], values[-1]),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=8,
            color=COLOR_LINE,
        )
    ax.set_title(f"{project.project}: public API size by release", fontsize=11, loc="left")
    ax.set_ylabel("public symbols")
    ax.set_xticks(x)
    ax.set_xticklabels(versions, rotation=45, ha="right", fontsize=7.5)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_breaking_series(project: ProjectReport, path: Path) -> Path:
    changesets = project.changesets
    labels = [f"{cs.from_version}->{cs.to_version}" for cs in changesets]
    breaking = [cs.summary.get("BREAKING", 0) for cs in changesets]
    compatible = [cs.summary.get("COMPATIBLE", 0) for cs in changesets]
    violations = [cs.is_violation for cs in changesets]
    x = list(range(len(changesets)))
    width = 0.4
    fig, ax = plt.subplots(figsize=(8.6, 3.4), dpi=130)
    ax.bar(
        [i - width / 2 for i in x],
        breaking,
        width=width,
        color=COLOR_BREAKING,
        label="Breaking",
    )
    ax.bar(
        [i + width / 2 for i in x],
        compatible,
        width=width,
        color=COLOR_COMPATIBLE,
        label="Compatible additions",
    )
    top = max(breaking + compatible + [1])
    vx = [x[i] - width / 2 for i in x if i < len(violations) and violations[i]]
    vy = [max(breaking[i], 0) + top * 0.04 for i in range(len(x)) if violations[i]]
    if vx:
        ax.scatter(vx, vy, marker="v", s=36, color=COLOR_VIOLATION, label="SemVer violation", zorder=5)
    ax.set_title(
        f"{project.project}: API changes per release (BREAKING vs COMPATIBLE)",
        fontsize=11,
        loc="left",
    )
    ax.set_ylabel("number of changes")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=7.5)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _style(ax)
    ax.legend(fontsize=7.5, frameon=False, ncol=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_overview(report: CorpusReport, path: Path) -> Path:
    rows = report.overview_rows()
    names = [r["project"] for r in rows]
    breaking = [r["breaking"] for r in rows]
    deprecation = [r["deprecation"] for r in rows]
    violations = [r["violations"] for r in rows]
    y = list(range(len(names)))
    h = 0.26
    fig, ax = plt.subplots(figsize=(8.2, max(2.4, 0.55 * len(names) + 1.5)), dpi=130)
    ax.barh([i - h for i in y], breaking, height=h, color=COLOR_BREAKING, label="Breaking")
    ax.barh(y, deprecation, height=h, color=COLOR_DEPRECATION, label="Deprecation")
    ax.barh([i + h for i in y], violations, height=h, color="#7f8c8d", label="SemVer violations")
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("count across release transitions")
    ax.set_title("Corpus overview: breaking changes, deprecations and SemVer violations", fontsize=10.5, loc="left")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="x", color="#dddddd", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def make_charts(report: CorpusReport, charts_dir: Path) -> dict[str, Path]:
    """Generate all charts; returns a mapping ``key -> path``."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}
    if report.projects:
        out["overview"] = plot_overview(
            report, charts_dir / "overview_projects.png"
        )
    for project in report.projects:
        slug = _slug(project.project)
        out[f"growth:{project.project}"] = plot_api_growth(
            project, charts_dir / f"growth_{slug}.png"
        )
        if project.changesets:
            out[f"breaking:{project.project}"] = plot_breaking_series(
                project, charts_dir / f"breaking_{slug}.png"
            )
    return out
