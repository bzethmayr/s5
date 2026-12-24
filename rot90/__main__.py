"""Allow ``python -m rot90`` to run the rot90 CLI."""

from rot90.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
