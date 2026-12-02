"""Command line for the golden-path scaffolder.

Examples:
    python -m scaffolder new payments-api --team payments --out ./repos
    python -m scaffolder new payments-api --team payments --out ./repos --dry-run
"""

from __future__ import annotations

import argparse
import sys

from .generate import generate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="generate a service repo from the golden template")
    new.add_argument("name", help="service name (lowercase, hyphens ok)")
    new.add_argument("--team", required=True, help="owning team slug")
    new.add_argument("--out", default=".", help="directory to create the repo in")
    new.add_argument("--dry-run", action="store_true",
                     help="print the planned tree without writing anything")
    args = parser.parse_args(argv)

    paths = generate(args.name, args.team, args.out, dry_run=args.dry_run)
    verb = "would create" if args.dry_run else "created"
    for path in paths:
        print(f"{verb}: {path}")
    print(f"{len(paths)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
