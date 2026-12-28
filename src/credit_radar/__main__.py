"""Allow running as `python3 -m credit_radar`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
