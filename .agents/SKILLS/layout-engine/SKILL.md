---
name: "layout-engine"
description: "Layout engine: coordinate ownership, 1.27 mm grid, functional blocks/columns/bands, multi-unit placement, mark_blocks/block_boxes frames, at= overrides, routing guards, SVG anchor audit."
---

# Layout engine

Canonical detail: docstrings and constants in the generator layout module. Rule form:
Concept overview: generator README.

## Ownership of coordinates

- The engine owns every coordinate. Specs describe the circuit and name blocks; parts are not placed by hand, except block_boxes and Component(at=...).
- Every origin, pin position, wire endpoint snaps to 1.27 mm (snap()).
- Page limits A3 landscape: PAGE_RIGHT_LIMIT 396.2, PAGE_BOTTOM_LIMIT 279.4 mm. Frames/routing never pass them; excess is capped.
- 1.27 mm grid rules and pin transform: kicad-geometry skill.

## Blocks, columns, bands

- Blocks group by block=; ref-prefix heuristics fill the rest (BLOCK_BY_PREFIX; BLOCK_ORDER power, controller, interface, connector, misc). Each block draws one or more sub-columns left to right; a sub-column past the right edge wraps into a new band below.
- Row pitch dynamic: previous part's value text, next part's reference text, both pin extents reserved (ROW_GAP 15.24, TEXT_CLEAR 2.54, FIELD_GAP 5.08).
- Sub-column extents reserve real label room on the growing side, plus rotated body outline and exact ref/value field boxes; hierarchical labels add glyph 2.54 mm.

## Multi-unit symbols

- One placement per unit. Keyed ref unit 1, ref#<unit> others; each instance carries only its unit's pins (pin.unit in (0, unit); unit 0 common). KiCad renders unit letter ("U5A"/"U5B"); stored Reference plain; writer strips #unit; nets route by plain ref + pin number.
- Never place a multi-unit symbol as one instance: units' pins superimpose and silently short nets. Reverse pass merges shared-Reference instances back into one Component. See reverse-pass skill.

## Block frames (mark_blocks / block_boxes)

- design.mark_blocks({name: heading,...}): dashed rectangle per block wrapping real geometry; heading inside top-left; absent blocks upper case; sub-sheet framed too (<filename>_sheet, heading default sheet title).
- Frame wraps content: width covers widest element + labels; bottom below last value text; heading draws at left edge inside top strip. Declared block_boxes wider than their content center the content group horizontally (snapped to grid); content too wide keeps left-anchored overflow.
- design.block_boxes({name: {x,y,width,height},...}) per-block override sheet mm; ALL keys required; rectangle is EXACT. x, y, width, height are the only truth for that block's drawn frame: not clamped, not grown past declared edges for content, labels, second part columns, per-unit rows, or heading text, and no effect on later blocks. Blocks left out keep computed frame.
- Butt-joined neighbours share one vertical dashed edge; same top edge on a row; each ends at own last element. Over-tall block flows into sibling sub-column inside same frame.
- Frames never overlap; never "fix" crossing labels by shrinking below content.

## Position overrides

- Component(at=(x, y)) mm snapped to grid. First unit row at point; later unit rows + next component chain below; frame grows to wrap; later blocks shift right when it juts past chaining edge; engine never rearranges neighbours. Pick at clearing previous block; natural column x + y-only move safest. x pulled toward previous block wraps labels and crosses neighbour frame.
- position_type="relative" reads at from the own block's frame top-left ((0, 0) is that corner): declared (x, y) for a block_boxes block, else the computed frame segment's left edge (min reach over the block's sub-columns in that band) and band top minus the heading strip. "absolute" (default) reads page mm. Only the first unit row takes the point; later rows chain below, exactly like an absolute override.
- design.block_boxes(...).
- Overrides NOT recovered by reverse pass; rebuilt spec re-derives positions. See reverse-pass skill.

## Routing guards (route())

- Stubs leave pin's own face (pin-angle rule; body-face match only for pins without drawn line). Every pin gets stub + local label; labels connect electrically by name; collision-free between nets.
- Coincident same-net pins share one stub. Vertical-stub labels grow sideways, length tuned (_VERT_STUB_CHOICES) to clear booked label + ref/value boxes. Hierarchical nets: first stub draws shaped label; others plain.

