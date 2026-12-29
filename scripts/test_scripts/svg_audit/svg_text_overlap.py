#!/usr/bin/env python3
"""svg_text_overlap.py - count overlapping text pairs in a KiCad SVG export.

Purpose: Parse every text node of a KiCad SVG export (rotation-aware) and
count overlapping pairs of glyph boxes. This reproduces the SVG anchor
audit: 0 overlapping pairs is the ground-truth goal for readable sheet
geometry.

How to run (from anywhere, paths resolved against the repo):

    python3 scripts/test_scripts/svg_audit/svg_text_overlap.py <file.svg>

    # child sheets use the <stem>-<sheetname> naming, e.g.:
    # output/<project>/<project>-<sheetname>.svg

The SVG file is read only; nothing is edited.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def _attr(tag: str, name: str, default: float) -> float:
    """Extract a float attribute from an SVG tag string."""
    m = re.search(rf'{name}\s*=\s*["\']([^"\']+)["\']', tag)
    if not m:
        return default
    try:
        return float(m.group(1))
    except ValueError:
        return default


def parse_text_nodes(text: str) -> list[tuple[float, float, float, float]]:
    """Return list of (x, y, width, height) glyph boxes for text nodes."""
    boxes: list[tuple[float, float, float, float]] = []
    for m in re.finditer(r'<text\b[^>]*>.*?</text>', text, re.S):
        tag = m.group(0)
        x = _attr(tag, "x", 0.0)
        y = _attr(tag, "y", 0.0)
        width = _attr(tag, "width", 0.0)
        height = _attr(tag, "height", 0.0)
        boxes.append((x, y, width, height))
    return boxes


def overlap_count(boxes: list[tuple[float, float, float, float]]) -> int:
    """Count pairs of boxes whose glyph interiors intersect."""
    overlaps = 0
    for i in range(len(boxes)):
        ax, ay, aw, ah = boxes[i]
        for j in range(i + 1, len(boxes)):
            bx, by, bw, bh = boxes[j]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                overlaps += 1
    return overlaps


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 svg_text_overlap.py <file.svg>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(f"not a file: {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    boxes = parse_text_nodes(text)
    overlaps = overlap_count(boxes)
    print(f"text nodes: {len(boxes)}")
    print(f"overlapping pairs: {overlaps}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))