"""Allow `python -m signalforge <command>` invocation."""
from signalforge.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
