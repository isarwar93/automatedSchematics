"""Layout engine: turns the circuit model into coordinates.

Strategy (per BUILD_PLAN 7):
1. Group components into functional blocks (columns, left to right).
2. Place the controller on the left, interfaces in the middle, connectors
   on the right; power circuitry in the leftmost column.
3. Keep every origin on the 1.27 mm grid.
4. Compute each pin's absolute schematic position from the real pin
   coordinates of the resolved symbol (never guessed).
5. Route wires: two-pin nets get a straight or L-shaped routed wire with a
   net label; nets with more pins get a short stub per pin with a local
   label at the stub end (labels connect electrically by name).

KiCad connects by exact coordinate match, so all endpoints are derived from
the same pin-position function the writer uses.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Sequence

from kicadgen.core.model import Circuit, GraphicLine, GraphicText
from kicadgen.symbols.resolve import Pin, SymbolDef

GRID = 1.27  # mm
STUB = 2.54  # wire stub length from a pin towards its net label

# Candidate stub lengths for pins that stub vertically: such a label
# grows sideways from the stub end, so a neighbour pin one grid pitch
# away labels to the same height and the texts collide. route() walks
# these (default first, then longer, one shorter) until the label box
# clears everything already drawn.
_VERT_STUB_CHOICES = (STUB, STUB + 2.54, STUB + 5.08, STUB + 7.62,
                      STUB - 1.27)

# Reference/value field distance from the symbol's own graphical edge
# (pins and body), in mm. Fields are placed by the layout engine and drawn
# by the writer from the same numbers, so they can never sit on the body.
FIELD_GAP = 5.08
# Vertical breathing room between one element's value text and the next
# element's reference text in a part column.
TEXT_CLEAR = 2.54
# Half of the box a rendered 1.27 mm text occupies, measured on KiCad's own
# SVG export (the baseline sits ~0.5 mm below the schematic anchor, the
# glyph box reaches ~0.7 mm in both directions).
TEXT_HALF = 0.72

# Prefix heuristics for functional blocks (left -> right).
BLOCK_ORDER = ["power", "controller", "interface", "connector", "misc"]

BLOCK_BY_PREFIX = {
    "U": "controller",
    "IC": "controller",
    "J": "connector",
    "P": "connector",
    "K": "connector",
    "SW": "connector",
}

POWER_NET_HINTS = ("GND", "AGND", "VSS", "VCC", "VDD", "+3V", "+5V", "+12V", "VBUS")

# Vertical spacing inside a column: dynamic — each successive row sits
# below the previous symbol's lowest pin plus a breathing gap and the next
# symbol's upward pin reach, so small parts (caps) stack tightly while big
# ones still never collide.
ROW_GAP = 15.24
# Vertical distance between horizontal bands when a row of columns wraps.
BAND_STEP = 76.2
X0 = 63.5
Y0 = 63.5
# Neighbouring block frames share the same vertical edge line: a column
# starts exactly where the previous one's extent ends, so adjacent frames
# butt against each other with no gap.
# Right edge of the usable drawing area of an A3 landscape sheet (mm).
PAGE_RIGHT_LIMIT = 396.2
# Text advance used to reserve room for net labels: KiCad renders its
# 1.27 mm default font at ~1.15 mm per character, so the full font height
# is reserved (measured from KiCad's own SVG export).
LABEL_ADVANCE = 1.27
# A hierarchical label draws its glyph (diamond) before the text; extra
# horizontal room reserved for pins carrying one.
HIER_GLYPH = 2.54
# Minimum distance reserved on each side of a column, even without
# labels: small, so a block's frame hugs its content and neighbouring
# blocks' contents come close at the shared edge.
MIN_EXTENT = 2.54
# Bold 1.905 mm block-heading text: conservative advance per character.
HEADING_ADVANCE = 1.905

# Hierarchical sheet box: kept compact (halved from the earlier 63.5 mm
# width / 7.62 mm pitch).
SHEET_BOX_WIDTH = 38.1
SHEET_PIN_PITCH = 6.35
SHEET_PIN_FIRST = 7.62
# Sheet-file name ("Sheetfile") placement: inside the block frame, on the
# heading line just after the block heading.
SHEETFILE_GAP = 4.0        # mm after the heading's reserved text width
SHEETFILE_GLYPH_LEFT = 0.4025  # KiCad rendered left pad of left-justified text
HEADING_GLYPH_LEFT = 0.6134    # rendered heading left sits this right of anchor

# Vertical end of the usable drawing area of an A3 landscape sheet: frames
# and routing must stay above it (the page border sits ~10 mm in).
PAGE_BOTTOM_LIMIT = 279.4


@dataclass
class Placement:
    ref: str
    x: float
    y: float
    rot: int
    unit: int
    pins: dict[str, tuple[float, float]]  # absolute schematic coordinates
    symbol: SymbolDef


@dataclass
class Routing:
    wires: list[list[tuple[float, float]]] = field(default_factory=list)  # polylines
    # label text, position, rotation, justification, shape (or None for a
    # plain local label; a shape turns it into a hierarchical label)
    labels: list[tuple[str, tuple[float, float], int, str, str | None]] = field(default_factory=list)


@dataclass
class SheetBox:
    """A hierarchical sheet drawn on the parent sheet."""

    uuid: str
    title: str
    filename: str
    x: float  # left edge
    y: float  # top edge
    w: float
    h: float
    # name, direction, position, edge side ("left" / "right")
    pins: list[tuple[str, str, tuple[float, float], str]]
    # Where the ``Sheetfile`` property text is drawn (mm, schematic
    # coordinates). None keeps kicadgen's default: centred just below the
    # sheet box. ``_sheet_frames`` sets it to sit inside the block frame,
    # on the heading line just after the block heading.
    file_pos: tuple[float, float] | None = None


@dataclass
class LayoutResult:
    placements: dict[str, Placement]
    routing: Routing
    sheets: list[SheetBox] = field(default_factory=list)
    # GraphicLine / GraphicText decoration computed by the layout engine
    # (block separator frames), emitted by the writer alongside the
    # spec-declared graphics.
    decorations: list = field(default_factory=list)


def snap(v: float) -> float:
    return round(round(v / GRID) * GRID, 4)


_OVERLAP_TOL = 1e-6


def merge_overlapping_dashes(items: Sequence) -> list:
    """Return ``items`` with overlapping dashed lines drawn only once.

    Frames are built one rectangle per block/sheet, so two frames that
    butt together emit their shared edge twice — once from each frame.
    This groups collinear dashed segments with the same stroke type and
    width and replaces each overlapping group with the union of its
    spans: the shared stretch is stroked once and no part of the line is
    lost. Segments that merely touch at an endpoint are left alone, and
    every non-dashed item (solid lines, texts) keeps its place.
    """
    dashed: list[dict] = []
    for index, item in enumerate(items):
        if not isinstance(item, GraphicLine) or "dash" not in item.style:
            continue
        dx, dy = item.x2 - item.x1, item.y2 - item.y1
        length = math.hypot(dx, dy)
        if length <= _OVERLAP_TOL:
            continue
        ux, uy = dx / length, dy / length
        # Canonical direction, so a reversed copy of the same segment
        # lands in the same overlap group.
        if ux < -_OVERLAP_TOL or (abs(ux) <= _OVERLAP_TOL and uy < 0):
            ux, uy = -ux, -uy
        nx, ny = -uy, ux
        # (style, width, direction, offset) identifies one infinite line.
        key = (item.style, round(item.width, 4), round(ux, 6),
               round(uy, 6), round(nx * item.x1 + ny * item.y1, 4))
        t1 = ux * item.x1 + uy * item.y1
        t2 = ux * item.x2 + uy * item.y2
        dashed.append({
            "index": index, "key": key, "item": item,
            "ux": ux, "uy": uy, "nx": nx, "ny": ny,
            "c": nx * item.x1 + ny * item.y1,
            "start": min(t1, t2), "end": max(t1, t2),
        })
    if len(dashed) < 2:
        return list(items)

    groups: dict[tuple, list[dict]] = {}
    for entry in dashed:
        groups.setdefault(entry["key"], []).append(entry)

    replacements: dict[int, list[GraphicLine]] = {}
    removed: set[int] = set()
    for group in groups.values():
        if len(group) < 2:
            continue
        merged: list[list[float]] = []
        for start, end in sorted((e["start"], e["end"]) for e in group):
            if merged and start < merged[-1][1] - _OVERLAP_TOL:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        if len(merged) == len(group):
            continue  # disjoint or merely touching: nothing overlaps
        ordered = sorted(group, key=lambda e: e["index"])
        for start, end in merged:
            owner = next(
                e for e in ordered
                if min(end, e["end"]) - max(start, e["start"]) > _OVERLAP_TOL)
            # ``owner`` carries the line's frame (direction + offset); its
            # span is extended to the merged interval.
            x1 = owner["c"] * owner["nx"] + start * owner["ux"]
            y1 = owner["c"] * owner["ny"] + start * owner["uy"]
            x2 = owner["c"] * owner["nx"] + end * owner["ux"]
            y2 = owner["c"] * owner["ny"] + end * owner["uy"]
            replacements.setdefault(owner["index"], []).append(GraphicLine(
                round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4),
                owner["item"].width, owner["item"].style))
        removed.update(e["index"] for e in group)

    out: list = []
    for index, item in enumerate(items):
        if index in replacements:
            out.extend(replacements[index])
        if index in removed:
            continue
        out.append(item)
    return out


def _block_of(prefix: str, explicit: str) -> str:
    if explicit:
        return explicit
    return BLOCK_BY_PREFIX.get(prefix, "misc")


# Outward direction of a pin in *library* space (Y-up), by the pin's own
# ``at`` angle. The angle is the direction the pin's drawn line points
# *into* the body from the connection point, so the connection side —
# where a stub belongs — is exactly the opposite direction.
_PIN_OUTWARD = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}


def _stub_direction(pin: Pin, rot: int,
                    rects: Sequence[tuple[float, float, float, float]] | None = None,
                    lengths: dict[str, float] | None = None,
                    ) -> tuple[int, int]:
    """Unit vector, in schematic space, pointing away from the symbol body.

    Primary rule: the pin's own angle. A KiCad pin's drawn line runs from
    its connection point into the body along ``at ... angle``, so the
    outward direction is the opposite of that angle — independent of where
    the pin sits on the body. This is what keeps every pin of a dense
    header (e.g. Conn_01x16: sixteen horizontal pins, the outer two close
    to the body's top/bottom edges) stubbing sideways: the earlier
    nearest-face rule made edge pins stub vertically, onto their
    neighbours' pins, shorting adjacent nets and drawing labels over the
    pin numbers.

    For pins without a drawn line (power symbols such as PWR_FLAG, length
    0) or non-orthogonal angles the angle says nothing; the "dominant
    axis" fallback or, with a drawn body available, the nearest body face
    is used. Library-space rectangle faces are matched in schematic
    orientation (the top face stubs up).
    """
    length = (lengths or {}).get(pin.number, 0.0)
    if pin.angle in _PIN_OUTWARD and length > 0:
        dx, dy = _PIN_OUTWARD[pin.angle]
        return _lib_to_sch_dir(dx, dy, rot)
    if rects:
        best_dir: tuple[int, int] | None = None
        best_dist: float | None = None
        for x1, y1, x2, y2 in rects:
            face = min(
                ((-1, 0), abs(pin.x - x1)),
                ((1, 0), abs(pin.x - x2)),
                ((0, -1), abs(pin.y - y2)),  # library Y-up: top face stubs up
                ((0, 1), abs(pin.y - y1)),
                key=lambda pair: pair[1],
            )
            if best_dist is None or face[1] < best_dist:
                best_dist = face[1]
                best_dir = face[0]
        return _lib_to_sch_dir(*best_dir, rot)  # type: ignore[misc]
    if abs(pin.x) > abs(pin.y):
        return _lib_to_sch_dir(1 if pin.x > 0 else -1, 0, rot)
    if abs(pin.y) > abs(pin.x):
        return _lib_to_sch_dir(0, 1 if pin.y < 0 else -1, rot)  # Y-up -> Y-down
    return _lib_to_sch_dir(1, 0, rot)  # centre pin; deterministic default


def _lib_to_sch_dir(dx: int, dy: int, rot: int) -> tuple[int, int]:
    """Library-space (Y-up) direction -> schematic-space (Y-down), rotated.

    The mapping matches :func:`pin_projected` exactly: a library point
    ``(px, py)`` lands on ``(rot0: px, -py)``, ``(rot90: -py, -px)`` … so
    a direction transforms through the same rule.
    """
    if rot == 90:
        dx, dy = -dy, -dx
    elif rot == 180:
        dx, dy = -dx, dy
    elif rot == 270:
        dx, dy = dy, dx
    else:
        dy = -dy
    return (dx, dy)


def _proj_rel(px: float, py: float, rot: int) -> tuple[float, float]:
    """Library point -> schematic offset from the symbol origin (the same
    transform :func:`pin_projected` applies to pins, relative form)."""
    if rot == 90:
        return (-py, -px)
    if rot == 180:
        return (-px, py)
    if rot == 270:
        return (py, px)
    return (px, -py)


def _body_rects(symbol: SymbolDef) -> list[tuple[float, float, float, float]]:
    """Library-space ``(x1, y1, x2, y2)`` rectangles drawn as the symbol body."""
    rects: list[tuple[float, float, float, float]] = []

    def walk(node) -> None:
        for child in node:
            if not isinstance(child, list):
                continue
            if child and str(child[0]) == "rectangle":
                start = end = None
                for item in child:
                    if isinstance(item, list) and item and item[0] == "start":
                        start = item
                    elif isinstance(item, list) and item and item[0] == "end":
                        end = item
                if (start is not None and end is not None
                        and len(start) >= 3 and len(end) >= 3):
                    x1, y1 = float(start[1]), float(start[2])
                    x2, y2 = float(end[1]), float(end[2])
                    rects.append((min(x1, x2), min(y1, y2),
                                  max(x1, x2), max(y1, y2)))
            else:
                walk(child)

    walk(symbol.subtree)
    return rects


def _pin_lengths(symbol: SymbolDef) -> dict[str, float]:
    """number -> drawn pin length, from the symbol's embedded subtree.

    Pins without a ``(length)`` carry 0.0: their angle is no evidence of
    the body side (power symbols such as PWR_FLAG point their zero-length
    pin arbitrarily).
    """
    lengths: dict[str, float] = {}

    def walk(node) -> None:
        for child in node:
            if not isinstance(child, list):
                continue
            if child and str(child[0]) == "pin":
                at = length_node = number = None
                for item in child:
                    if isinstance(item, list) and item:
                        tag = str(item[0])
                        if tag == "at":
                            at = item
                        elif tag == "length":
                            length_node = item
                        elif tag == "number":
                            number = item
                if at is not None and number is not None and len(number) > 1:
                    try:
                        value = float(length_node[1]) if length_node else 0.0
                    except (TypeError, ValueError, IndexError):
                        value = 0.0
                    lengths[str(number[1])] = value
            else:
                walk(child)

    walk(symbol.subtree)
    return lengths


def _touches(symbol: SymbolDef, rot: int,
             rects: Sequence[tuple[float, float, float, float]] | None = None,
             ) -> tuple[float, float, float, float]:
    """Schematic-space reach of a symbol's graphics from its origin.

    Returns ``(up, down, left, right)``: how far the drawn symbol — every
    pin connection point plus the rotated body outline — extends in each
    direction. Reference/value fields are placed *outside* these edges, so
    text can never sit on the body, and column width booking, row pitch
    and frame geometry all derive from the same numbers the writer uses.
    """
    up = down = left = right = 0.0
    for pin in symbol.pins.values():
        sx, sy = _proj_rel(pin.x, pin.y, rot)
        up = max(up, -sy)
        down = max(down, sy)
        left = max(left, -sx)
        right = max(right, sx)
    for rx1, ry1, rx2, ry2 in rects or ():
        for cx, cy in ((rx1, ry1), (rx2, ry1), (rx1, ry2), (rx2, ry2)):
            sx, sy = _proj_rel(cx, cy, rot)
            up = max(up, -sy)
            down = max(down, sy)
            left = max(left, -sx)
            right = max(right, sx)
    return up, down, left, right


def field_offsets(symbol: SymbolDef, rot: int) -> tuple[tuple[float, float],
                                                        tuple[float, float]]:
    """Reference/value field offsets from the symbol origin.

    Both fields sit one :data:`FIELD_GAP` beyond the symbol's own
    graphical edge (pins and body), reference opposite the value — above
    and below an upright symbol, left and right of a rotated one — so the
    1.27 mm field text never touches the body or its connected pins. The
    writer draws the fields from these numbers, and the layout engine
    books the same boxes, so the two can never disagree.
    """
    rects = _body_rects(symbol)
    up, down, left, right = _touches(symbol, rot, rects)
    if rot in (90, 270):
        ref_off = (-(left + FIELD_GAP), 0.0)
        val_off = (right + FIELD_GAP, 0.0)
    else:
        ref_off = (0.0, -(up + FIELD_GAP))
        val_off = (0.0, down + FIELD_GAP)
    return ref_off, val_off


def _up_reach(symbol: SymbolDef) -> float:
    """How far a symbol's pins reach above its origin (page mm)."""
    return max((pin.y for pin in symbol.pins.values()), default=0.0)


def _placement_key(ref: str, unit: int) -> str:
    """Placements-dict key: the plain ref for unit 1, ``<ref>#<unit>``
    for the other units of a multi-unit symbol."""
    return ref if unit == 1 else f"{ref}#{unit}"


def _unit_rows(comp, resolved: dict[str, SymbolDef]) -> list:
    """One component expanded into its unit rows.

    A multi-unit symbol (``units > 1``) becomes one row per unit, every
    row carrying the same ref: KiCad draws each unit's instance with
    only that unit's pins, so a compact dual part (a transistor pair)
    stacks its two halves instead of superimposing identical pin
    coordinates that silently short different nets. A component
    explicitly marked with a unit other than 1 places just that unit.
    """
    symbol = resolved[comp.ref]
    if symbol.units > 1 and comp.unit == 1:
        return [replace(comp, unit=u) for u in range(1, symbol.units + 1)]
    return [comp]


def placement_for(placements: dict[str, Placement], ref: str,
                  pin: Pin) -> Placement:
    """The placement that owns ``pin`` of component ``ref``.

    Pins of unit 0 are common to every unit and live on the base
    instance; the other pins belong to their own unit's instance, keyed
    ``<ref>#<unit>`` for the expanded rows of a multi-unit component.
    """
    base = placements.get(ref)
    if base is not None and pin.unit in (0, base.unit):
        return base
    if pin.unit:
        alt = placements.get(_placement_key(ref, pin.unit))
        if alt is not None:
            return alt
    if base is not None:
        return base
    raise KeyError(f"No placement of {ref!r} carries pin {pin.number}")


def place(circuit: Circuit, resolved: dict[str, SymbolDef],
          sheets: list | None = None,
          hier_labels: dict[str, str] | None = None) -> LayoutResult:
    """Assign coordinates to every component and calculate pin positions.

    Functional blocks become columns, left to right. The column pitch is not
    a fixed step: each column gets exactly as much room as its widest pin
    offset plus wire stub and net-label text needs, so wide symbols (custom
    board symbols can be 55 mm and more) never overlap their neighbours.
    Rows that would run past the sheet's right edge wrap into a new
    horizontal band below.

    ``sheets`` is a list of :class:`~kicadgen.model.SheetSpec`; every one is
    drawn as a sub-sheet box, placed right of all placed components (or on a
    lower band if the sheet runs out of width). ``hier_labels`` is passed on
    to :func:`route` (net name -> hierarchical label shape) and matters for
    sub-sheet circuits, whose shared nets connect by name.

    A component with an explicit ``at=(x, y)`` (sheet mm, snapped to the
    grid) is placed exactly there instead of taking its column-flow spot:
    its unit rows stack from that point, the next component in the column
    chains below it, the block frame grows to wrap it and later blocks
    shift right when it juts past the chaining edge. The engine never
    rearranges neighbours, so an override must be picked clear of the
    previous block's frame.

    ``position_type`` selects how ``at`` is read: ``"absolute"`` (default)
    is page coordinates; ``"relative"`` offsets from the top-left corner
    of the component's own block frame (the declared rectangle for a
    ``block_boxes`` block, otherwise the computed frame segment of the
    band the component lands in), so ``at=(0, 0)`` is that corner. Only
    the first unit row takes the point; later rows chain below it, same
    as an absolute override.
    """
    placements: dict[str, Placement] = {}

    ordered = sorted(
        circuit.components,
        key=lambda c: (
            BLOCK_ORDER.index(_block_of(c.prefix(), c.block))
            if _block_of(c.prefix(), c.block) in BLOCK_ORDER
            else len(BLOCK_ORDER),
            c.ref,
        ),
    )

    # Bucket components into functional blocks, preserving first-seen
    # order. A block that is too tall for one page column flows over into
    # a second sub-column inside the same frame (the D32 reference draws
    # its power section exactly so: several part columns behind one
    # dashed border with a single heading).
    blocks: list[list[list]] = []   # block -> sub-columns -> components
    block_names: list[str] = []
    index_of: dict[str, int] = {}
    for comp in ordered:
        block = _block_of(comp.prefix(), comp.block)
        if block not in index_of:
            index_of[block] = len(blocks)
            blocks.append([[]])
            block_names.append(block)
        blocks[index_of[block]][-1].append(comp)

    # Per-block outline overrides from the project spec: block name ->
    # {"width", "height", "x", "y"}. Every name must exist on the sheet;
    # sub-sheets are named by their block_boxes key
    # ('<filename stem>_sheet').
    overrides = circuit.block_boxes or {}
    sheet_keys = set()
    for spec in (sheets or ()):
        key = _sheet_key(spec.filename)
        sheet_keys.add(key)
        sheet_keys.add(key.removesuffix("_sheet"))
    unknown = set(overrides) - set(block_names) - sheet_keys
    if unknown:
        raise ValueError(
            f"block_boxes(): unknown block name(s) {sorted(unknown)}; "
            f"known blocks: {block_names}")
    box_specs = [overrides.get(name) for name in block_names]

    # Net name per (component, pin) for label-width estimation.
    label_of = {
        (c.component, c.pin): net.name
        for net in circuit.nets
        for c in net.connections
    }

    # The first stub of a hierarchical net draws the label glyph before
    # the text; those pins need extra room (same set route() marks).
    hier_pins: set[tuple[str, str]] = set()
    if hier_labels:
        for net in circuit.nets:
            if net.name in hier_labels and net.connections:
                first = net.connections[0]
                hier_pins.add((first.component, first.pin))

    # Vertical capacity of one part column: from the first row origin
    # (Y0) down to the bottom limit, minus the under-label clearance.
    avail = PAGE_BOTTOM_LIMIT - Y0 - 6.35

    # Reach caches shared by row pitch and extent booking; both rate the
    # *full* rotated graphics (pins + body) plus the rendered field text.
    reach_cache: dict[tuple[int, int], tuple[float, float, float, float]] = {}
    length_cache: dict[int, dict[str, float]] = {}

    def _reaches(comp) -> tuple[float, float, float, float]:
        """(up, down, left, right) reach of one component's graphics."""
        symbol = resolved[comp.ref]
        key = (id(symbol), comp.rot)
        cached = reach_cache.get(key)
        if cached is None:
            rects = _body_rects(symbol)
            cached = _touches(symbol, comp.rot, rects)
            reach_cache[key] = cached
        return cached

    def _row_step(prev_comp, next_comp) -> float:
        """Vertical origin delta between two successive placements.

        The pitch must clear not only the two pin fields but also every
        rendered text between them: the previous element's value text
        (drawn FIELD_GAP under its lowest point, half a text box tall)
        and the next element's reference text (FIELD_GAP above its
        topmost point). Without the text term a deep part after a shallow
        one put its reference right on top of the other's value.
        """
        prev_down = _reaches(prev_comp)[1]
        next_up, _d, _l, _r = _reaches(next_comp)
        pin_step = prev_down + ROW_GAP + _up_reach(resolved[next_comp.ref])
        text_step = (prev_down + FIELD_GAP + TEXT_HALF
                     + TEXT_CLEAR
                     + next_up + FIELD_GAP + TEXT_HALF)
        return max(pin_step, text_step)

    # Flow very tall blocks into a second sub-column: walk the component
    # list, tracking the running pin-to-pin depth; when the next part
    # would not fit above the bottom limit, close the sub-column. A
    # block with a fixed frame flows within its own height instead.
    for bi in range(len(blocks)):
        comps = blocks[bi][0]
        spec = box_specs[bi]
        avail_bi = (spec["height"] - 13.97 - 6.35 if spec else avail)
        subs: list[list] = [[]]
        cursor = 0.0
        prev = None
        for comp in comps:
            up = _up_reach(resolved[comp.ref])
            step = 0.0 if prev is None else _row_step(prev, comp)
            if prev is None:
                # A sub-column's first element starts with its topmost
                # pin at the band top, so its origin sits `up` below it.
                cursor = up
            elif cursor + step + up > avail_bi:
                subs.append([])
                cursor = up  # the new sub-column starts at the top again
                step = 0.0
            subs[-1].append(comp)
            cursor += step
            prev = comp
        blocks[bi] = subs

    # Sub-column extents, left to right. The heading text is NOT booked
    # per sub-column (it draws at the frame's left edge once): booking
    # it into every column inflated wide-heading blocks and chained the
    # whole sheet off the page edge. Both frame builders cover the
    # heading at frame level instead.
    extents: list[list[tuple[float, float]]] = [
        [_column_extent(group, resolved, label_of, hier_pins=hier_pins)
         for group in block]
        for bi, block in enumerate(blocks)
    ]

    # Sub-column origins and placements, left to right. A sub-column
    # starts right of the previous sub-column of its own block (frame
    # flow) or of the last column of the previous block; past the page's
    # right edge it wraps into a new horizontal band below, whose top
    # clears every already-placed part (tall columns keep their x slot,
    # so a wrapped sub-column must not overlap them).
    #
    # Declared block_boxes frames are exact: x/y/width/height are the
    # only truth for those blocks. They are not minimums, are not clamped
    # against previous blocks, and do not shift later blocks.
    sub_origins: list[list[float]] = []
    sub_bands: list[list[int]] = []
    band = 0
    band_tops = {0: Y0}
    last_origin: float | None = None
    last_right = 0.0
    last_band = 0
    content_bottom = 0.0
    for bi, block in enumerate(blocks):
        spec = box_specs[bi]
        box_x = snap(spec["x"]) if spec else None
        box_w = spec["width"] if spec else None
        box_top = snap(snap(spec["y"]) + 13.97) if spec else None
        origins_i: list[float] = []
        bands_i: list[int] = []
        # A declared frame can be wider than its content: center the
        # block's sub-columns inside it instead of hugging the left edge.
        # When the content is wider than the frame there is no room to
        # center, so keep the left-anchored fallback (overflow runs right).
        center_pad = 0.0
        if box_w is not None:
            content_w = sum(el + er for el, er in extents[bi])
            center_pad = max(0.0, (box_w - content_w) / 2)
        for si, group in enumerate(block):
            ext_left, ext_right = extents[bi][si]
            if box_x is not None and si == 0:
                # Fixed frame: center the content group; x is not
                # adjusted for neighbours.
                origin = box_x + center_pad + ext_left
            elif last_origin is None:
                origin = X0
            else:
                # Neighbouring frames share the vertical edge: this
                # column starts exactly at the previous extent's end.
                origin = last_origin + last_right + ext_left
                if (box_x is None
                        and origin + ext_right > PAGE_RIGHT_LIMIT):
                    # Start a new horizontal band below.
                    band += 1
                    band_tops[band] = max(
                        Y0 + band * BAND_STEP,
                        snap(content_bottom + 6.35 + ROW_GAP))
                    origin = X0
            origins_i.append(snap(origin))
            bands_i.append(band)
            last_origin = snap(origin)
            if si == len(block) - 1 and box_x is not None:
                # Chaining edge for following blocks; it cannot widen the
                # declared frame itself.
                last_right = snap(box_x + box_w) - last_origin
            else:
                last_right = ext_right
            last_band = band

            # Place the sub-column's components: rows stack with the
            # dynamic pitch; the first element's topmost pin starts at
            # the band's top row so every block's elements begin at the
            # same top line. A fixed frame pins its content to its own
            # top instead. Multi-unit symbols expand here (not during
            # the sub-column flow above), so a dual part deepens its
            # column by one row per unit instead of paging over into a
            # second part column.
            cursor = ((box_top if box_top is not None else band_tops[band])
                      + _up_reach(resolved[group[0].ref]))
            prev_row = None
            # Frame top-left corner for this block's frame segment in this
            # band (used for relative position_type). Fixed frame: the
            # declared (x, y). Computed frame: the segment's left edge is
            # the minimum reach over this block's sub-columns in this band
            # (see _block_frames), and its top is the band top minus the
            # heading strip.
            if spec is not None:
                block_frame_left = snap(spec["x"])
                block_frame_top = snap(spec["y"])
            else:
                block_frame_left = snap(min(
                    origins_i[prev_si] - extents[bi][prev_si][0]
                    for prev_si in range(len(origins_i))
                    if bands_i[prev_si] == band))
                block_frame_top = snap(band_tops[band] - 13.97)
            for comp in group:
                first_row_of_comp = True
                for row_comp in _unit_rows(comp, resolved):
                    symbol = resolved[row_comp.ref]
                    if prev_row is not None:
                        cursor += _row_step(prev_row, row_comp)
                    if comp.at is not None:
                        # Exact position override: the component's first
                        # unit row sits at the declared (snapped) point,
                        # later unit rows and the next component chain
                        # below it. The column origin does not move.
                        if comp.position_type == "relative":
                            # ``at`` is relative to the block's frame top-left
                            x = snap(block_frame_left + comp.at[0])
                            y = (snap(block_frame_top + comp.at[1])
                                 if first_row_of_comp else snap(cursor))
                        else:
                            # "absolute": page coordinates (default)
                            x = snap(comp.at[0])
                            y = snap(cursor) if not first_row_of_comp \
                                else snap(comp.at[1])
                        cursor = y
                    else:
                        x = origins_i[-1]
                        y = snap(cursor)
                    # Only this unit's pins sit on this instance; unit 0
                    # pins are common to every unit of the symbol.
                    pins = {
                        num: pin_projected(symbol, pin, x, y, row_comp.rot)
                        for num, pin in symbol.pins.items()
                        if pin.unit in (0, row_comp.unit)
                    }
                    placements[_placement_key(row_comp.ref, row_comp.unit)] \
                        = Placement(
                            ref=row_comp.ref, x=x, y=y, rot=row_comp.rot,
                            unit=row_comp.unit, pins=pins, symbol=symbol,
                        )
                    content_bottom = max(
                        content_bottom,
                        max((p[1] for p in pins.values()), default=y),
                        # the value text draws FIELD_GAP under the symbol's
                        # lowest pin/body point and hangs half a box deeper
                        y + _reaches(row_comp)[1] + FIELD_GAP + TEXT_HALF,
                    )
                    prev_row = row_comp
                    first_row_of_comp = False
        sub_origins.append(origins_i)
        sub_bands.append(bands_i)

    routing = route(circuit, placements, hier_labels=hier_labels)
    sheet_boxes = place_sheets(circuit, placements, routing, sheets or ())
    decorations = (
        _block_frames(circuit, blocks, block_names, sub_origins, extents,
                      placements, sub_bands, band_tops)
        if circuit.block_frames else []
    )
    decorations += _sheet_frames(circuit, sheet_boxes, overrides)
    decorations = merge_overlapping_dashes(decorations)
    return LayoutResult(
        placements=placements, routing=routing, sheets=sheet_boxes,
        decorations=decorations,
    )


def _column_extent(
    comps: list, resolved: dict[str, SymbolDef],
    label_of: dict[tuple[str, str], str],
    hier_pins: set[tuple[str, str]] = frozenset(),
) -> tuple[float, float]:
    """How far a column reaches to the left and right of its origin.

    Per pin it books the room its label really takes, on the side the
    label really grows: the stub leaves the pin's own face (the same rule
    :func:`route` applies), a horizontal stub's label continues outward
    from the stub end, and a vertical stub's label grows horizontally from
    the pin's own x. Hierarchical labels add their glyph. The rotated body
    outline is booked so a wide body with few pins is still wrapped, and
    the reference/value fields are booked exactly where the writer draws
    them (upright symbols: half of the wider of the two texts centred on
    the origin; rotated ones: ref left of the body, value right of it, at
    the same offsets :func:`field_offsets` returns). The block heading
    text is not booked here: it draws once at the frame's left edge and
    both frame builders reserve its room at frame level.
    """
    left = MIN_EXTENT
    right = MIN_EXTENT
    rects_cache: dict[int, list] = {}
    length_cache: dict[int, dict[str, float]] = {}
    for comp in comps:
        for row_comp in _unit_rows(comp, resolved):
            symbol = resolved[row_comp.ref]
            rects = rects_cache.get(id(symbol))
            if rects is None:
                rects = _body_rects(symbol)
                rects_cache[id(symbol)] = rects
            lengths = length_cache.get(id(symbol))
            if lengths is None:
                lengths = _pin_lengths(symbol)
                length_cache[id(symbol)] = lengths
            # The rotated symbol graphics (pins + body) stay inside the frame.
            _up, _down, sleft, sright = _touches(symbol, row_comp.rot, rects)
            left = max(left, -sleft + 1.27)
            right = max(right, sright + 1.27)
            # The writer draws ref/value with field_offsets(): book those very
            # boxes (1.27 mm per character is the same conservative room the
            # net labels get).
            value = row_comp.value or symbol.lib_id.split(":", 1)[1]
            ref_off, val_off = field_offsets(symbol, row_comp.rot)
            # KiCad renders the unit letter of a multi-unit symbol on the
            # reference ("U5A", "U5B") while the stored ref stays plain.
            ref_text = (
                row_comp.ref + chr(ord("A") + row_comp.unit - 1)
                if symbol.units > 1 else row_comp.ref
            )
            for off, text in ((ref_off, ref_text), (val_off, value)):
                if not text:
                    continue
                w = LABEL_ADVANCE * len(text)
                if off[1] != 0.0:  # vertical field, centred on the origin x
                    box_l, box_r = -w / 2, w / 2
                else:  # horizontal field beside a rotated symbol
                    box_l, box_r = off[0] - w / 2, off[0] + w / 2
                if box_l < 0:
                    left = max(left, -box_l)
                if box_r > 0:
                    right = max(right, box_r)
            for num, pin in symbol.pins.items():
                if pin.unit not in (0, row_comp.unit):
                    continue  # another unit's instance books its own pins
                off = _proj_rel(pin.x, pin.y, row_comp.rot)[0]
                dx, _dy = _stub_direction(pin, row_comp.rot, rects, lengths)
                net = label_of.get((row_comp.ref, num))
                w = 1.27  # margin for the bare pin, no stub/label
                if net:
                    w = LABEL_ADVANCE * len(net)
                    if (row_comp.ref, num) in hier_pins:
                        w += HIER_GLYPH  # the label's own glyph
                # route() justifies: a leftward stub's label grows left, every
                # other stub's label grows right (vertical stubs included).
                anchor = off + (dx * STUB if dx else 0.0)
                x0 = anchor - (w if dx < 0 else 0.0)
                x1 = anchor + (w if dx >= 0 else 0.0)
                left = max(left, -x0)
                right = max(right, x1)
    return (snap(left), snap(right))


def pin_position(symbol: SymbolDef, number: str, x: float, y: float, rot: int):
    pin = symbol.pins.get(number)
    if pin is None:
        raise KeyError(f"Pin '{number}' not defined on {symbol.lib_id}")
    return pin_projected(symbol, pin, x, y, rot)


def pin_projected(symbol, pin: Pin, x: float, y: float, rot: int):
    """Absolute schematic position of a library pin (verified transform)."""
    px, py = pin.x, pin.y
    if rot == 0:
        sx, sy = x + px, y - py
    elif rot == 90:
        sx, sy = x - py, y - px
    elif rot == 180:
        sx, sy = x - px, y + py
    elif rot == 270:
        sx, sy = x + py, y + px
    else:
        raise ValueError(f"Unsupported rotation: {rot}")
    return (snap(sx), snap(sy))


def route(circuit: Circuit, placements: dict[str, Placement],
          hier_labels: dict[str, str] | None = None) -> Routing:
    """Route every net by outward stubs with local labels.

    Each pin gets a short wire stub pointing away from its symbol body and a
    local label carrying the net name. KiCad connects labels electrically by
    name, so this is intrinsically collision-free: no wire can ever cross a
    symbol body or another net's routing. Net names also land directly in
    the exported netlist.

    ``hier_labels`` maps net names to hierarchical label shapes. The first
    stub of such a net gets a hierarchical label (so a parent sheet pin can
    join the net); the other stubs keep plain local labels.

    Two guards keep the drawn text overlap-free:

    - Pins of one net that sit on the exact same coordinate (several GND
      pins of a dense module folded onto one point) share one stub: the
      first draws the wire and its label, the rest add nothing — a second
      stub would redraw the same wire and stack a second label on the
      first (and, before per-unit placement, two units of one symbol
      shortened through that path into wrong nets).
    - A pin stubbing vertically grows its label sideways from the stub
      end, so a neighbour pin 2.54 mm away labels to exactly the same
      height and the texts collide. Such stubs stretch (or shorten)
      through candidate lengths until the label box clears everything
      already drawn: every earlier label book and every instance's
      reference/value field.
    """
    routing = Routing()
    hier_done: set[str] = set()

    # Body rectangles per symbol: stubs leave the body face a pin sits on
    # (see _stub_direction). Cached per symbol object.
    body_cache: dict[int, list[tuple[float, float, float, float]]] = {}
    length_cache: dict[int, dict[str, float]] = {}

    # Everything a new label must not run into: the reference/value field
    # boxes of every placed instance (each unit row has its own pair).
    booked: list[tuple[float, float, float, float]] = []
    values = {c.ref: (c.value or "") for c in circuit.components}
    symbols = {pl.ref: pl.symbol for pl in placements.values()}
    for pl in placements.values():
        value = values.get(pl.ref) or pl.symbol.lib_id.split(":", 1)[1]
        booked.extend(_field_boxes(pl, value))

    for net in circuit.nets:
        conns = [c for c in net.connections if c.component in placements]
        if not conns:
            continue
        shape = None
        if hier_labels and net.name in hier_labels and net.name not in hier_done:
            hier_done.add(net.name)
            shape = hier_labels[net.name]
        # Coincident same-net pins share one stub (see docstring).
        drawn: set[tuple[float, float]] = set()
        for conn in conns:
            symbol = symbols[conn.component]
            pin = symbol.pins[conn.pin]
            placement = placement_for(placements, conn.component, pin)
            if placement.pins.get(conn.pin) is None:
                # The pin belongs to no placed instance of its ref —
                # this can only be a spec inconsistency; route nothing.
                raise KeyError(
                    f"Net {net.name!r} routes {conn.component} pin "
                    f"{conn.pin}, which no placement draws")
            rects = body_cache.get(id(symbol))
            if rects is None:
                rects = _body_rects(symbol)
                body_cache[id(symbol)] = rects
            lengths = length_cache.get(id(symbol))
            if lengths is None:
                lengths = _pin_lengths(symbol)
                length_cache[id(symbol)] = lengths
            direction = _stub_direction(pin, placement.rot, rects, lengths)
            start = placement.pins[conn.pin]
            if start in drawn:
                continue
            drawn.add(start)
            justify = "right" if direction[0] < 0 else "left"
            if direction[1] == 0:
                end = (snap(start[0] + direction[0] * STUB), start[1])
                box = _label_box(net.name, end, justify, shape)
            else:
                # Vertical stub: stretch until the label is clear.
                end = box = None
                for length in _VERT_STUB_CHOICES:
                    cand = (start[0],
                            snap(start[1] + direction[1] * length))
                    cand_box = _label_box(net.name, cand, justify, shape)
                    if not any(_overlap(cand_box, b) for b in booked):
                        end, box = cand, cand_box
                        break
                if end is None:
                    end = (start[0],
                           snap(start[1] + direction[1] * STUB))
                    box = _label_box(net.name, end, justify, shape)
            booked.append(box)
            routing.wires.append([start, end])
            # Horizontal text keeps labels readable regardless of stub direction,
            # but the justification follows it: a leftward stub's label grows
            # to the left so it never runs across the symbol body.
            routing.labels.append((net.name, end, 0, justify, shape))
            shape = None  # only the first stub of a hier net is the port
    return routing


def _label_box(text: str, end: tuple[float, float], justify: str,
               shape: str | None) -> tuple[float, float, float, float]:
    """Box of a drawn label: (x0, y0, x1, y1), measured on KiCad's own
    SVG export. The text baseline sits at the stub end; the glyph box
    reaches 0.92 mm above and 0.35 mm below it, and a hierarchical
    label's diamond glyph hangs before the text on the wire side."""
    w = LABEL_ADVANCE * len(text)
    if justify == "right":
        x0, x1 = end[0] - w, end[0]
    else:
        x0, x1 = end[0], end[0] + w
    if shape is not None:
        x0 -= 1.27
        x1 += 1.46
    return (x0, end[1] - 0.92, x1, end[1] + 0.35)


def _field_boxes(pl: Placement, value: str
                 ) -> list[tuple[float, float, float, float]]:
    """Boxes of an instance's reference/value field texts, as the writer
    draws them: centred at the ``field_offsets`` point, 1.27 mm per
    character. Beside a rotated symbol the field text reads vertically."""
    boxes: list[tuple[float, float, float, float]] = []
    ref_off, val_off = field_offsets(pl.symbol, pl.rot)
    for off, text in ((ref_off, pl.ref), (val_off, value)):
        if not text:
            continue
        w = LABEL_ADVANCE * len(text)
        cx, cy = pl.x + off[0], pl.y + off[1]
        if off[1] != 0.0:  # above/below an upright symbol: horizontal text
            boxes.append((cx - w / 2, cy - TEXT_HALF,
                          cx + w / 2, cy + TEXT_HALF))
        else:  # beside a rotated symbol: vertical text
            boxes.append((cx - TEXT_HALF, cy - w / 2,
                          cx + TEXT_HALF, cy + w / 2))
    return boxes


def _overlap(a: tuple[float, float, float, float],
             b: tuple[float, float, float, float]) -> bool:
    """Positive-area intersection of two (x0, y0, x1, y1) boxes; boxes
    that merely touch along an edge do not overlap."""
    return (a[0] < b[2] and b[0] < a[2]
            and a[1] < b[3] and b[1] < a[3])


def _sheet_key(filename: str) -> str:
    """``block_boxes()`` key of a sub-sheet: ``'<filename stem>_sheet'``."""
    return str(filename).removesuffix(".kicad_sch") + "_sheet"


def _pin_label_room(names: list[str]) -> float:
    """Room pin-name labels take beyond a sheet box edge, plus margin."""
    if not names:
        return 1.27
    return STUB + max(len(n) for n in names) * LABEL_ADVANCE + 1.27


def _sheet_label_room(box, side: str) -> float:
    """Label room beyond a placed sheet box's left/right edge."""
    return _pin_label_room([n for n, _d, _p, s in box.pins if s == side])


def place_sheets(circuit, placements, routing, sheets) -> list[SheetBox]:
    """Position sub-sheet boxes and route their pin stubs.

    A sheet box goes right of everything already placed, so its pin stubs
    (which carry the same net label the parent wire already has) sit in free
    space. Boxes that would pass the right page edge move to a lower row.
    Pin names become the net labels: KiCad joins a parent net to its
    sub-sheet circuit through the shared name (sheet pin + hierarchical
    label in the child file).
    """
    if not sheets:
        return []
    overrides = circuit.block_boxes or {}
    boxes: list[SheetBox] = []
    content_right = _content_right(circuit, placements, routing)
    content_bottom = _content_bottom(placements, routing)
    for spec in sheets:
        key = _sheet_key(spec.filename)
        spec_box = overrides.get(key) or overrides.get(
            key.removesuffix("_sheet"))
        # Pins on both edges (KiCad demo style): outputs to the right,
        # everything else fills the left to half the pins. Height covers
        # the fuller edge.
        count = len(spec.pins)
        n_left = (count + 1) // 2
        cap_right = count - n_left
        outputs = [p for p in spec.pins if p[1] == "output"]
        rest = [p for p in spec.pins if p[1] != "output"]
        left: list[tuple[str, str]] = []
        right: list[tuple[str, str]] = []
        for pin_spec in outputs:
            if len(right) < cap_right:
                right.append(pin_spec)
            else:
                left.append(pin_spec)
        for pin_spec in rest:
            (left if len(left) < n_left else right).append(pin_spec)
        rows = max(len(left), len(right), 1)
        height = snap(SHEET_PIN_FIRST + (rows - 1) * SHEET_PIN_PITCH
                      + SHEET_PIN_FIRST)
        if spec_box is not None:
            # Fixed frame: the sheet box sits inside it, hugging the
            # frame's left edge below the heading strip; the frame's
            # width must also cover the pin-name labels.
            ext_left_room = _pin_label_room([n for n, _d in left])
            x = snap(spec_box["x"] + ext_left_room)
            y = snap(spec_box["y"] + 13.97)
        else:
            x = snap(content_right + 15.24)
            y = snap(Y0)
            if x + SHEET_BOX_WIDTH + 5.0 > PAGE_RIGHT_LIMIT:
                x = snap(X0)
                y = snap(min(content_bottom + 15.24, 190.5))
        pins: list[tuple[str, str, tuple[float, float], str]] = []
        for i, (name, direction) in enumerate(left):
            pos = (snap(x), snap(y + SHEET_PIN_FIRST + i * SHEET_PIN_PITCH))
            pins.append((name, direction, pos, "left"))
        for i, (name, direction) in enumerate(right):
            pos = (snap(x + SHEET_BOX_WIDTH),
                   snap(y + SHEET_PIN_FIRST + i * SHEET_PIN_PITCH))
            pins.append((name, direction, pos, "right"))
        box = SheetBox(
            uuid=new_sheet_uuid(), title=spec.title,
            filename=spec.filename, x=x, y=y, w=SHEET_BOX_WIDTH, h=height,
            pins=pins,
        )
        for name, _direction, pos, side in box.pins:
            end = (snap(pos[0] - STUB if side == "left" else pos[0] + STUB),
                   pos[1])
            routing.wires.append([pos, end])
            routing.labels.append((name, end, 0,
                                   "right" if side == "left" else "left",
                                   None))
        content_bottom = max(content_bottom, y + height)
        content_right = max(content_right, x + SHEET_BOX_WIDTH)
        boxes.append(box)
    return boxes


def _sheet_frames(circuit, sheet_boxes: list[SheetBox],
                  overrides: dict) -> list:
    """Dashed outline frame + heading around every sub-sheet box.

    The frame wraps the sheet box plus the room its pin-name labels take
    on each side, in the same style as the functional-block frames: a
    dashed rectangle with the heading (from ``mark_blocks`` under the
    sheet's ``block_boxes`` key, else the sheet title) inside the
    top-left corner. A sheet whose key has a ``block_boxes`` override
    gets exactly the declared rectangle instead.
    """
    if not circuit.block_frames:
        return []
    lines: list = []
    texts: list = []
    for box in sheet_boxes:
        key = _sheet_key(box.filename)
        heading = circuit.block_headings.get(key, box.title)
        spec = overrides.get(key) or overrides.get(
            key.removesuffix("_sheet"))
        if spec:
            left = snap(spec["x"])
            top = snap(spec["y"])
            right = snap(spec["x"] + spec["width"])
            bottom = snap(spec["y"] + spec["height"])
        else:
            room_left = _sheet_label_room(box, "left")
            room_right = _sheet_label_room(box, "right")
            left = snap(box.x - room_left)
            top = snap(box.y - 13.97)
            right = snap(box.x + box.w + room_right)
            bottom = snap(box.y + box.h + 6.35)
        heading_x = left + 2.54
        heading_y = top + 3.81
        texts.append(GraphicText(
            heading_x, heading_y, heading, justify="left",
        ))
        # The sheet-file name ("Sheetfile", e.g. ``lolin32_internal.kicad_sch``)
        # sits inside the block frame, on the heading line and just after
        # the heading ("Sub-block"). ``file_pos`` anchors the rendered
        # text's left edge, vertically centred on the heading baseline.
        heading_right = (heading_x + HEADING_GLYPH_LEFT
                         + len(heading) * HEADING_ADVANCE)
        file_left = heading_right + SHEETFILE_GAP
        box.file_pos = (file_left - SHEETFILE_GLYPH_LEFT, heading_y)
        if not spec:
            # A computed frame grows so the file name stays inside it.
            right = max(right, snap(
                file_left + len(box.filename) * LABEL_ADVANCE))
        lines.extend([
            GraphicLine(left, top, right, top, style="dash"),
            GraphicLine(left, bottom, right, bottom, style="dash"),
            GraphicLine(left, top, left, bottom, style="dash"),
            GraphicLine(right, top, right, bottom, style="dash"),
        ])
    return lines + texts


def _block_frames(circuit, blocks, block_names, sub_origins, extents,
                  placements, sub_bands=None, band_tops=None) -> list:
    """Dashed rectangle + heading per functional block.

    Blocks without a declared ``block_boxes`` outline are sized from the
    placed geometry. Butt-joined frames, band sharing, and content
    wrapping described below apply to computed frames only.

    Neighbouring computed block frames butt against each other: a
    block's right edge is exactly the next block's left edge, so their
    vertical sides coincide in one dashed line (the D32 reference sheet
    draws its section borders the same way). A computed block frame
    spans all of its sub-columns (over-tall blocks flow into a sibling
    part column inside the same frame) and wraps the widest element
    including its pin stubs, net labels and heading text, and the bottom
    edge ends with the block's own last element (6.35 clears the
    under-symbols label text). Only the top edge is shared for computed
    frames: every frame on one horizontal band starts at the same
    height, the band top minus the heading strip, because each block's
    first element starts with its topmost pin at that band top. A block
    whose sub-columns wrap into a further band gets one frame segment
    per band it occupies.

    A block with a declared ``block_boxes`` outline uses exactly the
    declared rectangle. ``x``/``y``/``width``/``height`` are the only
    truth for that block: no clamping against previous blocks, no
    growth past declared edges, no shift for content or heading text,
    and no effect on later blocks' declared rectangles.
    """
    lines: list = []
    texts: list = []
    if sub_bands is None:
        sub_bands = [[0] * len(subs) for subs in blocks]
    if band_tops is None:
        band_tops = {0: Y0}

    # Placements grouped by ref: a multi-unit component owns one
    # instance per unit, all under the same ref.
    by_ref: dict[str, list] = {}
    for pl in placements.values():
        by_ref.setdefault(pl.ref, []).append(pl)

    for bi, subs in enumerate(blocks):
        heading = circuit.block_headings.get(
            block_names[bi], block_names[bi].upper())
        spec = (circuit.block_boxes or {}).get(block_names[bi])
        reach: dict[int, tuple[float, float]] = {}
        pin_ys: dict[int, list[float]] = {}
        val_ys: dict[int, list[float]] = {}
        for si, group in enumerate(subs):
            if not group:
                continue
            band = sub_bands[bi][si]
            ext_left, ext_right = extents[bi][si]
            seg = reach.get(band, (1e9, -1e9))
            reach[band] = (
                min(seg[0], sub_origins[bi][si] - ext_left),
                max(seg[1], sub_origins[bi][si] + ext_right),
            )
            ys = pin_ys.setdefault(band, [])
            vys = val_ys.setdefault(band, [])
            for comp in group:
                # Every unit row of the component deepens the frame:
                # each instance draws its own pins and value text.
                for pl in by_ref[comp.ref]:
                    ys.extend(y for _x, y in pl.pins.values())
                    # the value text hangs FIELD_GAP under the lowest graphic
                    up, down, _l, _r = _touches(pl.symbol, pl.rot,
                                                _body_rects(pl.symbol))
                    vys.append(pl.y + down + FIELD_GAP + TEXT_HALF)
        if spec:
            # Project-fixed frame: exactly the declared rectangle. x/y
            # and width/height are not adjusted for content, previous
            # blocks, heading text, component at= overrides, or later
            # blocks.
            left = snap(spec["x"])
            top = snap(spec["y"])
            right = snap(spec["x"] + spec["width"])
            bottom = snap(spec["y"] + spec["height"])
            lines.extend([
                GraphicLine(left, top, right, top, style="dash"),
                GraphicLine(left, bottom, right, bottom, style="dash"),
                GraphicLine(left, top, left, bottom, style="dash"),
                GraphicLine(right, top, right, bottom, style="dash"),
            ])
            texts.append(GraphicText(
                left + 2.54, top + 3.81, heading, justify="left",
            ))
            continue
        for band, (left, right) in reach.items():
            if not pin_ys[band]:
                continue
            top = snap(band_tops.get(band, Y0) - 13.97)
            # The frame's bottom edge clears the block's last drawn text:
            # either its own 6.35 under-symbols margin or the bottom of
            # the lowest value label, whichever reaches deeper.
            bottom = max(max(pin_ys[band]) + 6.35,
                         max(val_ys[band]) + 0.64)
            bottom = min(snap(bottom), PAGE_BOTTOM_LIMIT)
            # Keep the heading text inside the frame's right edge.
            right = max(right, left + 2.54 + len(heading) * HEADING_ADVANCE)
            lines.extend([
                GraphicLine(left, top, right, top, style="dash"),
                GraphicLine(left, bottom, right, bottom, style="dash"),
                GraphicLine(left, top, left, bottom, style="dash"),
                GraphicLine(right, top, right, bottom, style="dash"),
            ])
            texts.append(GraphicText(
                left + 2.54, top + 3.81, heading, justify="left",
            ))
    return lines + texts


def new_sheet_uuid() -> str:
    import uuid as _uuid
    return str(_uuid.uuid4())


def _content_right(circuit, placements, routing) -> float:
    """Right reach of placed symbols, their texts, wires and label text."""
    right = X0
    values = {c.ref: (c.value or "") for c in circuit.components}
    for pl in placements.values():
        value = values.get(pl.ref) or pl.symbol.lib_id.split(":", 1)[1]
        _ref_off, val_off = field_offsets(pl.symbol, pl.rot)
        if val_off[1] != 0.0:
            # upright symbol: the value draws centred under it
            reach = pl.x + max(15.24, LABEL_ADVANCE * len(value) / 2)
        else:
            # rotated symbol: the value sits right of its body edge
            reach = pl.x + val_off[0] + LABEL_ADVANCE * len(value)
        right = max(right, reach)
    for wire in routing.wires:
        right = max(right, wire[-1][0])
    for text, pos, _rot, justify, _shape in routing.labels:
        reach = pos[0] + (LABEL_ADVANCE * len(text) + HIER_GLYPH
                          if justify == "left" else 1.27)
        right = max(right, reach)
    return right


def _content_bottom(placements, routing) -> float:
    """Bottom reach of placed symbols, their value texts, wires, labels."""
    bottom = Y0
    for pl in placements.values():
        up, down, _l, _r = _touches(pl.symbol, pl.rot, _body_rects(pl.symbol))
        bottom = max(bottom, pl.y + down + FIELD_GAP + TEXT_HALF)
    for wire in routing.wires:
        bottom = max(bottom, wire[-1][1])
    for _text, pos, _rot, _justify, _shape in routing.labels:
        bottom = max(bottom, pos[1] + 1.27)
    return bottom


def is_power_net(name: str) -> bool:
    return any(name.startswith(h) or name == h for h in POWER_NET_HINTS)
