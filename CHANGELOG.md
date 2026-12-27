# Changelog

All notable changes to PyApiEvolve are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/) and the
project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-27

### Added

- `collect` CLI: extract public API snapshots (modules, classes, functions,
  methods, properties, attributes, re-exports) from source directories and
  sdist layouts into JSON.
- Dual parser backends: `libcst` (primary, with source positions) and stdlib
  `ast` (fallback / parity backend) selectable via config or `--backend`.
- Publicness rules: `__all__` (including lazy / `TYPE_CHECKING` exports),
  package `__init__` relative re-exports, underscore rules and dunder whitelist.
- Inheritance resolution: constructor parameters and members inherited from
  same-module / same-package bases (including private bases) are materialized
  with an `inherited` flag; inherited changes are reported once at the class
  that defines them.
- Diff rules R01–R15 with severity levels BREAKING / DEPRECATION / COMPATIBLE /
  INFO / INTERNAL, parameter alignment by name and kind, default/annotation
  normalization, descriptor and async detection.
- Rename heuristic (R03): parameter Jaccard + signature similarity + docstring
  similarity with a doc-mismatch guard and greedy one-to-one matching.
- Deprecation detection (R11) from `warnings.warn(..., DeprecationWarning)`,
  deprecation decorators and docstring markers.
- Semantic-version reconciliation: expected bump from changes vs actual bump,
  `zero_major_as_minor` policy, violation flag and deprecation-lag metric.
- Reports: Markdown, self-contained offline HTML (inline CSS, base64 charts),
  CSV transition metrics, combined `changes.json` and matplotlib charts.
- Corpus tooling: `corpus fetch` downloads and caches PyPI sdists (mirror URL
  rewriting, safe extraction, version manifest in `corpus.toml`).
- Benchmark script `scripts/run_benchmark.py`, evaluation corpus of 5 projects
  (requests, click, flask, rich, pydantic; 93 releases) and example outputs.
- Test suite: 116 test functions / 119 cases covering extractors, rules,
  SemVer, matcher, reports, CLI, sdist fetching and path-traversal safety.
- Documentation: README, rule reference, design notes, evaluation report and
  CI workflow.
