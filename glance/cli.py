"""GLANCE CLI: python3 -m glance.cli capture|recall|summarize <text>

capture/recall persist in ./glance.db (override with GLANCE_DB).
summarize is stateless and creates no database file.
"""

import json
import os
import sys

from .store import MemoryStore

USAGE = "usage: python3 -m glance.cli capture|recall|summarize <text>"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2 or args[0] not in ("capture", "recall", "summarize"):
        print(USAGE, file=sys.stderr)
        return 2
    action, text = args[0], " ".join(args[1:])
    if action == "summarize":
        print(MemoryStore(":memory:").summarize(text))
        return 0
    store = MemoryStore(os.environ.get("GLANCE_DB", "glance.db"))
    try:
        if action == "capture":
            print(json.dumps(store.capture(text)))
        else:
            print(json.dumps(store.recall(text), indent=2))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
