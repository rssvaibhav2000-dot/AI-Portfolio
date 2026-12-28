"""AANVI CLI: python3 -m aanvi.cli "remember train platform nine"

Memory persists in ./aanvi.db (override with the AANVI_DB env var).
"""

import json
import os
import sys

from .agent import Aanvi

USAGE = 'usage: python3 -m aanvi.cli "<command>"'


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(USAGE, file=sys.stderr if not args else sys.stdout)
        return 2 if not args else 0
    agent = Aanvi(os.environ.get("AANVI_DB", "aanvi.db"))
    try:
        result = agent.command(" ".join(args))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        agent.close()
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
