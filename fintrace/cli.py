"""FINTRACE CLI: python3 -m fintrace.cli <ledger.csv|statement.pdf> [expected_total]"""

import pathlib
import sys

from .pdf import from_upload

USAGE = ("usage: python3 -m fintrace.cli "
         "<ledger.csv|statement.pdf> [expected_total]")


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args or len(args) > 2 or args[0] in ("-h", "--help"):
        print(USAGE, file=sys.stderr if not args else sys.stdout)
        return 2 if not args or len(args) > 2 else 0
    try:
        data = pathlib.Path(args[0]).read_bytes()
    except OSError as exc:
        print(f"error: cannot read {args[0]}: {exc.strerror}",
              file=sys.stderr)
        return 1
    try:
        trace, _kind = from_upload(pathlib.Path(args[0]).name, data)
        report = trace.report_md()
        if len(args) == 2:
            result = trace.reconcile(float(args[1]))
            report += (f"\nReconciliation: total {result['total']} vs "
                       f"expected {result['expected']} "
                       f"(difference {result['difference']}, "
                       f"reconciled: {result['reconciled']})\n")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(report, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
