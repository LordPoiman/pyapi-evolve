"""Allow ``python -m pyapi_evolve``."""

from .cli import main

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
