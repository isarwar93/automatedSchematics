---
name: "layout-engine"
description: "kicadgen layout engine: coordinate ownership, 1.27 mm grid, functional blocks/columns/bands, multi-unit placement, mark_blocks/block_boxes frames, at= overrides, routing guards, SVG anchor audit. "
---

# Layout engine

Canonical detail: docstrings and constants in
`generator/kicadgen/drawing/layout.py`. Rule form:
 Concept overview:
`generator/README.md`.

## Ownership of coordinates

- The engine owns every coordinate. Specs describe the circuit and name
  blocks; parts are not placed by hand, except `block_boxes` and
  `Component(at=...)`.
- Every origin, pin position, wire endpoint snaps to 1.27 mm (`snap()`).
- Page limits A3 landscape: `PAGE_RIGHT_LIMIT` 396.2, `PAGE_BOTTOM_LIMIT`
  279.4 mm. Frames/routing never pass them; excess is capped.
- 1.27 mm grid rules and pin transform: `.agents/SKILLS/kicad-geometry/SKILL.md`.

## Blocks, columns, bands

- Blocks group by `block=`; ref-prefix heuristics fill the rest
  (`BLOCK_BY_PREFIX`; `BLOCK_ORDER` power, controller, interface,
  connector, misc). Each block draws one or more sub-columns left to
  right; a sub-column past the right edge wraps into a new band below.
- Row pitch dynamic: previous part's value text, next part's reference
  text, both pin extents reserved (`ROW_GAP` 15.24, `TEXT_CLEAR` 2.54,
  `FIELD_GAP` 5.08).
- Sub-column extents reserve real label room on the growing side, plus
  rotated body outline and exact ref/value field boxes; hierarchical
  labels add glyph 2.54 mm.

## Multi-unit symbols

- One placement per unit. Keyed `ref` unit 1, `ref#<unit>` others; each
  instance carries only its unit's pins (`pin.unit in (0, unit)`; unit 0
  common). KiCad renders unit letter ("U5A","U5B"); stored Reference
  plain; writer strips `#unit`; nets route by plain ref + pin number.
- Never place a multi-unit symbol as one instance: units' pins superimpose
  and silently short nets. Reverse pass merges shared-Reference instances
  back into one `Component`. See `.agents/SKILLS/reverse-pass/SKILL.md`.

## Block frames (mark_blocks / block_boxes)

- `design.mark_blocks({name: heading,...})`: dashed rectangle per block
  wrapping real geometry; heading inside top-left; absent blocks upper
  case; sub-sheet framed too (`<filename>_sheet`, heading default sheet
  title). See schematic-authoring.
- Frame wraps content: width covers widest element + labels; bottom below
  last value text; heading draws at left edge inside top strip.
- `design.block_boxes({name: {x,y,width,height},...})` per-block override
  sheet mm; ALL keys required; rectangle is EXACT. `x`, `y`, `width`,
  `height` are the only truth for that block's drawn frame: not clamped
  against previous blocks, not grown past declared edges for content,
  labels, second part columns, per-unit rows, or heading text, and no
  effect on later blocks. `x`/`y` position the block frame, not
  individual components. Blocks left out keep computed frame.
- Butt-joined neighbours share one vertical dashed edge; same top edge on
  a row; each ends at own last element. Over-tall block flows into sibling
  sub-column inside same frame.
- Frames never overlap; never "fix" crossing labels by shrinking below
  content.

## Position overrides

- `Component(at=(x, y))` mm snapped to grid. First unit row at
  point; later unit rows + next component chain below; frame grows to
  wrap; later blocks shift right when it juts past chaining edge; engine
  never rearranges neighbours. Pick `at` clearing previous block; natural
  column x + y-only move safest. x pulled toward previous block wraps
  labels and crosses neighbour frame.
