---
name: "kicad-schematics"
description: "Master KiCad schematic skill. Build, edit, validate, export KiCad circuit diagrams in this repo. Non-negotiables, KiCad operating discipline, definition of done, common failures, source of truth."
---

# KiCad schematics

Start at `.agents/AGENTS.md`. Use this skill for any circuit diagram or
schematic task: create from description, modify a generated `.kicad_sch`,
check connectivity, produce an image export. Tested against KiCad 9.0.8
(`/usr/bin/kicad-cli`, symbols `/usr/share/kicad/symbols`); headless.

## Non-negotiable rules

1. **1.27 mm grid.** Every symbol origin + wire endpoint a multiple of
   1.27 (50 mil). Off-grid -> ERC warnings + unreliable connections.
2. **Never guess pin coordinates.** Reference pins by name/number;
   `generator/kicadgen/symbols/resolve.py` resolves exact connection
   points. `.agents/SKILLS/kicad-geometry/SKILL.md`.
3. **Wires attach at pin connection points exactly.** One grid step away =
   open circuit.
4. **Junctions at wire endpoints.** Mid-span junction without splitting
   silently breaks the net. Generator routes labelled pin stubs.
5. **Every used symbol embedded** in `lib_symbols`. No invented `lib_id`;
   only installed libraries or project-local embedded namespaces
   (`KitchenAnalyzer:*`).
6. **`power:PWR_FLAG`** on any off-board-powered net, else
   `power_pin_not_driven`.
7. **Validate after every change.** Rendering != connected; ERC in loop.
8. **Look at the render.** ERC checks nets, not readability.
   `.agents/SKILLS/exports-validation/SKILL.md`.

## KiCad operating discipline

- **Inspect before editing:** list files, read sheet + project settings,
  `kicad-cli version`; `--help` per command.
- **Back up first:** timestamped `.bak`/git checkpoint before touching
  `.kicad_sch`/`.kicad_pro`/`.kicad_pcb`/libraries; never commit backups.
- **Prefer native symbols/footprints;** no invented pinout; breakouts =
  rectangle + exact pins.
- **Don't handcraft complex KiCad blindly;** generate/edit text but always
  validate by loading/exporting with installed KiCad.
- **Preserve design intent;** no renaming refs/nets/pins/sheet-paths
  without reason; never remove functionality to pass validation.
- **Don't suppress ERC/DRC;** explain each; exclude only with documented
  justification.
- **Keep exports with output,** not scattered; `output/`.
- **Ask before assuming** electrical values, part numbers, pinouts, board
  dimensions, power architecture, manufacturing.

## This repository

Convention: **spec in, sheet out**. `projects/<slug>/<slug>.py` pure
Python on `kicadgen` API; `python3 scripts/refresh_py_to_sch.py <slug>`
(no arg = every spec); `--export` adds ERC/netlist/SVG;
`output/<slug>/<slug>.kicad_sch` + `.kicad_pro`, not git-tracked; scripts
thin; source of truth `.kicad_sch`; no fabrication.
`.agents/SKILLS/schematic-authoring/SKILL.md`,
`.agents/SKILLS/repo-integration/SKILL.md`,
`.agents/SKILLS/reverse-pass/SKILL.md`.

## Source of truth + no fabrication

Generated `.kicad_sch` single source; SVG/PDF/netlist artifacts. Never
invent connections/values/pins/power/electrical. Unknown -> `UNKNOWN`/
`VERIFY`, `DRAFT-n`; pin map unknown -> ask; verify vs netlist.
`.agents/SKILLS/repo-integration/SKILL.md`.

## Common failures (symptom -> cause -> fix)

| Symptom | Cause | Fix |
| ------- | ----- | --- |
| Failed to load schematic | bare `(paper <w> <h>)` / malformed / bad stamp | `(paper "User" <w> <h>)`; keep `(version 20250114)(generator "eeschema")(generator_version "9.0")`; regenerate. `kicad-format` |
| ERC `pin_not_connected` | off-grid / rounding | snap 1.27 mm; recompute pin pos. `kicad-geometry` |
| ERC `label_dangling` | label off anchor | place on wire/pin endpoint |
| ERC `power_pin_not_driven` | no driver | `power:PWR_FLAG` |
| Net split in two | mid-span junction | split wire at junction |
| Symbol no pins | unit sub-symbol renamed | check `Name_1_1`. `kicad-format` |
| Two nets read as one | multi-unit one instance | one placement per unit `(unit N)`. `layout-engine` |
| SVG border/title | drawing sheet | `--exclude-drawing-sheet`. `kicad-cli` |
| kicad-cli can't find symbols | library path | `KICAD9_SYMBOL_DIR`/install. `kicad-paths` |

Full table `.agents/SKILLS/kicad-geometry/SKILL.md`. CLI troubleshooting
`.agents/SKILLS/kicad-cli/SKILL.md`.

## Definition of done

- Change implemented; native file opens in installed KiCad.
- `python3 scripts/refresh_py_to_sch.py <slug> --export`; ERC results
  honest; no unexplained new warnings; `kicad-cli sch erc
  --severity-all --exit-code-violations` reviewed.
- Netlist/labels + visual check confirm connectivity; no unexpected
  `unconnected-*`. `.agents/SKILLS/exports-validation/SKILL.md`.
- Exports regenerated + inspected; concise summary; risks + UNKNOWNs.
- Nothing committed/pushed/ordered without explicit authorization.
- `git status --short` + `git diff --check`. `.agents/SKILLS/repo-integration/SKILL.md`.

## Validation philosophy

Successful export != correct circuit. Pipeline checks syntax,
connectivity, readability; can't know physical facts. Those come from
spec author vs hardware docs; unknowns `UNKNOWN`/`VERIFY`, never invented.
