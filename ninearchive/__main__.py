"""Allow ``python -m ninearchive`` to invoke the 9archive CLI."""

from ninearchive.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
