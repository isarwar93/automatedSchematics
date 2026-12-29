---
name: "kicad-geometry"
description: "KiCad geometry and connectivity: 1.27 mm grid, exact pin transform table, wire/junction rules, lib_symbols embedding, PWR_FLAG, no-connect, symptom-to-fix table. "
---

# Geometry, connectivity, common failures

From KiCad KiCad 9-tested `.agents/AGENTS.md`. Sheets are produced by
`generator/the generator package` over `the project spec` with
`the project build script`; rules apply no matter how a sheet is
made. Rule form:  Layout
detail: `.agents/SKILLS/layout-engine/SKILL.md`.

## Grid and connection rules

- Work on 1.27 mm (50 mil) grid. Every symbol origin + wire endpoint a
  multiple of 1.27. Off-grid gives ERC warnings + open circuits.
- Never guess pin coordinates. Connection point is `(at x y)` in library,
  not body edge. Compute with verified transform for library pin `(px,py)`
  and symbol at `(X,Y)`:

| rotation | schematic pin position |
| -------- | ---------------------- |
| 0        | (`X + px`, `Y - py`)   |
| 90       | (`X - py`, `Y - px`)   |
| 180      | (`X - px`, `Y + py`)   |
| 270      | (`X + py`, `Y + px`)   |

  Library symbols Y-up, schematic Y-down, hence negation. (Rule 45;
  `generator/the generator package/drawing/layout.py` `pin_projected`.) But specs
  reference pins by name/number; never place by coordinate.
- Wires attach at pin connection points exactly. One grid step away =
  open circuit; proximity is not connection.
- Junctions sit at wire endpoints. A junction mid-span without splitting
  silently splits the net. Generator routes labelled pin stubs.
- Every used symbol body embedded in `lib_symbols`; never reference a
  `lib_id` not confirmed in `installed symbol libraries` or sheet-defined.
- Add `power:PWR_FLAG` on any net powered from off-board, or ERC reports
  `power_pin_not_driven`.
- Unconnected pins get no-connect markers, or ERC reports them.

## Validation order after every change

`.agents/SKILLS/kicad-cli/SKILL.md`, `.agents/SKILLS/exports-validation/SKILL.md`.

## Symptom-to-fix table

| Symptom | Cause | Fix |
| ------- | ----- | --- |
| Failed to load schematic | bare custom paper `(paper <w> <h>)` | type first `(paper "User" <w> <h>)` |
| Failed to load schematic | malformed node, bad version stamp, wrong unit naming | regenerate + diff writer output; keep `(version 20250114) (generator "eeschema") (generator_version "9.0")` |
| ERC pin_not_connected although wire ends there | off-grid / rounding | snap 1.27 mm, recompute pin coords |
| ERC label_dangling | label off wire/pin endpoint | place label exactly on anchor |
| ERC power_pin_not_driven | power input no driver | add `power:PWR_FLAG` |
| Net split into two | junction mid-span on unsplit wire | split wire at junction |
| Symbol without pins | unit sub-symbol renamed/missing | check `(symbol "Name_1_1"` naming |
| Different nets read as one (short) | multi-unit as one instance; identical pin coords | one placement per unit `(unit N)`. `.agents/SKILLS/layout-engine/SKILL.md` |
| Dashed frame crosses labels/heading | `block_boxes` rectangle too small | `block_boxes` `x`/`y`/`width`/`height` are exact; set them to cover content manually; computed frames wrap content |
| Content past right page edge | heading room per sub-column | heading room frame-level once |
| Overridden component on neighbour | `at=` picked blindly | natural column x + y, or clear previous frame |
| SVG border/title block | drawing sheet included | `--exclude-drawing-sheet` |
| Wrong SVG filename | multi-sheet | `<project>-<sheetname>.svg` |
| kicad-cli cannot find symbols | library path | `the symbol directory env var` / install `kicad-symbols`. `.agents/SKILLS/kicad-paths/SKILL.md` |

---

# Geometry, connectivity and common failures

