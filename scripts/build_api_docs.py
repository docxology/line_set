#!/usr/bin/env python3
"""Write or check the generated API reference under ``docs/api/index.md``.

The package owns the AST reader and deterministic renderer; this script
supplies the operator-facing command only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from line_set.api_docs import (
    API_INDEX,
    PROJECT_ROOT,
    check_api_index,
    write_api_index,
)


def main() -> None:
    """Regenerate the API index or fail when the committed copy is stale."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write", action="store_true", help="regenerate docs/api/index.md"
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="fail when docs/api/index.md differs from generator output",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="repository root to inspect (defaults to this checkout)",
    )
    args = parser.parse_args()
    if not args.write and not args.check:
        parser.error("one of the arguments --write --check is required")

    if args.write:
        path = write_api_index(args.root)
        print(f"wrote {path.relative_to(args.root).as_posix()}")
        return
    if check_api_index(args.root):
        print(f"{API_INDEX.as_posix()} is current")
        return
    print(
        f"{API_INDEX.as_posix()} is out of date; run "
        "'uv run --no-sync python scripts/build_api_docs.py --write'",
        file=sys.stderr,
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
