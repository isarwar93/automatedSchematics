---
name: "exports-validation"
description: "Validate generated KiCad schematics: kicad-cli ERC, netlist, SVG, PDF; connectivity check; SVG readback; visual review; definition of done. Use scripts/refresh_py_to_sch.py --export or kicad-cli directly."
---

# Exports, validation, definition of done

Canonical detail: `.agents/AGENTS.md`. Pipeline uses
`scripts/refresh_py_to_sch.py`, not hand-typed commands. Rule form:
 CLI details:
 `.agents/SKILLS/kicad-cli/SKILL.md`.

## Pipeline

```bash
# Build from a project spec (pure Python, projects/<slug>/<slug>.py)
python3 scripts/refresh_py_to_sch.py <slug> -o output/<slug>/<slug>.kicad_sch

# Build every project spec at once
python3 scripts/refresh_py_to_sch.py

# ERC / netlist / SVG via kicad-cli in one step
python3 scripts/refresh_py_to_sch.py <slug> --export

#...or run kicad-cli directly
kicad-cli sch erc --severity-error --severity-warning -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch export netlist -o output/<slug>/<slug>.net output/<slug>/<slug>.kicad_sch
kicad-cli sch export svg --exclude-drawing-sheet -o output/<slug>/<slug>-svg output/<slug>/<slug>.kicad_sch
```

Generated schematics go to the output path (not tracked; `output/`
ignored). `refresh_py_to_sch.py`: 0 every project written clean; 1
spec/tooling error or (with `--export`) any ERC violations. `Design.generate`
raw returns 0/1/2. Real ERC errors fail. Warnings about project symbol
namespaces (`KitchenAnalyzer:*`) not in `sym-lib-table` are expected;
violation count is what matters.

## Connectivity check

The `--export` netlist summary is the intended wiring check. Read it;
confirm each named net lists exactly the component/pin pairs the spec
declares; no unexpected `unconnected-*`; deliberately open pins only.

`Failed to load schematic`: compare sheet header + uuid wiring byte for
byte against writer output (`generator/kicadgen/drawing/writer.py`);
regenerate `python3 scripts/refresh_py_to_sch.py <slug>`; do not bump
version stamp.
`.agents/SKILLS/kicad-format/SKILL.md`.

## Validation order after every change

```bash
kicad-cli sch erc --severity-all --exit-code-violations -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch export netlist -o output/<slug>/<slug>.net output/<slug>/<slug>.kicad_sch
kicad-cli sch export svg --exclude-drawing-sheet -o output/<slug>/<slug>-svg output/<slug>/<slug>.kicad_sch
# render PNG to look at it
```

Or all kicad-cli checks in one step: `... --export`.

## Read the SVG back

Export is text; read like source; check each sheet: each named net
appears at its pins; every symbol value renders once and reads correctly;
deliberately unconnected pins marked no-connect or label; nothing that
should be wired shows `unconnected-*`; UNKNOWN/VERIFY render.

## Visual + electrical review

Render to PNG and LOOK. Rough-but-legible beats perfect-but-unloaded.
Watch overlapping symbols, colliding labels, clipped edges, one name for
two nets. Then electrical review (supply ranges, logic levels, pull-ups,
series resistors, connector polarity) per `.agents/AGENTS.md`. Clean
export alone is not production readiness.

Text-overlap ground truth: `.agents/SKILLS/layout-engine/SKILL.md`
(SVG anchor audit, 0 pairs). Geometry rules + symptom table:
`.agents/SKILLS/kicad-geometry/SKILL.md`.

## Definition of done

- Requested change implemented; native file opens in installed KiCad.
- ERC ran; results honest; no unexplained new warnings.
- Netlist/labels + visual check confirm intended connectivity.
- Exports generated and checked; regenerated after every change.
- Concise summary; remaining risks + UNKNOWNs.
- Nothing committed, pushed, or ordered without explicit authorization.

## Git discipline

`git status --short` + `git diff --check` before and after editing.
Summarize files changed, electrical changes, assumptions, ERC results,
unverified items.

---

# Exports, validation and definition of done

Canonical detail: `.agents/AGENTS.md`.

## The pipeline (use `scripts/refresh_py_to_sch.py`, not hand-typed commands)

```bash
# Build a schematic from a project spec (pure Python, projects/<slug>.py)
python3 scripts/refresh_py_to_sch.py <slug> -o output/<slug>/<slug>.kicad_sch

# Build every project spec at once
python3 scripts/refresh_py_to_sch.py

# Run ERC / netlist / SVG via kicad-cli in one step,
# or use the kicad-cli commands directly
python3 scripts/refresh_py_to_sch.py <slug> --export
kicad-cli sch erc --severity-error --severity-warning -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch export netlist -o output/<slug>/<slug>.net output/<slug>/<slug>.kicad_sch
kicad-cli sch export svg --exclude-drawing-sheet -o output/<slug>/<slug>-svg output/<slug>/<slug>.kicad_sch
```

Generated schematics are written to the output path you pass to the generator (not tracked in the repo; `output/` is ignored). Real ERC errors fail. ERC warnings about project symbol namespaces (`KitchenAnalyzer:*`) not being in a `sym-lib-table` are expected and benign; the ERC violation count is what matters.

Connectivity check: the `--export` netlist summary is the intended wiring
check. Read it and confirm each named net lists exactly the component/pin
pairs the spec declares, with no unexpected `unconnected-*` entries.

If the CLI prints `Failed to load schematic`, compare the sheet header and uuid wiring byte for byte against what the writer emits (`generator/kicadgen/drawing/writer.py`; regenerate with `python3 scripts/refresh_py_to_sch.py <slug>`). Do not bump the version stamp.

## Read the SVG back

The export is text. Read it like source and check for each sheet:

- Each named net appears at the pins it connects.
- Every symbol value renders once and reads correctly.
- Deliberately unconnected pins carry no-connect or label markers; a pin
  that should be wired never shows `unconnected-*` in the netlist.
- The UNKNOWN and VERIFY notes render as text.

## Visual check and electrical review

Rendering to PNG and looking at it is not optional; a rough but legible
export beats a perfect file that never loads. Watch for overlapping
symbols, colliding labels, clipped edges and one net name used for two
nets. Then run the electrical review checklist in
`.agents/AGENTS.md` (supply ranges, logic levels, pull-ups, series
resistors, connector polarity) before calling anything production ready.
A successful export alone is never proof of production readiness.

## Definition of done (per `.agents/AGENTS.md`)

- The requested change is implemented and the native file opens in the
  installed KiCad version.
- ERC ran; results are reported honestly; no unexplained new warnings.
- Netlist/labels and the visual check confirm the intended connectivity.
- Exports generated and checked.
- The user gets a concise summary with remaining risks and UNKNOWNs.
- Nothing is committed, pushed or an order placed without explicit
  authorization.
