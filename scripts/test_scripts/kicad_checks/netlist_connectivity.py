#!/usr/bin/env python3
"""netlist_connectivity.py - summarize named nets and their connected pins.

Purpose: Parse a kicad-cli netlist and print each named net with its
component/pin pairs. Useful after a generation run to confirm the intended
wiring matches what the spec declared, without opening KiCad.

How to run (from anywhere, paths resolved against the repo):

    python3 scripts/test_scripts/kicad_checks/netlist_connectivity.py <file.net>

    # or against any kicadsexpr netlist file

The netlist is read only; nothing is edited.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def parse_nets(text: str) -> dict[str, list[tuple[str, str]]]:
    """Return {net_name: [(ref, pin), ...]} from a kicadsexpr netlist."""
    nets: dict[str, list[tuple[str, str]]] = {}
    # A net block looks like: (net (code N) (name "NET") ... (node (ref "R1") (pin "1")) ...)
    block_re = re.compile(r'\(net\b.*?\n\)', re.S)
    for block in block_re.findall(text):
        name_m = re.search(r'\(name\s+"([^"]+)"', block)
        if not name_m:
            continue
        name = name_m.group(1)
        pins: list[tuple[str, str]] = []
        node_re = re.compile(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)')
        for node in node_re.findall(block):
            pins.append((node[0], node[1]))
        nets.setdefault(name, []).extend(pins)
    return nets


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 netlist_connectivity.py <file.net>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"not a file: {path}", file=sys.stderr)
        return 2
    nets = parse_nets(path.read_text(encoding="utf-8"))
    print(f"named nets: {len(nets)}")
    for name in sorted(nets):
        pins = nets[name]
        print(f"  {name}: {len(pins)} pin(s)")
        for ref, pin in pins[:5]:
            print(f"    {ref}.{pin}")
        if len(pins) > 5:
            print(f"    ... and {len(pins) - 5} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))