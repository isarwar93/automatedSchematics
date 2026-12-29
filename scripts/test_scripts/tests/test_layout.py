"""Unit tests for the layout engine (stub direction, stub collisions and
multi-unit symbol placement)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "generator"))

from kicadgen.symbols.custom import build
from kicadgen.drawing.layout import (_body_rects, _stub_direction, place,
                                     placement_for, _unit_rows,
                                     merge_overlapping_dashes)

from kicadgen.core.model import (Circuit, Component, Connection, GraphicLine,
                                 Net, SheetSpec)
from kicadgen.symbols.resolve import Pin, SymbolDef, SymbolResolver

LIBS_AVAILABLE = os.path.isdir("/usr/share/kicad/symbols")


def _tall_symbol():
    """A 16-left/16-right-pin body like the LOLIN32 header symbol."""
    pins = []
    for i in range(16):
        pins.append({"number": f"L{i}", "name": f"IO{i}", "side": "left"})
        pins.append({"number": f"R{i}", "name": f"Q{i}", "side": "right"})
    return build(
        {"name": "Tall16", "reference_prefix": "U", "value": "Tall16",
         "pins": pins}
    )


def _dual_unit_symbol():
    """A two-unit transistor-pair symbol, pin-for-pin like the KiCad
    Transistor_BJT:UMH3N the child sheet uses: unit 1 carries pins
    1 (E1) / 2 (B1) / 6 (C1), unit 2 the mirror pins 3 (C2) / 4 (E2) /
    5 (B2) at the identical library coordinates. Hand-built so the test
    runs without the KiCad libraries installed."""
    pins = {
        "1": Pin("1", "E1", 1.27, -5.08, 0, "passive", unit=1),
        "2": Pin("2", "B1", -8.89, 0.0, 0, "passive", unit=1),
        "6": Pin("6", "C1", 1.27, 5.08, 0, "passive", unit=1),
        "3": Pin("3", "C2", 1.27, 5.08, 0, "passive", unit=2),
        "4": Pin("4", "E2", 1.27, -5.08, 0, "passive", unit=2),
        "5": Pin("5", "B2", -8.89, 0.0, 0, "passive", unit=2),
    }
    return SymbolDef(lib_id="Custom:UMH3N", pins=pins, subtree=[], units=2)


class TestStubDirection(unittest.TestCase):
    def test_tall_symbol_body_rect_found(self):
        rects = _body_rects(_tall_symbol())
        self.assertEqual(len(rects), 1)

    def test_side_pins_stub_outwards_even_at_the_bottom(self):
        # Regression: on a tall body a bottom pin's vertical offset beats
        # the pin offset's dominant axis; the stub must still leave the
        # side face. The old behaviour dropped a pin's stub onto the
        # neighbouring pin, which shorted VBUS into VBAT and merged the
        # LCD control rows in the kitchen-analyzer schematic.
        symbol = _tall_symbol()
        rects = _body_rects(symbol)
        self.assertEqual(_stub_direction(symbol.pins["L0"], 0, rects), (-1, 0))
        self.assertEqual(_stub_direction(symbol.pins["L8"], 0, rects), (-1, 0))
        self.assertEqual(_stub_direction(symbol.pins["L15"], 0, rects), (-1, 0))
        self.assertEqual(_stub_direction(symbol.pins["R15"], 0, rects), (1, 0))

    @unittest.skipUnless(LIBS_AVAILABLE, "KiCad symbol libraries not installed")
    def test_bodyless_symbol_falls_back_to_pin_offset(self):
        # power:PWR_FLAG has no rectangle body and a centre pin; the
        # deterministic default stub points right.
        symbol = SymbolResolver().resolve("power:PWR_FLAG")
        self.assertEqual(_body_rects(symbol), [])
        self.assertEqual(_stub_direction(symbol.pins["1"], 0), (1, 0))


class TestRoutingCollisions(unittest.TestCase):
    def test_stub_ends_do_not_land_on_other_pins(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16"),
            Component(ref="U2", symbol="x:Tall16"),
        ]
        circuit.nets = [
            Net(name="A", connections=[
                Connection("U1", "L15"), Connection("U1", "L12"),
            ]),
            Net(name="B", connections=[
                Connection("U2", "R15"), Connection("U2", "R12"),
            ]),
        ]
        lay = place(circuit, resolved)
        placed = {
            tuple(pos)
            for pl in lay.placements.values()
            for pos in pl.pins.values()
        }
        for wire in lay.routing.wires:
            self.assertNotIn(tuple(wire[-1]), placed)


class TestMultiUnit(unittest.TestCase):
    """One placement per unit of a multi-unit symbol (the UMH3N case).

    KiCad stores a dual part as two instances sharing the Reference;
    drawing both halves on one instance superimposes identical pin
    coordinates and silently short different nets (the U5 auto-flash
    transistor pair once merged RESET with IO0 this way).
    """

    def _dual_circuit(self):
        symbol = _dual_unit_symbol()
        resolved = {"U5": symbol}
        circuit = Circuit()
        circuit.components = [Component(ref="U5", symbol="x:UMH3N")]
        # Pins 6 (unit 1) and 3 (unit 2) share one library coordinate:
        # with per-unit placement they land on different instances.
        circuit.nets = [
            Net(name="RTS", connections=[Connection("U5", "1"),
                                         Connection("U5", "5")]),
            Net(name="DTR", connections=[Connection("U5", "2"),
                                         Connection("U5", "4")]),
            Net(name="RESET", connections=[Connection("U5", "6")]),
            Net(name="IO0", connections=[Connection("U5", "3")]),
        ]
        return circuit, resolved, symbol

    def test_unit_rows_expand_one_row_per_unit(self):
        _circuit, resolved, symbol = self._dual_circuit()
        comp = Component(ref="U5", symbol="x:UMH3N")
        rows = _unit_rows(comp, resolved)
        self.assertEqual([row.unit for row in rows], [1, 2])
        self.assertEqual([row.ref for row in rows], ["U5", "U5"])

    def test_one_placement_per_unit_with_own_pins_only(self):
        circuit, resolved, _symbol = self._dual_circuit()
        lay = place(circuit, resolved)
        self.assertEqual(set(lay.placements), {"U5", "U5#2"})
        base, second = lay.placements["U5"], lay.placements["U5#2"]
        self.assertEqual((base.unit, second.unit), (1, 2))
        self.assertEqual(set(base.pins), {"1", "2", "6"})
        self.assertEqual(set(second.pins), {"3", "4", "5"})
        # The unit rows stack vertically instead of superimposing.
        self.assertGreater(second.y, base.y)
        # Same library coordinate, different instances: no short.
        self.assertNotEqual(base.pins["6"], second.pins["3"])

    def test_placement_for_resolves_the_owning_unit(self):
        _circuit, resolved, symbol = self._dual_circuit()
        circuit = Circuit()
        circuit.components = [Component(ref="U5", symbol="x:UMH3N")]
        lay = place(circuit, resolved)
        self.assertIs(placement_for(lay.placements, "U5", symbol.pins["2"]),
                      lay.placements["U5"])
        self.assertIs(placement_for(lay.placements, "U5", symbol.pins["3"]),
                      lay.placements["U5#2"])

    def test_nets_stub_from_the_owning_unit(self):
        circuit, resolved, _symbol = self._dual_circuit()
        lay = place(circuit, resolved)
        stub_end = {tuple(w[0]): tuple(w[-1]) for w in lay.routing.wires}
        net_at = {tuple(l[1]): l[0] for l in lay.routing.labels}
        owner = {"1": "U5", "2": "U5", "6": "U5",
                 "3": "U5#2", "4": "U5#2", "5": "U5#2"}
        net_of_pin = {"1": "RTS", "2": "DTR", "6": "RESET",
                      "3": "IO0", "4": "DTR", "5": "RTS"}
        self.assertEqual(len(lay.routing.wires), 6)
        for num, net in net_of_pin.items():
            pin_pos = tuple(lay.placements[owner[num]].pins[num])
            self.assertIn(pin_pos, stub_end)
            self.assertEqual(net_at[stub_end[pin_pos]], net)


class TestPositionOverrides(unittest.TestCase):
    """Component(at=(x, y)): an exact position inside the block flow.

    The engine still owns the neighbourhood: the frame wraps the
    overridden part, the column's later rows chain below it and later
    blocks shift right when it juts past the chaining edge.
    """

    def _two_in_one_block(self, override_first: bool):
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(127.0, 88.9) if override_first else None),
            Component(ref="U2", symbol="x:Tall16", block="alpha"),
        ]
        circuit.block_frames = True
        return circuit, resolved

    def test_override_places_the_component_exactly(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(127.0, 88.9)),
        ]
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (127.0, 88.9))

    def test_override_snaps_to_the_grid(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(127.13, 89.0)),
        ]
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (127.0, 88.9))  # nearest 1.27 mm grid points

    def test_column_rows_chain_below_an_override(self):
        lay_plain, resolved = (lambda c: (place(*c), c[1]))(
            self._two_in_one_block(override_first=False))
        lay_over, _ = (lambda c: (place(*c), c[1]))(
            self._two_in_one_block(override_first=True))
        # U2 keeps its column origin x (the override moves only U1) but
        # its row follows U1 down: it chains from the overridden origin.
        self.assertEqual(lay_over.placements["U2"].x,
                         lay_plain.placements["U2"].x)
        self.assertEqual(lay_over.placements["U2"].y,
                         lay_over.placements["U1"].y
                         + (lay_plain.placements["U2"].y
                            - lay_plain.placements["U1"].y))

    def test_override_does_not_wrap_or_shift_for_component_override(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(76.2, 63.5)),  # juts right of the declared box
            Component(ref="U2", symbol="x:Tall16", block="beta"),
        ]
        circuit.block_frames = True
        circuit.block_boxes = {
            "alpha": {"width": 25.4, "height": 63.5,
                      "x": 20.32, "y": 40.64},  # right edge 45.72
        }
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (76.2, 63.5))
        vxs = sorted({round(l.x1, 2) for l in lay.decorations
                      if type(l).__name__ == "GraphicLine"
                      and abs(l.x1 - l.x2) < 0.01})
        # alpha's right edge stays at the declared 45.72; U1 is not folded
        # into the block rectangle. The no-override beta still has three
        # distinct vertical edges: alpha left, shared edge, beta right.
        self.assertEqual(vxs[1], 45.72)
        self.assertEqual(len(vxs), 3)

    def test_multi_unit_override_stacks_unit_rows_from_it(self):
        symbol = _dual_unit_symbol()
        resolved = {"U5": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U5", symbol="x:UMH3N", at=(342.9, 63.5)),
        ]
        lay = place(circuit, resolved)
        base, second = lay.placements["U5"], lay.placements["U5#2"]
        self.assertEqual((base.x, base.y), (342.9, 63.5))
        self.assertEqual(second.x, 342.9)
        self.assertGreater(second.y, base.y)
        self.assertNotEqual(base.pins["6"], second.pins["3"])

    def test_bad_at_raises(self):
        with self.assertRaises(ValueError):
            Component(ref="U9", symbol="x:Tall16", at=(10.0,))
        with self.assertRaises(ValueError):
            Component(ref="U9", symbol="x:Tall16", at=("a", "b"))
        Component(ref="U9", symbol="x:Tall16", at=[10.16, 20.32])  # ok

    def test_bad_position_type_raises(self):
        with self.assertRaises(ValueError):
            Component(ref="U9", symbol="x:Tall16", at=(10.16, 20.32),
                      position_type="page")
        with self.assertRaises(ValueError):
            Component(ref="U9", symbol="x:Tall16", position_type="RELATIVE")
        comp = Component(ref="U9", symbol="x:Tall16")
        self.assertEqual(comp.position_type, "absolute")  # default

    def _relative_circuit(self, override_first=True):
        """U1 (relative override) + U2 in block alpha, U3 in block beta.

        ``block_boxes`` pins alpha's frame to (20.32, 40.64); beta has no
        declared box, so its computed frame starts at alpha's right edge.
        """
        symbol = _tall_symbol()
        resolved = {ref: symbol for ref in ("U1", "U2", "U3")}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(12.7, 25.4) if override_first else None,
                      position_type="relative"),
            Component(ref="U2", symbol="x:Tall16", block="alpha"),
            Component(ref="U3", symbol="x:Tall16", block="beta"),
        ]
        circuit.block_frames = True
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        return circuit, resolved

    def test_relative_offset_from_declared_frame_corner(self):
        circuit, resolved = self._relative_circuit()
        lay = place(circuit, resolved)
        # (20.32 + 12.7, 40.64 + 25.4): the declared frame + the offset.
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (33.02, 66.04))

    def test_relative_zero_is_the_frame_corner(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(0.0, 0.0), position_type="relative"),
        ]
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (20.32, 40.64))

    def test_relative_tracks_the_block_not_the_page(self):
        # Same relative offset in two declared frames at different page
        # spots: the placements differ by the frames' origins only.
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha",
                      at=(12.7, 25.4), position_type="relative"),
            Component(ref="U2", symbol="x:Tall16", block="beta",
                      at=(12.7, 25.4), position_type="relative"),
        ]
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
            "beta": {"width": 50.8, "height": 63.5,
                     "x": 101.6, "y": 203.2},
        }
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (33.02, 66.04))
        self.assertEqual(
            (lay.placements["U2"].x, lay.placements["U2"].y),
            (114.3, 228.6))

    def test_absolute_is_the_default_position_type(self):
        circuit, resolved = self._relative_circuit(override_first=False)
        circuit.components[0].position_type = "absolute"
        circuit.components[0].at = (33.02, 66.04)
        lay = place(circuit, resolved)
        self.assertEqual(
            (lay.placements["U1"].x, lay.placements["U1"].y),
            (33.02, 66.04))

    def test_relative_rows_chain_below_like_absolute(self):
        lay_rel, _ = (lambda c: (place(*c), c[1]))(
            self._relative_circuit(override_first=True))
        # Same page point as an absolute override: every downstream
        # placement (the flowed rows and the neighbouring block) must be
        # identical, i.e. relative adds the corner, nothing else.
        circuit, resolved = self._relative_circuit(override_first=False)
        circuit.components[0].position_type = "absolute"
        circuit.components[0].at = (33.02, 66.04)
        lay_abs = place(circuit, resolved)
        self.assertEqual(
            {ref: (p.x, p.y) for ref, p in lay_rel.placements.items()},
            {ref: (p.x, p.y) for ref, p in lay_abs.placements.items()})

    def test_relative_multi_unit_stacks_from_resolved_point(self):
        symbol = _dual_unit_symbol()
        resolved = {"U5": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U5", symbol="x:UMH3N", block="alpha",
                      at=(10.16, 20.32), position_type="relative"),
        ]
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        lay = place(circuit, resolved)
        base, second = lay.placements["U5"], lay.placements["U5#2"]
        self.assertEqual((base.x, base.y), (30.48, 60.96))
        self.assertEqual(second.x, 30.48)
        self.assertGreater(second.y, base.y)

    def test_relative_against_computed_frame(self):
        """No block_boxes: (0, 0) is the computed frame's top-left corner.

        The corner is read off the drawn frame itself (its lines), so the
        test pins the spec'd meaning of relative, not a re-derivation.
        """
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha"),
            Component(ref="U2", symbol="x:Tall16", block="beta",
                      at=(0.0, 0.0), position_type="relative"),
        ]
        circuit.block_frames = True
        lay = place(circuit, resolved)
        # Beta's computed frame top-left, from its dashed lines: beta's
        # left edge is the shared vertical line at x = U2's origin minus
        # its left extent, and the band top is the topmost horizontal.
        # The placed U1 (alpha, flowed) sits between the two edges, so
        # beta's left is the middle vertical line.
        verticals = sorted({round(l.x1, 2) for l in lay.decorations
                            if type(l).__name__ == "GraphicLine"
                            and abs(l.x1 - l.x2) < 0.01})
        horizontals = [l for l in lay.decorations
                       if type(l).__name__ == "GraphicLine"
                       and abs(l.y1 - l.y2) < 0.01]
        frame_left = verticals[1]
        frame_top = min(round(l.y1, 2) for l in horizontals)
        self.assertEqual(
            (lay.placements["U2"].x, lay.placements["U2"].y),
            (frame_left, frame_top))


class TestMergeOverlappingDashes(unittest.TestCase):
    """Overlapping dashed graphic lines are stroked only once."""

    @staticmethod
    def _dash(x1, y1, x2, y2, style="dash", width=0.254):
        return GraphicLine(x1, y1, x2, y2, width, style)

    def test_exact_duplicate_in_any_direction_is_drawn_once(self):
        out = merge_overlapping_dashes([
            self._dash(0, 0, 10, 0),
            self._dash(10, 0, 0, 0),
        ])
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].x1, out[0].y1, out[0].x2, out[0].y2),
                         (0.0, 0.0, 10.0, 0.0))

    def test_partial_overlap_becomes_one_union_segment(self):
        out = merge_overlapping_dashes([
            self._dash(0, 5, 10, 5),
            self._dash(4, 5, 16, 5),
        ])
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].x1, out[0].y1, out[0].x2, out[0].y2),
                         (0.0, 5.0, 16.0, 5.0))

    def test_contained_segment_is_dropped(self):
        out = merge_overlapping_dashes([
            self._dash(2, 0, 2, 10),
            self._dash(2, 3, 2, 7),
        ])
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].x1, out[0].y1, out[0].x2, out[0].y2),
                         (2.0, 0.0, 2.0, 10.0))

    def test_touching_and_disjoint_segments_are_kept(self):
        out = merge_overlapping_dashes([
            self._dash(0, 0, 5, 0),
            self._dash(5, 0, 10, 0),
            self._dash(20, 0, 25, 0),
        ])
        self.assertEqual(len(out), 3)

    def test_only_dashes_with_the_same_style_and_width_merge(self):
        out = merge_overlapping_dashes([
            self._dash(0, 0, 10, 0),
            self._dash(0, 0, 10, 0, style="long_dash"),
            self._dash(0, 0, 10, 0, width=0.5),
            self._dash(0, 0, 10, 0, style="solid"),
        ])
        self.assertEqual(len(out), 4)

    def test_crossing_lines_do_not_merge(self):
        out = merge_overlapping_dashes([
            self._dash(0, 5, 10, 5),
            self._dash(5, 0, 5, 10),
        ])
        self.assertEqual(len(out), 2)


class TestBlockBoxes(unittest.TestCase):
    """Per-block outline overrides: the frame becomes the declared box."""

    def _two_block_circuit(self):
        symbol = _tall_symbol()
        resolved = {"U1": symbol, "U2": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha"),
            Component(ref="U2", symbol="x:Tall16", block="beta"),
        ]
        circuit.block_frames = True
        return circuit, resolved

    def test_overridden_frame_is_exact(self):
        circuit, resolved = self._two_block_circuit()
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        lay = place(circuit, resolved)
        rects = {(round(l.x1, 2), round(l.y1, 2),
                  round(l.x2, 2), round(l.y2, 2))
                 for l in lay.decorations
                 if type(l).__name__ == "GraphicLine"}
        self.assertIn((20.32, 40.64, 71.12, 40.64), rects)    # top
        self.assertIn((20.32, 104.14, 71.12, 104.14), rects)  # bottom
        self.assertIn((20.32, 40.64, 20.32, 104.14), rects)   # left
        # The right edge is shared with beta's auto frame, so it is one
        # merged dashed line covering both frames, not two overlapping
        # strokes.
        self.assertIn((71.12, 40.64, 71.12, 110.49), rects)   # right (merged)
        # Content follows the frame: topmost pin at the heading strip,
        # every pin inside the box.
        pins = list(lay.placements["U1"].pins.values())
        self.assertEqual(min(y for _x, y in pins), 40.64 + 13.97)
        self.assertTrue(all(20.32 <= x <= 71.12 for x, _y in pins))
        self.assertTrue(all(y <= 104.14 - 6.35 for _x, y in pins))

    def test_override_is_not_clamped_against_previous_block(self):
        circuit, resolved = self._two_block_circuit()
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
            "beta": {"width": 50.8, "height": 63.5,
                     "x": 0, "y": 0},
        }
        lay = place(circuit, resolved)
        rects = {(round(l.x1, 2), round(l.y1, 2),
                  round(l.x2, 2), round(l.y2, 2))
                 for l in lay.decorations
                 if type(l).__name__ == "GraphicLine"}
        # beta's x=0/y=0 is used exactly; it is not clamped after alpha,
        # and it does not rewrite alpha's rectangle.
        self.assertIn((0.0, 0.0, 50.8, 0.0), rects)
        self.assertIn((0.0, 63.5, 50.8, 63.5), rects)
        self.assertIn((0.0, 0.0, 0.0, 63.5), rects)
        self.assertIn((50.8, 0.0, 50.8, 63.5), rects)
        self.assertIn((20.32, 40.64, 71.12, 40.64), rects)
        self.assertIn((20.32, 104.14, 71.12, 104.14), rects)
        self.assertIn((20.32, 40.64, 20.32, 104.14), rects)
        self.assertIn((71.12, 40.64, 71.12, 104.14), rects)

    def test_next_block_shares_the_overridden_frame_edge(self):
        circuit, resolved = self._two_block_circuit()
        circuit.block_boxes = {
            "alpha": {"width": 50.8, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        lay = place(circuit, resolved)
        # The auto frame of "beta" starts at the overridden frame's
        # right edge: the vertical sides coincide.
        xs = sorted({round(l.x1, 2) for l in lay.decorations
                     if type(l).__name__ == "GraphicLine"
                     and abs(l.x1 - l.x2) < 0.01})
        self.assertEqual(xs[0], 20.32)
        self.assertEqual(xs[1], 71.12)
        self.assertGreaterEqual(len(xs), 3)  # beta's left == 71.12 is xs[1]

    def test_override_centers_content_horizontally(self):
        from kicadgen.drawing import layout as L
        symbol = _tall_symbol()
        resolved = {"U1": symbol}
        circuit = Circuit()
        circuit.components = [
            Component(ref="U1", symbol="x:Tall16", block="alpha"),
        ]
        circuit.block_frames = True
        circuit.block_boxes = {
            "alpha": {"width": 127.0, "height": 63.5,
                      "x": 20.32, "y": 40.64},
        }
        lay = place(circuit, resolved)
        ext_left, ext_right = L._column_extent(
            circuit.components, resolved, {})
        origin = lay.placements["U1"].x
        content_mid = ((origin - ext_left) + (origin + ext_right)) / 2
        box_mid = 20.32 + 127.0 / 2
        # Content sits in the middle of the frame, within half a grid
        # step (the nearest snap can only land on the 1.27 mm grid).
        self.assertAlmostEqual(content_mid, box_mid, delta=L.GRID / 2)

    def test_unknown_block_name_raises(self):
        circuit, resolved = self._two_block_circuit()
        circuit.block_boxes = {
            "nope": {"width": 50.8, "height": 63.5,
                     "x": 20.32, "y": 40.64},
        }
        with self.assertRaises(ValueError):
            place(circuit, resolved)

    def _sheet_circuit(self):
        circuit, resolved = self._two_block_circuit()
        sheet = Circuit()
        sheet.components = []
        spec = SheetSpec(title="LOLIN32 internal", filename="child.kicad_sch",
                         circuit=sheet,
                         pins=[("A", "input"), ("B", "input"),
                               ("C", "input"), ("D", "input"),
                               ("E", "input")])
        return circuit, resolved, spec

    def test_sheet_gets_an_auto_frame(self):
        circuit, resolved, spec = self._sheet_circuit()
        circuit.block_frames = True
        lay = place(circuit, resolved, sheets=[spec])
        box = lay.sheets[0]
        frames = {(round(l.x1, 2), round(l.y1, 2),
                   round(l.x2, 2), round(l.y2, 2))
                  for l in lay.decorations
                  if type(l).__name__ == "GraphicLine"}
        # The frame wraps the sheet box, its pin-label room, and the
        # inline file name: the box edge sits `STUB + label width +
        # margin` inside each side.
        from kicadgen.drawing import layout as L
        expected_left = round(box.x - (2.54 + 1 * 1.27 + 1.27), 2)
        content_right = box.x + box.w + (2.54 + 1 * 1.27 + 1.27)
        heading_x = expected_left + 2.54
        file_left = (heading_x + L.HEADING_GLYPH_LEFT
                     + len(spec.title) * L.HEADING_ADVANCE
                     + L.SHEETFILE_GAP)
        expected_right = L.snap(max(
            content_right, file_left + len(spec.filename) * L.LABEL_ADVANCE))
        lefts = sorted({r[0] for r in frames})
        rights = sorted({r[2] for r in frames})
        self.assertIn(expected_left, lefts)
        self.assertIn(round(expected_right, 2), rights)
        self.assertLessEqual(
            box.file_pos[0] + L.SHEETFILE_GLYPH_LEFT
            + len(spec.filename) * L.LABEL_ADVANCE, expected_right)
        # Heading defaults to the sheet title.
        texts = [t.content for t in lay.decorations
                 if type(t).__name__ == "GraphicText"]
        self.assertIn("LOLIN32 internal", texts)

    def test_sheet_frame_override_is_exact(self):
        circuit, resolved, spec = self._sheet_circuit()
        circuit.block_frames = True
        circuit.block_headings = {"child_sheet": "SUB"}
        circuit.block_boxes = {
            "child_sheet": {"width": 66.04, "height": 60.96,
                            "x": 44.45, "y": 125.73},
        }
        lay = place(circuit, resolved, sheets=[spec])
        box = lay.sheets[0]
        # Frame = exactly the declared rectangle.
        rects = {(round(l.x1, 2), round(l.y1, 2),
                  round(l.x2, 2), round(l.y2, 2))
                 for l in lay.decorations
                 if type(l).__name__ == "GraphicLine"}
        self.assertIn((44.45, 125.73, 110.49, 125.73), rects)    # top
        self.assertIn((44.45, 186.69, 110.49, 186.69), rects)    # bottom
        self.assertIn((44.45, 125.73, 44.45, 186.69), rects)     # left
        self.assertIn((110.49, 125.73, 110.49, 186.69), rects)   # right
        # Sheet box inside the frame: left label room in, heading strip down.
        self.assertEqual(box.x, round(44.45 + (2.54 + 1 * 1.27 + 1.27), 2))
        self.assertEqual(box.y, round(125.73 + 13.97, 2))
        # Heading from mark_blocks under the sheet key.
        texts = [t.content for t in lay.decorations
                 if type(t).__name__ == "GraphicText"]
        self.assertIn("SUB", texts)

    def test_sheet_block_name_is_accepted(self):
        circuit, resolved, spec = self._sheet_circuit()
        circuit.block_frames = True
        # The sheet key must not trip the unknown-name validation.
        circuit.block_boxes = {
            "child_sheet": {"width": 66.04, "height": 60.96,
                            "x": 44.45, "y": 125.73},
            "child": {"width": 66.04, "height": 60.96,
                      "x": 44.45, "y": 125.73},
        }
        lay = place(circuit, resolved, sheets=[spec])  # does not raise
        self.assertTrue(lay.decorations)


if __name__ == "__main__":
    unittest.main()


class TestSheetFileOnSubBlock(unittest.TestCase):
    def test_sheetfile_sits_inside_block_after_heading(self):
        from kicadgen.drawing.layout import (_sheet_frames, SheetBox,
                                             SHEETFILE_GAP, HEADING_ADVANCE,
                                             HEADING_GLYPH_LEFT,
                                             SHEETFILE_GLYPH_LEFT)
        circuit = Circuit(
            block_frames=True,
            block_headings={"lolin32_internal_sheet": "Sub-block"},
            block_boxes={"lolin32_internal_sheet":
                         {"x": 44.45, "y": 119.38,
                          "width": 66.04, "height": 60.96}},
        )
        box = SheetBox(uuid="u", title="LOLIN32 internal (D32)",
                       filename="lolin32_internal.kicad_sch",
                       x=55.88, y=133.35, w=38.1, h=40.64, pins=[])
        frames = _sheet_frames(circuit, [box], circuit.block_boxes)
        # the "Sub-block" heading anchor
        heading = [t for t in frames
                   if getattr(t, "content", "") == "Sub-block"][0]
        self.assertIsNotNone(box.file_pos)
        fx, fy = box.file_pos
        # Inside the declared frame, on the heading line.
        self.assertGreater(fx, 44.45)
        self.assertLess(fx, 110.49)
        self.assertEqual(fy, heading.y)
        # Rendered file name starts just after the rendered heading.
        heading_right = (heading.x + HEADING_GLYPH_LEFT
                         + len("Sub-block") * HEADING_ADVANCE)
        self.assertAlmostEqual(fx + SHEETFILE_GLYPH_LEFT,
                               heading_right + SHEETFILE_GAP, places=4)

    def test_sheetfile_default_without_block_frames(self):
        from kicadgen.drawing.layout import _sheet_frames, SheetBox
        circuit = Circuit(block_frames=False)
        box = SheetBox(uuid="u", title="t", filename="f.kicad_sch",
                       x=0.0, y=0.0, w=10.0, h=10.0, pins=[])
        _sheet_frames(circuit, [box], {})
        self.assertIsNone(box.file_pos)