From the local, KiCad KiCad 9-tested skill
`.agents/AGENTS.md`. Sheets are produced by the generator
(`generator/the generator package`, run over `the project specs` with `the project build script`);
the rules below apply no matter how a sheet is produced.

## Grid and connection rules

- Work on the 1.27 mm (50 mil) grid. Every symbol origin and wire endpoint
  is a multiple of 1.27. Off-grid endpoints give ERC warnings and open
  circuits.
- Never guess pin coordinates. A pin's connection point is its `(at x y)`
  in the library, not the body edge. Ask the builder or compute with the
  verified transform for a library pin `(px, py)` and symbol at `(X, Y)`:

| rotation | schematic pin position |
| -------- | ---------------------- |
| 0        | (`X + px`, `Y - py`)   |
| 90       | (`X - py`, `Y - px`)   |
| 180      | (`X - px`, `Y + py`)   |
| 270      | (`X + py`, `Y + px`)   |

  Library symbols are Y-up, the schematic Y-down, hence the negation.
- Wires attach at pin connection points exactly. One grid step away is an
  open circuit, and proximity is not connection.
- Junctures sit at wire endpoints. A junction dropped mid-span without
  splitting the wire silently splits the net.
- Every used symbol body is embedded in `lib_symbols`; never reference a
  `lib_id` that is not confirmed in `installed symbol libraries` or defined
  in the sheet namespace.
- Add a `power:PWR_FLAG` on any net powered from off-board, or ERC reports
  `power_pin_not_driven`.
- Unconnected pins get no-connect markers, or ERC reports them.

## Validation order after every change

```bash
kicad-cli sch erc --severity-all --exit-code-violations -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch export netlist -o output/<slug>/<slug>.net output/<slug>/<slug>.kicad_sch
kicad-cli sch export svg --exclude-drawing-sheet -o output/<slug>/<slug>-svg output/<slug>/<slug>.kicad_sch
pdftocairo -png -r 150 -singlefile output/<slug>/<slug>.pdf output/<slug>/<slug>
```

Or run all the kicad-cli checks in one step: `the project build script <slug> --export`.

ERC checks nets, not readability: look at the render every time.

## Symptom-to-fix table

| Symptom | Cause | Fix |
| ------- | ----- | --- |
| Failed to load schematic | bare custom paper `(paper <w> <h>)` | the parser wants the type first: `(paper "User" <w> <h>)` |
| Failed to load schematic | malformed node, bad version stamp, wrong unit naming | regenerate with `the project build script <slug>` and diff against what `generator/the generator package/drawing/writer.py` emits; keep `(version 20250114) (generator "eeschema") (generator_version "9.0")` |
| ERC pin_not_connected although a wire ends there | off-grid or rounding mismatch | snap to 1.27 mm grid, recompute pin coordinates |
| ERC label_dangling | label off a wire or pin endpoint | place the label exactly on the anchor |
| ERC power_pin_not_driven | power input with no driver | add `power:PWR_FLAG` on the net |
| Net split into two | junction mid-span on an unsplit wire | split the wire at the junction |
| Symbol appears without pins | unit sub-symbol renamed or missing | check `(symbol "Name_1_1"` naming |
| Different nets read as one (short) | multi-unit symbol placed as one instance: identical pin coordinates superimpose | one placement per unit (the engine's unit rows); check the file has one `(symbol...)` instance per unit with `(unit N)` |
| Dashed frame line crosses labels or the heading | declared `block_boxes` rectangle too small | `block_boxes` `x`/`y`/`width`/`height` are exact; set them to cover content manually; computed frames wrap content |
| Sheet content runs past the right page edge | heading text room booked per sub-column | heading room belongs at frame level only (reserved once in `_block_frames`) |
| Overridden component lands on a neighbour | `at=(x, y)` picked without checking the natural spot | keep the natural column x and move in y, or clear the previous block's frame; the frame wraps the override but never moves neighbours |
| SVG shows border/title block | drawing sheet included | add `--exclude-drawing-sheet` |
| Wrong SVG filename | multi-sheet project | output is `<project>-<sheetname>.svg` |
| kicad-cli cannot find symbols | library path | set `the symbol directory env var` or install `kicad-symbols` |