- `position_type="relative"` reads `at` from the own block's frame
  top-left (`(0, 0)` is that corner): declared `(x, y)` for a
  `block_boxes` block, else the computed frame segment's left edge
  (min reach over the block's sub-columns in that band) and band top
  minus the heading strip. `"absolute"` (default) reads page mm. Only
  the first unit row takes the point; later rows chain below, exactly
  like an absolute override.
- `design.block_boxes(...)`.
- Overrides NOT recovered by reverse pass; rebuilt spec re-derives
  positions. `.agents/SKILLS/reverse-pass/SKILL.md`.

## Routing guards (route())

- Stubs leave pin's own face (pin-angle rule; body-face match only for
  pins without drawn line). Every pin gets stub + local label; labels
  connect electrically by name; collision-free between nets.
- Coincident same-net pins share one stub. Vertical-stub labels grow
  sideways, length tuned (`_VERT_STUB_CHOICES`) to clear booked label +
  ref/value boxes. Hierarchical nets: first stub draws shaped label;
  others plain.

## Verifying geometry

- KiCad SVG export is ground truth for text overlap. Parse every text
  anchor (rotation-aware) into glyph boxes, count overlapping pairs;
  kitchen_analyzer parent + child at 0. Clean ERC never proves readable
  geometry. Run both. Compare canonical structures, never
  `set(map(str, dict))`.
- known-good ERC baseline kitchen_analyzer: 55 violations in documented
  classes; `--export` exits 1 expected; CHANGED count is not. See
   `.agents/SKILLS/exports-validation/SKILL.md`.

---

# Layout engine: placement, frames, overrides, routing guards

Canonical detail: the docstrings and constants in
`generator/kicadgen/drawing/layout.py`. This file records what the
engine guarantees and the failures that shaped those guarantees.

## Ownership of coordinates

- The layout engine owns every coordinate. Specs describe the circuit
  and name blocks; they never place parts by hand, with two explicit
  exceptions below (`block_boxes` and `Component(at=...)`).
- Every origin, pin position and wire endpoint snaps to the 1.27 mm
  grid (`snap()`).
- Page limits for A3 landscape: `PAGE_RIGHT_LIMIT` 396.2 mm,
  `PAGE_BOTTOM_LIMIT` 279.4 mm. Frames and routing never pass them;
  content that would is capped at the limit instead.

## Blocks, columns, bands

- Components group into blocks by their `block=` field (ref-prefix
  heuristics fill the rest). Each block draws as one or more
  sub-columns, left to right; a sub-column that would pass the page's
  right edge wraps into a new horizontal band below.
- Row pitch is dynamic: the previous part's value text, the next part's
  reference text and both pin extents are all reserved
  (`ROW_GAP` 15.24, `TEXT_CLEAR` 2.54, `FIELD_GAP` 5.08). Without the
  text terms, a deep part after a shallow one puts its reference on top
  of the other's value.
- Sub-column extents book the room labels really take, on the side they
  really grow, plus the rotated body outline and the exact ref/value
  field boxes. Hierarchical labels add their glyph (2.54 mm).

## Multi-unit symbols (the UMH3N lesson)

- A multi-unit symbol (KiCad `(unit N)` instances) is placed as ONE
  PLACEMENT PER UNIT. Placements are keyed `ref` for unit 1 and
  `ref#<unit>` for the others; each instance carries only its own
  unit's pins (`pin.unit in (0, unit)`; unit 0 pins are common).
- KiCad renders the unit letter on the reference ("U5A", "U5B") while
  the stored Reference stays plain. The writer strips the `#unit` suffix
  for the component lookup. Nets route by plain ref + pin number via
  `placement_for()`.
- Never place a multi-unit symbol as a single instance: every unit's
  pins sit at identical library coordinates, so they superimpose and
  silently short different nets. This once merged RESET with IO0 on the
  LOLIN32 child sheet (U5 auto-flash pair).
- The reverse pass (`refresh_sch_to_py`) merges instances that share a
  Reference back into one `Component`, because the forward spec is one
  component that the engine expands into unit rows.

## Block frames (mark_blocks / block_boxes)

- A frame wraps its content: the width covers the widest element plus
  its labels, the bottom ends below the last value text, and the
  heading text draws at the frame's left edge inside the top strip.
- A declared `block_boxes` rectangle is EXACT, never a minimum or clip
  that can silently change it. `x`, `y`, `width`, `height` are the only
  truth for that block. No clamping, no union with placed content, no
  growth past declared edges, no `frame_lefts` chaining, no shift for
  previous or later blocks.
