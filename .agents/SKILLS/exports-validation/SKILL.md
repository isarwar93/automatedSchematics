---
name: "exports-validation"
description: "Validate generated KiCad schematics: kicad-cli ERC, netlist, SVG, PDF; connectivity check; SVG readback; visual review; definition of done."
---

# Exports, validation, definition of done

Canonical detail: .agents/AGENTS.md.

## Pipeline

1. Build from a project spec (pure Python).
2. Build every project spec at once.
3. Run ERC / netlist / SVG via kicad-cli in one step.

## The pipeline (use the project build script, not hand-typed commands)

Build a schematic from a project spec:

python3 the project build script <slug> --export

Run ERC / netlist / SVG via kicad-cli directly:

kicad-cli sch erc --severity-error --severity-warning -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch export netlist -o output/<slug>/<slug>.net output/<slug>/<slug>.kicad_sch
kicad-cli sch export svg --exclude-drawing-sheet -o output/<slug>/<slug>-svg output/<slug>/<slug>.kicad_sch

## Read the SVG back

Export is text; read like source; check each sheet:

- Each named net appears at its pins.
- Every symbol value renders once and reads correctly.
- Deliberately unconnected pins carry no-connect or label markers.
- A pin that should be wired never shows unconnected-* in the netlist.
- The UNKNOWN and VERIFY notes render as text.

## Visual check and electrical review

Rendering to PNG and looking is not optional; a rough but legible export beats a perfect file that never loads. Watch for overlapping symbols, colliding labels, clipped edges and one net name used for two nets. Then run the electrical review checklist in .agents/AGENTS.md before calling anything production ready. A successful export alone is never proof of production readiness.

## Definition of done (per .agents/AGENTS.md)

- The requested change is implemented and the native file opens in the installed KiCad version.
- ERC ran; results are reported honestly; no unexplained new warnings.
- Netlist/labels and the visual check confirm the intended connectivity.
- Exports generated and checked.
- The user gets a concise summary with remaining risks and UNKNOWNs.
- Nothing is committed, pushed or an order placed without explicit authorization.
