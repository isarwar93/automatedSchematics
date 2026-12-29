# projects

One folder per project. The entry spec is pure Python, named after the
folder — `projects/<slug>/<slug>.py` — and builds a `kicadgen` `Design`
(`from kicadgen import Design, Component, connect, ...`). `kicadgen` is
put on `sys.path` automatically; no installation needed. See
`kitchen_analyzer/` for a full example (`kitchen_analyzer.py` + a
hierarchical child sheet `lolin32_internal.py`).

Generate with:

```bash
python3 scripts/refresh_py_to_sch.py <slug>          # -> output/<slug>/<slug>.kicad_sch
python3 scripts/refresh_py_to_sch.py <slug> --export # + kicad-cli ERC / netlist / SVG
```

Output defaults to `output/<slug>/<slug>.kicad_sch` + `.kicad_pro`.
A reverse pass rebuilds the specs from the schematic:
`python3 scripts/refresh_sch_to_py.py <slug>` (see [`scripts/README.md`](../scripts/README.md)).

Each project documents itself in **one `readme.md`** inside its folder: `projects/<slug>/readme.md`. Put everything known about the project there (source, design, parts, pins, nets, VERIFY/UNKNOWN, hierarchical sub-sheets); do not create separate per-file `.md`s.

## Folder convention

```text
projects/
└── kitchen_analyzer/
    ├── kitchen_analyzer.py   # entry spec — the script picks this up
    └── lolin32_internal.py   # extra file for the same project (child sheet, helpers, shared parts)
```

Each project gets its own folder under `projects/`. There is always one
main file — the entry spec named after the folder — plus any helper
Python files; extra files live alongside it and are never picked up as
entry specs. The project folder is put on `sys.path` for the run, so
the entry spec can `import` sibling modules directly (e.g.
`kitchen_analyzer.py` pulls in its child-sheet design from
`lolin32_internal.py`). Only the entry spec is executed; a `Design`
named `design`, or otherwise the last `Design` built, is what gets
generated. More output schematics for the same project mean more design
files next to the main spec; child sheets name their output
`<name>.kicad_sch` after the sheet.

## Spec format

A spec builds a `Design`, `add`s `Component`s, and joins pins into nets.
The layout engine decides where everything appears on the page; you only
say *what* the circuit is.

### Components and pins

Declare components with `Component`. Symbols are `"Library:Name"` strings
resolved from the installed KiCad libraries; symbols no library covers
(boards, breakout modules) are declared in Python with `custom_symbol`
(see below). Optional fields: `value`, `footprint`, `block`, `unit`,
`rot`, `at`, `symbol=<custom_symbol>`.

Pins are exposed as attributes (`mcu.GPIO13`) or with `.pin(n)`, which
accepts a pin number or name, matched exactly then case-insensitively
(`mcu.pin("3V3")` for names that are not valid attribute names).
ESP32-style `GPIO<n>` and KiCad's `IO<n>` spellings are treated as
aliases. Multi-unit symbols place as one instance per unit (rendered
"U5A"/"U5B"); `unit` selects the unit.

### Nets

Join pins into named nets with `connect(...)`, either the module-level
`connect(p1, p2, ..., name="NET")` or `design.connect(...)`. `name`
becomes the net's label in the schematic and netlist; without it the net
gets an auto-generated name, still shared by all its pins. A single pin
creates a one-pin dangling stub (a wire going off-board or reserved for
future use), reported as a warning, not an error.

### Custom symbols

Symbols that no library file covers (boards, breakout modules) are
declared with `custom_symbol(name, pins, ...)`. Each pin is
`pin(number, name=..., etype=..., side=...)` — `number` is the pin
identifier (signal names are fine, e.g. `"GPIO13"`), `etype` is a KiCad
electrical type (`power_in`, `output`, `bidirectional`, ...), `side` is
`left` or `right`. A custom symbol is passed wherever a
`"Library:Name"` string would go: `Component(symbol=LOLIN32)`.

### Placement

The layout engine decides where everything appears on the page. Optional
`Component` fields steer it.