- Heading room is reserved ONCE at frame level, never per sub-column.
  Booking it into every column inflated wide-heading blocks and chained
  a whole sheet off the page (438.15 mm computed against the 396.2 mm
  limit).

## Position overrides

- `design.block_boxes({...})`: per-block frame override
  (x, y, width, height in sheet mm). It is exact: the declared rectangle
  is the only truth for that block's drawn frame.
- `Component(ref=..., at=(x, y))`: exact placement for one component,
  in mm, snapped to the grid. The component's first unit row sits
  at the point, later unit rows and the next component in the column
  chain below it. It does not rewrite `block_boxes`; blocks with a
  declared `x/y/width/height` rectangle keep that exact rectangle, and
  blocks without one use computed frames.
- `position_type="relative"` reads `at` relative to the component's own
  block: `(0, 0)` is the top-left corner of its frame (declared `x, y`
  for a `block_boxes` block; for a computed frame, the segment's left
  edge in the component's band and the band top minus the heading
  strip). `"absolute"` (the default) reads page coordinates. Anything
  else raises `ValueError` at spec construction.
- The engine never rearranges neighbours. Pick an `at` that clears the
  previous block's frame: keeping the component's natural column x (move
  only in y) is the safe default, because its left labels stay flush
  with the frame edge. An x pulled toward the previous block makes the
  frame wrap the labels and cross the neighbour frame.
- Overrides are not recovered by the reverse pass: a rebuilt spec
  re-derives every position from the block flow (documented fidelity
  loss in `generator/kicadgen/reverse.py`).

## Routing guards (route())

- Stubs leave the pin's own face (the pin-angle rule; body-face matching
  only for pins without a drawn line). Every pin gets a stub plus a
  local label; labels connect electrically by name, so routing is
  intrinsically collision-free between nets.
- Coincident same-net pins share one stub: a dense module's four GND
  pads at one point draw a single stub and label, not four stacked ones.
- A pin that stubs vertically grows its label sideways from the stub
  end, so a neighbour one grid pitch away labels to the same height.
  Such stubs stretch or shorten through candidate lengths
  (`_VERT_STUB_CHOICES`) until the label box clears everything already
  booked: every earlier label box plus every placement's reference/value
  field boxes (`_label_box`, `_field_boxes`, `_overlap`).
- Hierarchical nets: the first stub of the net draws the shaped label
  (the sheet pin joins by name); the other stubs keep plain labels.

## Verifying geometry: the SVG anchor audit

- KiCad's own SVG export is the ground truth for text overlap. Parse
  every text anchor (rotation-aware: KiCad SVG text nodes carry
  `transform="rotate(...)"`) into glyph boxes and count overlapping
  pairs. The kitchen-analyzer parent and child both audit at 0 pairs;
  keep them there after any layout change.
- A clean ERC never proves readable geometry: ERC checks nets, the
  audit checks text. Run both.
- When comparing two engine runs, compare real structures (canonical
  dicts, sorted items), never `set(map(str, some_dict))`: that compares
  keys only, hides every value change and once reported a "vacuous"
  zero-diff while frames had actually moved.

## Known-good ERC baseline (kitchen_analyzer)

55 violations, all in documented deliberate classes:

- 34 `pin_not_connected`: deliberately floating pins (USB shield, D32
  header pins the analyzer does not use, module flash pads).
- 6 `power_pin_not_driven` and 6 `pin_not_driven`: rails built from
  passive parts; PWR_FLAGs cover the real ones, the rest are faithful
  to the D32 PDF.
- 5 `lib_symbol_issues`: the project-namespace `KitchenAnalyzer:*`
  library is not in a `sym-lib-table`; expected and benign.
- 4 `pin_to_pin` power-power: 3V3 carries three power outputs at once
  and VBUS/GND ties the PDF prints; faithfulness over a clean ERC.

`refresh_py_to_sch.py --export` exits 1 (`failed:`) because of these.
That exit is expected; a CHANGED count is not.
