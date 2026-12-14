---
name: "schematic-authoring"
description: "Write a kicadgen project spec in pure Python under projects/<slug>/<slug>.py. Components, pins, nets, custom symbols, placement, sheet annotations, block frames, hierarchical sheets, connecting blocks, layout beauty. Generated sheets, never hand-authored."
---

# Schematic authoring

Sheets in this repository are generated, never hand-authored. Write a
spec, run the script, inspect the result. A hand-written sheet with wires
but an empty `(lib_symbols)` stub produces `Failed to load schematic`;
the generator never emits that shape. Full API in
`projects/README.md`; rule detail in

## Authoring workflow

```bash
# 1. Describe the circuit in pure Python
$EDITOR projects/<slug>/<slug>.py

# 2. Generate and check in one step
python3 scripts/refresh_py_to_sch.py <slug> --export

# 3. Inspect: ERC report, net summary, SVG render, then open in KiCad
```

## Spec rules

- Symbols are `"Library:Name"` ids from installed KiCad libraries.
  Confirm a `lib_id` with `scripts/search.sh` before copying it in.
- Symbols no library covers (boards, breakout modules) are declared with
  `custom_symbol(...)` + `pin(number, name, etype, side)`. Do not assign
  PCB footprints until the physical pinout is confirmed.
- Pins are referenced by name or number (`mcu.GPIO13`, `j1.pin(1)`);
  never by coordinate. `generator/kicadgen/drawing/layout.py` owns
  coordinates. `GPIO<n>`/`IO<n>` aliases; case-insensitive.
- Nets are `connect(pin, pin, name="NET_NAME")`. A named net appears as a
  label and in the netlist. A one-pin net is allowed; validation warns it
  dangles. Unnamed nets get auto names.
- Component values and footprints are never invented. Mark unknowns
  `UNKNOWN`/`VERIFY`; keep title revision `DRAFT-n` until confirmed. See

- `Component(ref, symbol, value="", footprint="", block="", unit=1,
  rot=0, at=None, position_type="absolute")`.
- Paper: named size (`A4`, `A3`) or custom mm (`Design(width=, height=)`,
  emitted as `(paper "User" <w> <h>)`). Prefer a size that fits content.
- `block` (`power`, `controller`, `interface`, `connector`, `misc`;
  unknown slugs allowed) groups layout columns. See
  `.agents/SKILLS/layout-engine/SKILL.md`.
- Optional `at=(x, y)` mm, snapped to 1.27 mm, pins an exact spot;
  `position_type="absolute"` (default) reads page mm, `"relative"`
  offsets from the own block's frame top-left (`(0, 0)` is that corner,
  so the spec survives the block moving). Frame still wraps it, later
  rows chain below, engine never rearranges neighbours. Natural column
  x + y-only move is safest. Use sparingly.
- Sheet annotations: `design.line(...)`, `design.text(...)` (absolute
  sheet mm, no electrical role). Block frames: `design.mark_blocks(...)`,
  `design.block_boxes(...)`. See `.agents/SKILLS/layout-engine/SKILL.md`.
- Hierarchical sheets: `design.add_sheet(title, filename, child,
  pins=[(name, direction),...])`. `child` built after parent; pin names
  must be child nets; parent uses same-named local label. See
  `.agents/SKILLS/reverse-pass/SKILL.md` for round trip.

## Generated-sheet facts (not arranged by hand)

- Header `(version 20250114)`, `(generator "eeschema")`,
  `(generator_version "9.0")`. Requires KiCad 9. Do not bump the stamp.
- Every object carries a fresh UUID v4 on every run; never copy a UUID;
  never expect identical UUIDs across runs.
- Used symbols embedded under `(lib_symbols...)`; custom symbols in
  project namespace `<ProjectName>:<Symbol>`; nothing references an
  unembedded symbol.
- `sheet_instances` near end with `(page "1")`, then `(embedded_fonts no)`.
- Multi-unit symbols place as one instance per unit (`(unit N)`, rendered
  "U5A"/"U5B"). See
- There is no file-based spec format; never add YAML/JSON specs.


## Folder convention

`projects/<slug>/<slug>.py` entry spec named after folder; helper/child
`.py` files alongside; project folder on `sys.path`; only entry executed;
`design` named `design` or last `Design` built is generated. Custom
symbol namespaces follow slug (`KitchenAnalyzer:*`); output stem equals
slug; one project per slug. Proven template: copy an existing spec. See
`projects/README.md`, `.agents/SKILLS/repo-integration/SKILL.md`.