`block` (`power`, `controller`, `interface`, `connector`, `misc`) picks
the functional-block column; ordering runs power, controller, interface,
connector, misc. Without it, the reference prefix decides.

`at=(x, y)` pins the component to an exact position in millimetres
(snapped to the 1.27 mm grid). Later unit rows chain below it, but the
engine never rearranges neighbours, so pick a spot clear of the previous
block. Keeping the natural column x and moving only in y is the safe
default. With `position_type="relative"`, `at` is relative to the own
block: `(0, 0)` is the top-left corner of the block frame, regardless of
where the block itself sits. With `position_type="absolute"` (default),
`at` is a page coordinate. `rot` (0/90/180/270) rotates the symbol.
Component placement does not rewrite block placement: use
`design.block_boxes(...)` for a block's exact `x`/`y`/`width`/`height`.

### Sheet annotations

`design.line(x1, y1, x2, y2, width=0.254, style="dash")` draws a plain
graphical line (stroke styles: solid, dash, long_dash, dot, dash_dot,
...).

`design.text(x, y, "LABEL")` draws bold text. Both take absolute sheet
mm coordinates and have no electrical role.

### Block frames

`design.mark_blocks({"power": "POWER", ...})` lets the layout engine
draw annotation in the style of the LOLIN D32 reference sheet: one
dashed rectangle per functional block wrapping its real geometry, with
the block heading inside the top-left corner. Blocks absent from the
mapping get their block name in upper case.

Neighbouring blocks butt against each other: their vertical sides
coincide in one shared dashed edge. Every block on a row starts at the
same top edge and ends with its own last element, and each frame wraps
its widest element (pin stubs, net labels, pin names and value text).

A block too tall for one part column flows into a sibling sub-column
inside the same frame. kitchen_analyzer uses this to frame
POWER / GAS / SMOKE / CLIMATE / MOTION / DISPLAY on the parent sheet
and the eight board sections on the child sheet.

`design.block_boxes({...})` overrides the computed outline per block:
block name -> `{"width", "height", "x", "y"}` in sheet mm, all four
keys required. The declared rectangle is exact: `x`, `y`, `width`, and
`height` are the only truth for that block's drawn frame. It is not
clamped against previous blocks, not grown past declared edges for
content, labels, a second sub-column, per-unit rows, or heading text,
and it does not shift later blocks. `x`/`y` position the block frame,
not individual components; use `Component(at=...)` for exact component
placement. When a declared frame is wider than its content, the content
group is centered horizontally inside it (snapped to the 1.27 mm grid).
Blocks left out keep their computed frame.

Hierarchical sub-sheets are framed too (whenever
`mark_blocks`/`block_boxes` are used). The sub-sheet is named by its key
`"<filename without .kicad_sch>_sheet"` (e.g. `lolin32_internal_sheet`
for `lolin32_internal.kicad_sch`): `mark_blocks` gives it a heading
(default: the sheet title) and `block_boxes` overrides its frame like a
block's; without an override the frame wraps the sheet box plus its
pin-name labels.

### Hierarchical sheets

`design.add_sheet(title, filename, child, pins=[(name, direction), ...])`
adds a hierarchical sub-sheet: `child` is a separate `Design` built
*after* the parent, written as its own `.kicad_sch` named `filename`
next to it. Every pin name must be a net of the child; on the parent
side a same-named local label joins the sheet pin to the parent net, so
name pins exactly like the parent nets you want to expose. Directions
are KiCad sheet-pin directions: `input`, `output`, `bidirectional`,
`power_in`, `power_out`, `passive`. Shared nets join parent and child by
name. At least one sheet pin is required.

## Reverse pass note

`scripts/refresh_sch_to_py.py` rebuilds these specs from a generated
schematic. Rewritten specs compile and generate again, but hand-written
comments, docstrings, original statement order (net order is preserved),
original block names, and explicit `at=(x, y)` position overrides do not
survive the round trip. Every overwritten `.py` is backed up under
`output/<slug>/backups/`, last 3 kept. See
[`generator/README.md`](../generator/README.md) and
[`scripts/README.md`](../scripts/README.md).
