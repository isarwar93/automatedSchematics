"""End-to-end test: Python spec -> .kicad_sch -> (optional) kicad-cli checks."""

import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "generator"))

from kicadgen import Component, Design, connect
from kicadgen.core.sexpr import parse


class TestGenerate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="kicadgen-test-")
        self.out = os.path.join(self.tmp, "design.kicad_sch")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def example_design(self) -> Design:
        design = Design(name="example", paper="A4", orientation="landscape")
        j1 = Component(ref="J1", symbol="Connector:Conn_01x02_Pin",
                       value="UART",
                       footprint="Connector_PinHeader_2.54mm:"
                                 "PinHeader_1x02_P2.54mm_Vertical",
                       block="connector")
        r1 = Component(ref="R1", symbol="Device:R", value="10k",
                       footprint="Resistor_SMD:R_0603_1608Metric",
                       block="interface")
        design.add(j1, r1)
        connect(j1.pin(1), r1.pin(1), name="UART_TX")
        connect(j1.pin(2), r1.pin(2), name="UART_RX")
        return design

    def test_generates_loadable_schematic(self):
        rc = self.example_design().generate(self.out)
        self.assertEqual(rc, 0)
        text = open(self.out, encoding="utf-8").read()
        tree = parse(text)
        self.assertEqual(str(tree[0]), "kicad_sch")
        # lib_symbols must be present and contain both used symbols
        libs = [n for n in tree if isinstance(n, list) and str(n[0]) == "lib_symbols"]
        self.assertTrue(libs)
        names = {
            str(n[1])
            for n in libs[0]
            if isinstance(n, list) and str(n[0]) == "symbol"
        }
        self.assertIn("Device:R", names)
        # Two symbol instances (J1 + R1)
        instances = [n for n in tree if isinstance(n, list) and str(n[0]) == "symbol"]
        self.assertEqual(len(instances), 2)
        # Uuids must be unique
        found = re.findall(r'\(uuid "([^"]+)"\)', text)
        self.assertEqual(len(found), len(set(found)))

    def test_custom_paper_size_emits_user_page(self):
        design = Design(name="custom", width=220.0, height=180.0)
        r1 = Component(ref="R1", symbol="Device:R")
        design.add(r1)
        rc = design.generate(self.out)
        self.assertEqual(rc, 0)
        tree = parse(open(self.out, encoding="utf-8").read())
        papers = [n for n in tree if isinstance(n, list) and len(n) > 2 and str(n[0]) == "paper"]
        self.assertEqual(len(papers), 1)
        paper = papers[0]
        self.assertEqual(str(paper[1]), "User")  # quoted atom in the file
        self.assertEqual(float(paper[2]), 220.0)
        self.assertEqual(float(paper[3]), 180.0)

    def test_named_paper_size_unchanged(self):
        rc = self.example_design().generate(self.out)
        self.assertEqual(rc, 0)
        tree = parse(open(self.out, encoding="utf-8").read())
        papers = [n for n in tree if isinstance(n, list) and str(n[0]) == "paper"]
        self.assertEqual(len(papers), 1)
        paper = papers[0]
        self.assertEqual(str(paper[1]), "A4")
        self.assertEqual(len(paper), 2)

    def test_erc_and_netlist_when_kicad_cli_present(self):
        if shutil.which("kicad-cli") is None:
            self.skipTest("kicad-cli not available")
        rc = self.example_design().generate(self.out, export=True)
        self.assertEqual(rc, 0)
        report = self.out.replace(".kicad_sch", ".erc.rpt")
        self.assertTrue(os.path.isfile(report))
        self.assertIn("ERC messages: 0", open(report).read())
        net = self.out.replace(".kicad_sch", ".net")
        content = open(net).read()
        self.assertIn("UART_TX", content)
        self.assertIn('"J1"', content)
        self.assertIn('"R1"', content)


if __name__ == "__main__":
    unittest.main()