## Writing style (sheet text + captions)

No em dash anywhere. `label: value`, a comma, or a second short sentence.
Short sentences, one idea each, ~20 words. Technical, honest, no
exaggeration. Keep UNKNOWN/VERIFY consistent. Circuits from KiCad exports
only.

---

# Authoring a schematic sheet

Canonical detail: `.agents/AGENTS.md` (workflow and definition of done).

Sheets in this repository are generated, never hand-authored. Write a spec,
run the script, and inspect the result. A hand-written sheet with wires but
an empty `(lib_symbols)` stub is what produces the error
`Failed to load schematic`; the generator never emits that shape.

## The authoring workflow

```bash
# 1. Describe the circuit in pure Python
$EDITOR projects/<slug>.py

# 2. Generate and check in one step
python3 scripts/refresh_py_to_sch.py <slug> --export

# 3. Inspect: ERC report, net summary, SVG render, then open in KiCad
```

## Spec rules

- Symbols are `"Library:Name"` ids from the installed KiCad libraries.
  Confirm a `lib_id` with `scripts/search.sh` before copying it into a spec.
- Symbols that no library covers (boards, breakout modules) are declared
  with `custom_symbol(...)`: project nickname, reference prefix, value, and
  a logical pin list. Do not assign PCB footprints to such symbols until
  the physical pinout is confirmed.
- Pins are referenced by name or number (`mcu.GPIO13`, `j1.pin(1)`).
  Never by coordinate; `generator/kicadgen/drawing/layout.py` owns coordinates.
- Nets are `connect(pin, pin, name="NET_NAME")` calls. A named net appears
  as a label in the schematic and in the netlist. A one-pin net is allowed
  and reads as a deliberate stub; validation warns that it dangles.
- Component values and footprints are never invented. Mark unknowns
  `UNKNOWN` or `VERIFY` and keep the title-block revision at `DRAFT-n`
  until confirmed.
- Paper: a named size (`A4`, `A3`) or a custom size in millimetres
  (`Design(width=220, height=180)`), which the writer emits as the verified
  KiCad node `(paper "User" <width> <height>)`. Prefer a size that fits the
  content.
- The optional `block` field groups components into layout columns
  (`power`, `controller`, `interface`, `connector`). New slugs are allowed;
  the layout engine allocates a column per block.
- An optional `at=(x, y)` (mm, snapped to the 1.27 mm grid) pins a
  component to an exact position instead of its column-flow spot. Later
  unit rows chain below it; the engine never rearranges neighbours.
  `position_type="relative"` reads `at` relative to the own block's
  frame top-left (`(0, 0)` is that corner; the declared rectangle for a
  `block_boxes` block, else the computed frame segment of its band);
  the default `"absolute"` reads page coordinates.
  Keeping the component's natural column x and moving only in y is the
  safe default. Component placement does not rewrite block placement;
  use `design.block_boxes(...)` for a block's exact rectangle. Use
  sparingly; see `layout-engine`.
- `design.block_boxes({...})` overrides per-block frame rectangles
  (x, y, width, height in sheet mm). Every value is exact: x/y/width/
  height are the only truth for that block's drawn frame; it is not
  clamped, grown for content, or used to shift later blocks.

## Header and structure facts

These are properties of generated sheets, not things you arrange by hand:

- Header is `(version 20250114)`, `(generator "eeschema")`,
  `(generator_version "9.0")`. Requires KiCad 9. Do not bump or alter the
  stamp; KiCad itself rewrites it when upgrading.
- Every object carries a fresh UUID v4 on every run. Never copy a UUID
  from another object, and never diff two runs expecting identical UUIDs.
- Symbols used by instances are embedded under `(lib_symbols...)`;
  custom symbols live in the project namespace (`<ProjectName>:<Symbol>`,
  following the project slug). No instance references an unembedded symbol.
- `sheet_instances` sits near the end with `(page "1")`, then
  `(embedded_fonts no)`.

## Per-project naming

- Custom symbol namespaces follow the project slug, so the
  kitchen-analyzer project uses `KitchenAnalyzer:*`. A second project
  declares its own nickname and never borrows another project's namespace.
- One spec per project slug in `projects/`; the output stem equals the
  slug (`output/<slug>/<slug>.kicad_sch`). Block frames come from
  `design.mark_blocks(...)`: a dashed rectangle per functional block
  (heading inside the top-left, sized from the placed geometry, over-tall
  blocks flow into a second sub-column inside the same frame; rows use a
  dynamic pitch derived from the real pin extents). Plain graphics use
  `design.line(...)` / `design.text(...)`.

