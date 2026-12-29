---
name: "kicad-schematics"
description: "KiCad schematic skill: build, edit, validate, export circuit diagrams. Non-negotiable rules, operating discipline, definition of done, common failures."
---

# KiCad schematics

Use this skill for any circuit diagram or schematic task: create from description, modify a `.kicad_sch`, check connectivity, produce an image export. Tested against KiCad KiCad 9 (`kicad-cli`, symbol libraries).

## Non-negotiable rules

1. **1.27 mm grid.** Every symbol origin + wire endpoint a multiple of 1.27 (50 mil). Off-grid -> ERC warnings + unreliable connections.
2. **Never guess pin coordinates.** Reference pins by name/number. Compute connection points with verified transform for library pin `(px,py)` and symbol at `(X,Y)`.
3. **Wires attach at pin connection points exactly.** One grid step away = open circuit; proximity is not connection.
4. **Junctions sit at wire endpoints.** A junction mid-span without splitting silently splits the net.
5. **Every used symbol embedded** in `lib_symbols`. No invented `lib_id`; only installed libraries or project-local embedded namespaces.
6. **`power:PWR_FLAG`** on any net powered from off-board, or ERC reports `power_pin_not_driven`.
7. **Validate after every change.** Rendering != connected; ERC in loop.
8. **Look at the render.** ERC checks nets, not readability. Read SVG export for visual check.

## KiCad operating discipline

- **Inspect before editing:** list files, read sheet + project settings, `kicad-cli version`; `--help` per command.
- **Back up first:** timestamped backup before touching schematic files; never commit backups.
- **Prefer native symbols/footprints;** no invented pinout; breakouts = rectangle + exact pins.
- **Don't handcraft complex KiCad blindly;** always validate by loading/exporting with installed KiCad.
- **Preserve design intent;** no renaming refs/nets/pins/sheet-paths without reason; never remove functionality to pass validation.
- **Don't suppress ERC/DRC;** explain each; exclude only with documented justification.
- **Keep exports with output,** not scattered.
- **Ask before assuming** electrical values, part numbers, pinouts, board dimensions, power architecture, manufacturing.

## Common failures (symptom -> cause -> fix)

| Symptom | Cause | Fix |
| ------- | ----- | --- |
| Failed to load schematic | bare `(paper <w> <h>)` / malformed / bad stamp | type first `(paper "User" <w> <h>)`; regenerate |
| Failed to load schematic | malformed node, bad version stamp, wrong unit naming | regenerate; keep `(version 20250114) (generator "eeschema") (generator_version "9.0")` |
| ERC `pin_not_connected` although wire ends there | off-grid / rounding | snap to 1.27 mm grid, recompute pin coordinates |
| ERC `label_dangling` | label off wire/pin endpoint | place label exactly on anchor |
| ERC `power_pin_not_driven` | power input with no driver | add `power:PWR_FLAG` on the net |
| Net split into two | junction mid-span on unsplit wire | split wire at the junction |
| Symbol appears without pins | unit sub-symbol renamed or missing | check `(symbol "Name_1_1"` naming |
| Different nets read as one (short) | multi-unit symbol placed as one instance: identical pin coords | one placement per unit (the engine's unit rows) |
| Dashed frame crosses labels or the heading | declared `block_boxes` rectangle too small | `block_boxes` `x`/`y`/`width`/`height` are exact; set them to cover content manually |
| SVG shows border/title block | drawing sheet included | add `--exclude-drawing-sheet` |
| kicad-cli cannot find symbols | library path | set `the symbol directory env var` or install `kicad-symbols` |

ERC checks nets, not readability: look at the render every time.

## Definition of done

- Change implemented; native file opens in installed KiCad.
- ERC ran; results are reported honestly; no unexplained new warnings.
- Netlist/labels + visual check confirm connectivity.
- Exports generated and checked; concise summary; risks + UNKNOWNs.
- Nothing committed, pushed, or ordered without explicit authorization.

## Validation philosophy

Successful export != correct circuit. Pipeline checks syntax, connectivity, readability; can't know physical facts. Those come from spec author vs hardware docs; unknowns `UNKNOWN`/`VERIFY`, never invented.
