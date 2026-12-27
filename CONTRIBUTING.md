# Contributing

Thanks for your interest in improving PyApiEvolve!

## Development setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Guidelines

- Keep changes focused and add or update tests under `tests/` for every
  behaviour change (rules especially need both a positive and a negative case).
- Follow Conventional Commits for commit messages:
  `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`.
- Update `docs/rules.md` whenever a rule id, severity or trigger condition
  changes, and keep the rule-to-test mapping accurate.
- Do not commit downloaded corpora (`data/`), generated snapshots
  (`snapshots/`) or reports (`reports/`); they are git-ignored. Small example
  outputs live in `examples/`.
- Network access must stay confined to `history/sdist_source.py`; unit tests
  must not require internet access.
- Code style: Python 3.10+ compatible, type hints on public functions,
  standard library + the declared dependencies only.

## Reporting issues

Please include the project/version pair, the command that was run, and the
relevant `Change` entries or snapshot snippets when reporting a misclassified
change.