## Connecting blocks

A net is how blocks connect electrically. Blocks are layout columns via
each component's `block=` field; connectivity comes from shared net
names, not physical closeness.

- `connect(pin_a, pin_b, ..., name="NET_NAME")` joins any number of pins on
  one named net. Pins are referenced by name or number:
  `gas.pin("GND")`, `battery.pin(2)`, `ground_flag.pin(1)`. Never by
  coordinate.
- One named net appears as a label in the schematic and in the netlist;
  labels connect electrically by name so routing is collision-free between
  nets. A one-pin net is allowed (deliberate stub); validation warns it
  dangles. Unnamed nets get auto names.
- Nets cross block boundaries freely: put `battery.pin("GND")` (power
  block) on the same `GND` net as `gas.pin("GND")` (gas_sensor block) and
  `ground_flag.pin(1)`.
- Coincident same-net pins share one stub; dense modules with several GND
  pads at one point draw a single stub and label.

**Example (kitchen_analyzer.py):**
```python
connect(
    gas.pin("GND"),
    climate.pin("GND"),
    motion.pin("GND"),
    backpack.pin("GND"),
    display.pin("VSS"),
    battery.pin(2),
    ground_flag.pin(1),
    name="GND",
)
connect(gas.pin("AO"), name="GAS_A0")
connect(motion.pin("OUT"), name="PIR_OUT")
```

## Making schematics beautiful (layout beauty)

Beauty comes from clean functional blocks, consistent headings, exact
frames, and letting the layout engine own coordinates, never hand-wire
positions.

- `design.mark_blocks({name: heading, ...})` draws one dashed rectangle
  per functional block with its heading inside the top-left. Headings are
  computed from real column geometry by the layout engine. Blocks absent
  from the dict get an uppercased default heading.
- `design.block_boxes({name: {x, y, width, height}, ...})` is an exact
  frame override per block in sheet mm. All four keys required per block.
  The declared rectangle is the *only* truth: not clamped, not grown for
  content/labels/second columns/heading text, and it does not shift later
  blocks. Blocks left out keep their computed frame.
- Connect block walls to each other. No spaces in between. Every block
  joins the next through shared net names; no block electrically isolated.
  Frames from `mark_blocks` butt together; wires/labels join them.
  Use `connect(...)`.
- Set `block_boxes` x/y/width/height so adjacent frames touch: for a
  left-to-right row, the previous block's `x + width` equals the next
  block's `x`. Same `y` for blocks on a row; different `y` for rows below.
  No spaces between block walls. Example (lolin32_internal.py):
  ```python
  design.block_boxes({
      # Top row (y=19.05): POWER → controller → HEADERS → usb
      "power":      {"width": 57.15, "height": 125.73, "x": 71.12,  "y": 19.05},
      "controller": {"width": 66.04, "height": 101.60, "x": 128.27, "y": 19.05},
      "connector":  {"width": 60.96, "height": 61.59,  "x": 194.31, "y": 19.05},
      "usb":        {"width": 57.15, "height": 134.62, "x": 255.27, "y": 19.05},
      # Bottom row (y=156.21): battery → reset → led → autoflash
      "battery":    {"width": 92.71, "height": 116.84, "x": 71.12,  "y": 156.21},
      "reset":      {"width": 30.48, "height": 58.42,  "x": 163.83, "y": 156.21},
      "led":        {"width": 30.48, "height": 58.42,  "x": 194.31, "y": 156.21},
      "autoflash":  {"width": 30.48, "height": 58.42,  "x": 224.79, "y": 156.21},
  })
  ```
  Arithmetic for every butt joint:
  - Top row: power 71.12+57.15=128.27 = controller x; controller
    128.27+66.04=194.31 = connector x; connector 194.31+60.96=255.27 = usb x.
  - Bottom row: battery 71.12+92.71=163.83 = reset x; reset
    163.83+30.48=194.31 = led x; led 194.31+30.48=224.79 = autoflash x.
  - Rows stack vertically: top row y=19.05, bottom row y=156.21.
- Paired parts sit side by side inside one block, not stacked: a header
  pair (JP1/JP2), a matched pin pair, a differential pair belong as two
  sub-columns of a single block (left and right, same top line), not as
  separate blocks and not top and bottom in one column. Keep both parts
  on the same `block=`, and make the frame wide enough for two
  sub-columns and only as tall as one part: a declared height that fits
  one part forces the engine to flow the next part into the sibling
  sub-column inside the same frame. Example: `jp1` and `jp2` both in
  `block="connector"`, heading `HEADERS`, frame width 60.96 (two header
  widths) and height 61.59 (one header height) (lolin32_internal.py).
