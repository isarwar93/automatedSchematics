"""Unit tests for the circuit model."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "generator"))

from kicadgen.core.model import (
    Circuit,
    Component,
    Connection,
    Design,
    Net,
    parse_paper,
)


def demo_circuit() -> Circuit:
    design = Design(name="demo", paper="A4", orientation="landscape")
    circuit = Circuit(design=design)
    circuit.components = [
        Component(ref="R1", symbol="Device:R", value="10k",
                  footprint="Resistor_SMD:R_0603_1608Metric"),
        Component(ref="J1", symbol="Connector:Conn_01x02_Pin", value="UART"),
    ]
    circuit.nets = [
        Net(name="UART_TX", connections=[Connection("J1", "1"),
                                         Connection("R1", "1")]),
        Net(name="UART_RX", connections=[Connection("J1", "2")]),
    ]
    return circuit


class TestModel(unittest.TestCase):
    def test_circuit_basics(self):
        circuit = demo_circuit()
        self.assertEqual(circuit.design.name, "demo")
        self.assertEqual(circuit.design.paper, "A4")
        self.assertFalse(circuit.design.is_custom_size())
        self.assertEqual(len(circuit.components), 2)
        self.assertEqual(len(circuit.nets), 2)
        self.assertEqual(circuit.component("R1").value, "10k")

    def test_paper_plain_string(self):
        name, orientation, width, height = parse_paper("A3")
        self.assertEqual(name, "A3")
        self.assertEqual(orientation, "landscape")
        self.assertIsNone(width)
        self.assertIsNone(height)

    def test_paper_named_size(self):
        name, orientation, width, height = parse_paper(
            {"size": "A3", "orientation": "portrait"})
        self.assertEqual(name, "A3")
        self.assertEqual(orientation, "portrait")
        self.assertIsNone(width)
        self.assertIsNone(height)

    def test_custom_paper_size(self):
        name, orientation, width, height = parse_paper(
            {"width": 220, "height": 180})
        self.assertEqual(name, "User")
        self.assertEqual(orientation, "landscape")
        self.assertEqual(width, 220.0)
        self.assertEqual(height, 180.0)

    def test_non_numeric_custom_paper_rejected(self):
        with self.assertRaises(ValueError):
            parse_paper({"width": "wide", "height": 180})

    def test_pins_connected(self):
        circuit = demo_circuit()
        self.assertEqual(circuit.pins_connected("J1"), {"1", "2"})
        self.assertEqual(circuit.pins_connected("R1"), {"1"})

    def test_connections_are_strings(self):
        conn = demo_circuit().nets[0].connections[0]
        self.assertIsInstance(conn.pin, str)

    def test_component_prefix(self):
        self.assertEqual(Component(ref="R1", symbol="Device:R").prefix(), "R")
        self.assertEqual(Component(ref="U10", symbol="Device:R").prefix(), "U")


if __name__ == "__main__":
    unittest.main()
