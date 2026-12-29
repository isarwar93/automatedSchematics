---
name: "schematic-authoring"
description: "Write a pure-Python spec describing a circuit: components, pins, nets, custom symbols, placement, sheet annotations, block frames, hierarchical sheets, connecting blocks, layout beauty."
---

# Schematic authoring

Sheets are generated, never hand-authored. Write a spec, generate, inspect. A hand-written sheet with wires but an empty `(lib_symbols)` stub produces `Failed to load schematic`; generation never emits that shape.

## Authoring workflow

1. Describe the circuit in pure Python.
2. Generate and check in one step.
3. Inspect: ERC report, net summary, SVG render, then open in KiCad.

## Spec rules

- Symbols are `"Library:Name"` ids from installed KiCad libraries.
- Symbols with no library coverage are declared with `custom_symbol(...)` + `pin(...)`. Do not assign PCB footprints until physical pinout confirmed.
- Pins are referenced by name or number (`mcu.GPIO13`, `j1.pin(1)`); never by coordinate.
- Nets are `connect(pin, pin, name="NET_NAME")`. A named net appears as a label in the schematic and in the netlist. A one-pin net is allowed (stub); validation warns dangles.
- Component values and footprints are never invented. Mark unknowns `UNKNOWN`/`VERIFY`; keep title revision `DRAFT-n` until confirmed.
- Paper: named size or custom mm.
- Optional `block` groups layout columns.
- Optional `at=(x,y)` snapped to the 1.27 mm grid pins a component to an exact spot instead of the column-flow spot.
- Sheet annotations `design.line(...)`, `design.text(...)` are absolute sheet mm with no electrical role.
- Block frames: `design.mark_blocks(...)`, `design.block_boxes(...)`.
- Hierarchical sheets: `design.add_sheet(title, filename, child, pins=[...])` where the child is built after the parent.

## Generated-sheet facts

- Header `(version 20250114)`, `(generator "eeschema")`, `(generator_version "9.0")`. Requires KiCad 9. Do not bump the stamp.
- Every object carries a fresh UUID v4 on every run; never copy a UUID; never expect identical UUIDs across runs.
- Used symbols are embedded under `(lib_symbols...)`; custom symbols live in the project symbol namespace; nothing references an unembedded symbol.
- `sheet_instances` sits near the end with `(page "1")`, then `(embedded_fonts no)`.
- Multi-unit symbols: one placement per unit `(unit N)`, stored Reference plain, rendered `U5A`/`U5B`. Never place a multi-unit symbol as one instance (units superimpose identical pin coordinates).

## Writing style

No em dash anywhere. Short sentences, one idea each, ~20 words. Technical, honest, no exaggeration. Keep `UNKNOWN`/`VERIFY` consistent.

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
| kicad-cli cannot find symbols | library path | set `KICAD9_SYMBOL_DIR` or install `kicad-symbols` |

ERC checks nets, not readability: look at the render every time.

## Definition of done

- Change implemented; native file opens in installed KiCad.
- ERC ran; results are reported honestly; no unexplained new warnings.
- Netlist/labels + visual check confirm connectivity.
- Exports generated and checked; concise summary; risks + UNKNOWNs.
- Nothing committed, pushed, or ordered without explicit authorization.

## Validation philosophy

Successful export != correct circuit. Pipeline checks syntax, connectivity, readability; can't know physical facts. Those come from spec author vs hardware docs; unknowns `UNKNOWN`/`VERIFY`, never invented.
