#!/usr/bin/env python3
"""erc_summary.py - summarize kicad-cli ERC report violations by type.

Purpose: Parse a kicad-cli sch erc --format json report and print how many
violations exist per ERC category (e.g. pin_not_connected, label_dangling). This
summarizes the failure class that dominates after a generation run so you can
spot which issue area needs attention first.

How to run (from anywhere, paths resolved against the repo):

    python3 scripts/test_scripts/kicad_checks/erc_summary.py <erc_report.json>

The report file must be produced by kicad-cli sch erc; this script only reads it,
never edits anything.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def summarize(path: Path) -> dict[str, int]:
    """Return {erc_type: count} for all violation entries in the JSON report."""
    data = json.loads(path.read_text(encoding="utf-8"))
    violations = data.get("violations", [])
    return Counter(v.get("type", "unknown") for v in violations)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 erc_summary.py <erc_report.json>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"not a file: {path}", file=sys.stderr)
        return 2
    counts = summarize(path)
    if not counts:
        print("no violations found")
        return 0
    total = sum(counts.values())
    print(f"ERC violations total: {total}")
    for erc_type, count in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {count:5d}  {erc_type}")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))