- Group components into blocks via `Component(..., block="power")` etc.
  Ref-prefix heuristics fill unblocked parts; blocks allocate columns
  left-to-right, wrapping into bands below the page edge.
- Optional `Component(at=(x, y), position_type=...)` pins one exact spot
  (mm, snapped to 1.27 mm). `"absolute"` (default) reads page coords,
  `"relative"` offsets from the own block's frame top-left. First unit
  row at the point; later rows chain below. Safest default: keep natural
  column x, move only in y. Pulling x toward
  the previous block wraps labels across the neighbour frame, avoid.
- Sheet annotations (`design.line(...)`, `design.text(...)`) are absolute
  sheet mm with no electrical role; use for titles/notes, never for
  electrical connections.
- Block frames wrap content: width covers widest element + labels; bottom
  ends below last value text; heading at left edge inside the top strip.
- Butt-joined neighbours share one vertical dashed edge; same top edge on
  a row; each ends at its own last element. Over-tall block flows into a
  sibling sub-column inside the same frame.
- Use `at=` sparingly; prefer `mark_blocks`/`block_boxes` for frames and
  let row pitch flow naturally (`ROW_GAP` 15.24, `TEXT_CLEAR` 2.54,
  `FIELD_GAP` 5.08).

**Example (kitchen_analyzer.py):**
```python
design.mark_blocks({
    "power": "POWER",
    "gas_sensor": "GAS / SMOKE",
    "climate_sensor": "CLIMATE",
    "motion_sensor": "MOTION",
    "display": "DISPLAY",
    "lolin32_internal_sheet": "Sub-block",
})

design.block_boxes({
    "power":          {"width": 40,  "height": 90,  "x": 20,  "y": 20},
    "display":        {"width": 96,  "height": 60,  "x": 60,  "y": 20},
    "motion_sensor":  {"width": 54,  "height": 30,  "x": 60,  "y": 80},
    "gas_sensor":     {"width": 54,  "height": 30,  "x": 114, "y": 80},
    "climate_sensor": {"width": 54,  "height": 30,  "x": 168, "y": 80},
    "lolin32_internal_sheet": {"width": 66, "height": 60, "x": 156, "y": 20},
})
```

## Hierarchical sheets: connecting a child block to its parent

A sub-sheet is a block that opens another `.kicad_sch`. The parent and
child join through shared net names on the sheet pin / hierarchical label.

- `design.add_sheet(title, filename, child, pins=[(name, direction), ...])`
  where `child` is a `Design` built in a sibling module and imported at
  the top of the spec.
- Pin names in `pins=[...]` are the *parent* net names; the child carries
  the same names as hierarchical labels on its sheet pins. Clicking the
  sheet box opens `filename.kicad_sch`.
- `child` is built after the parent spec; pin names must be child nets;
  parent uses same-named local labels. Round trip: see
  `.agents/SKILLS/reverse-pass/SKILL.md`.

**Example (kitchen_analyzer.py):**
```python
from lolin32_internal import design as lolin32_internal_sheet

design.add_sheet(
    "LOLIN32 internal (D32)", "lolin32_internal.kicad_sch",
    lolin32_internal_sheet,
    pins=[
        ("3V3", "power_out"),
        ("GND", "power_in"),
        ("VBAT", "power_out"),
        ("VBUS", "power_out"),
        ("GAS_A0", "bidirectional"),
        ("DHT22_DATA", "bidirectional"),
        ("PIR_OUT", "bidirectional"),
        ("LCD_SDA", "bidirectional"),
        ("LCD_SCL", "bidirectional"),
    ],
)
```
The parent nets `3V3`, `GND`, `GAS_A0`, etc. already exist from earlier
`connect(...)` calls, so the sheet pins join them by name.

## Verify geometry + ERC

- KiCad SVG export is ground truth for text overlap: parse every text
  anchor (rotation-aware) into glyph boxes; count overlapping pairs.
  kitchen_analyzer parent + child audit at 0 pairs, keep them there.
- Clean ERC never proves readable geometry: ERC checks nets, the audit
  checks text. Run both.
- kitchen_analyzer known-good baseline: 55 ERC violations, all in
  documented deliberate classes (floating pins, PWR_FLAG coverage, etc.).
  `--export` exits 1 expected; a CHANGED count is not.
