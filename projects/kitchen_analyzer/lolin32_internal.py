"""KitchenAnalyzer LOLIN32 internal (D32) sub-sheet design, pure Python.

Child-sheet design of `kitchen_analyzer`: `kitchen_analyzer.py` imports
this module and registers `design` as the "LOLIN32 internal (D32)"
hierarchical sheet; KiCad opens `lolin32_internal.kicad_sch`. Block
frames + `block_boxes`, `KitchenAnalyzer:*`, custom TP4054.

All project facts are documented once in `readme.md` in this folder:
source, verified LOLIN D32 rev 1.0.0 pin tables, board electronics,
nine boundary nets, unconnected pins, ERC notes, VERIFY/UNKNOWN.

Source: https://github.com/isarwar93/kitchenAnalyzer
Board electronics verified wire-for-wire vs LOLIN D32 rev 1.0.0
(local/sch_d32_v1.0.0.pdf).

Run: python3 scripts/refresh_py_to_sch.py kitchen_analyzer --export
"""
from kicadgen import Component, Design, connect, custom_symbol, pin

KitchenAnalyzer = "KitchenAnalyzer"  # library nickname shared with the main spec

# ----------------------------------------------------------------------
# LOLIN32 internal circuit, hierarchical sub-sheet.
#
# Everything below is verified wire-for-wire against the D32 rev 1.0.0
# PDF (600 dpi crops). Refs follow the D32 schematic where they are free
# in this project; the module itself gets U2 because the parent's board
# symbol owns U1. TP4054 has no KiCad symbol; the same for none of the
# rest of the parts: everything is a real KiCad library symbol except
# U6 (TP4054).
# ----------------------------------------------------------------------

design = Design(
    name="KitchenAnalyzer_LOLIN32_internal",
    # paper="A3",
    width=360,
    height=195,
    orientation="landscape",
    revision="DRAFT-2",
)

# Block separators with headings, computed by the layout engine.
design.mark_blocks({
    "power": "POWER",
    "controller": "ESP32 MODULE",
    "connector": "HEADERS",
    "usb": "USB / UART",
    "autoflash": "AUTO FLASH",
    "reset": "RESET",
    "led": "ONBOARD LED",
    "battery": "BATTERY / CHARGING",
})

# Outline overrides per block: declared frame geometry (width, height
# and top-left corner, in sheet mm), arranged as a centred two-row grid
# on the A3 sheet with butt-joined frames (no spaces between block walls):
#
#   Top row (y=19.05): POWER → controller → HEADERS → usb
#   Bottom row (y=156.21): battery → reset → led → autoflash
#
# The HEADERS block holds both headers in one block, side by side:
# JP1 flows into the left sub-column and JP2 into the right one inside
# the same frame, not stacked top and bottom. The frame is wide enough
# for two sub-columns (two header widths) and only as tall as one
# header, so the pair reads as facing columns, like the board's two
# pin rows.
#
# The USB / UART block reads the same way, left to right: CH340C (U4)
# in front, then the USB connector (P2), then the decoupling caps
# (C9/C10) last. Its frame is wide enough for three side-by-side
# sub-columns and only as tall as the CH340C column, so the block is
# short and wide instead of one tall stack. The engine orders parts
# inside a block by ref (C10, C9, P2, U4), which is the reverse of the
# wanted reading order, so each USB part carries an exact at=(x, y) at
# its own column (x stepped by the neighbouring part's label extent):
# U4 at the old column x, P2 one CH340C-extent right, the caps one
# USB-extent right of that. Every part is pinned fully inside this
# frame: y is centred in the frame (U4/P2 at y=50.80, the caps split
# above/below it at 38.10/60.96, the 22.86 in-column spacing of the old
# single column so their facing pins never join into one wire), clear
# of the heading at the top and of the bottom wall, with each symbol's
# own labels moving with it.
#
# Each block's left edge touches the previous block's right edge
# (same y-row). Declared rectangle is exact: not clamped, not grown for
# content/labels/heading text, and does not shift later blocks.
design.block_boxes({
    "power":      {"width": 50, "height": 122, "x": 20,  "y": 20},
    "battery":    {"width": 70, "height": 122, "x": 70,  "y": 20},
    "usb":        {"width": 70, "height": 61,  "x": 140, "y": 20},
    "reset":      {"width": 43, "height": 61,  "x": 140, "y": 81},
    "led":        {"width": 43, "height": 61,  "x": 183, "y": 81},
    "autoflash":  {"width": 44, "height": 61,  "x": 226, "y": 81},
    
    "connector":  {"width": 61, "height": 61,  "x": 210, "y": 20},
    "controller": {"width": 66, "height": 122, "x": 270, "y": 20},
})

MODULE_LIB = "RF_Module:ESP32-WROOM-32D"  # library: ESP32-WROOM-32D variant

# Core
module = Component(ref="U2", symbol=MODULE_LIB,
                   value="ESP-WROOM-32", block="controller")

# Power (VBAT/VBUS to the VIN rail, then the 3V3 regulator)
q1 = Component(ref="Q1", symbol="Transistor_FET:AO3401A", value="CJ2301",
               block="power")  # P-MOSFET, the part is CJ2301 per the PDF
d2 = Component(ref="D2", symbol="Device:D_Schottky", value="B5819",
               block="power")
r5 = Component(ref="R5", symbol="Device:R", value="100k", block="power")
r4 = Component(ref="R4", symbol="Device:R", value="100k", block="power")
c3 = Component(ref="C3", symbol="Device:C", value="1uF", block="power")
ldo = Component(ref="U3", symbol="Regulator_Linear:ME6211C33M5",
                value="ME6211", block="power")
c1 = Component(ref="C1", symbol="Device:C", value="1uF", block="power")

# USB UART, left to right: CH340C in front, USB connector next, caps
# last, as three side-by-side sub-columns in the one USB / UART frame.
# The engine orders parts inside a block by ref (C10, C9, P2, U4), so
# declaration/flow order alone cannot give this reading order; the
# at= pins put each part at its wanted column x (stepped by the left
# neighbour's extent: U4 right labels to +12.70, P2 right labels to
# +12.70) and at a y centred inside the frame (see block_boxes note),
# so every part and its labels stay inside the USB / UART walls.
usb = Component(ref="P2", symbol="Connector:USB_B_Micro",
                value="USB-MICRO_5P", block="usb")
uart = Component(ref="U4", symbol="Interface_USB:CH340C", block="usb")
c9 = Component(ref="C9", symbol="Device:C", value="10uF", block="usb")
c10 = Component(ref="C10", symbol="Device:C", value="100nF", block="usb")

# Auto flash (CH340 modem-control pair to RESET / IO0)
dump = Component(ref="U5", symbol="Transistor_BJT:UMH3N", block="autoflash")

# Reset circuit
r1 = Component(ref="R1", symbol="Device:R", value="10k", block="reset")
c4 = Component(ref="C4", symbol="Device:C", value="100nF", block="reset")
k1 = Component(ref="K1", symbol="Switch:SW_Push", value="RESET",
               block="reset")

# Board LED (onboard LED2, active low on IO5)
r9 = Component(ref="R9", symbol="Device:R", value="2k", block="led")
led2 = Component(ref="LED2", symbol="Device:LED", block="led")

# Core rail decoupling (3V3/GND, near the module and the USB section)
c7 = Component(ref="C7", symbol="Device:C", value="10uF", block="power")
c8 = Component(ref="C8", symbol="Device:C", value="100nF", block="power")

# Battery charge + connector + IO35 divider
TP4054 = custom_symbol(  # noqa: N806  (KiCad has no TP4054 symbol)
    "TP4054",
    nickname=KitchenAnalyzer,
    prefix="U",
    value="TP4054",
    pins=[
        # Real TP4054 (SOT-23-5) pinout, per the D32 PDF symbol.
        pin(1, name="CHRG", etype="open_collector", side="right"),
        pin(2, name="GND", etype="power_in", side="left"),
        pin(3, name="BAT", etype="power_out", side="right"),
        pin(4, name="VCC", etype="power_in", side="left"),
        pin(5, name="PROG", etype="passive", side="right"),
    ],
)
charger = Component(ref="U6", symbol=TP4054, value="TP4054",
                    block="battery")
r6 = Component(ref="R6", symbol="Device:R", value="2k", block="battery")
led1 = Component(ref="LED1", symbol="Device:LED", block="battery")
c6 = Component(ref="C6", symbol="Device:C", value="10uF", block="battery")
r7 = Component(ref="R7", symbol="Device:R", value="2k", block="battery")
c2 = Component(ref="C2", symbol="Device:C", value="10uF", block="battery")
p1 = Component(ref="P1", symbol="Connector_Generic:Conn_01x02",
               value="PH-2-W0", block="battery")
r12 = Component(ref="R12", symbol="Device:R", value="100k", block="battery")
# The divider's lower leg: R17 flows directly below R12, so the 100k
# pair reads as one unit on the IO35 sense net inside the battery frame.
r17 = Component(ref="R17", symbol="Device:R", value="100k", block="battery")

# Headers (the board's own 1x16P parts). Both in the one HEADERS block,
# side by side: JP1 left, JP2 right, as facing sub-columns, not stacked
# top and bottom.
jp1 = Component(ref="JP1", symbol="Connector_Generic:Conn_01x16",
                value="1x16P", block="connector")
jp2 = Component(ref="JP2", symbol="Connector_Generic:Conn_01x16",
                value="1x16P", block="connector")

# Child-sheet PWR_FLAG: the VIN rail is built from passive parts only
# (Q1/D2), so ERC would report the ME6211 VCC power input undriven.
vin_flag = Component(ref="#FLG4", symbol="power:PWR_FLAG", value="PWR_FLAG",
                     block="power")

design.add(
    module, q1, d2, r5, r4, c3, ldo, c1, c7, c8,
    usb, uart, c9, c10, dump,
    r1, c4, k1, r9, led2,
    charger, r6, led1, c6, r7, c2, p1, r12, r17,
    jp1, jp2, vin_flag,
)

# Inter-block connectivity: every block joins the others through shared
# net names (same rule for this sheet and the parent). The shared nets
# that tie all blocks into one net-connected whole are:
#
#   3V3 (controller, power, usb, reset, led, connector jp1)
#   GND (controller, power, usb, reset, battery, connector jp2)
#   VBUS (power, usb, battery)
#   VBAT (power, battery)
#   RESET (reset, controller, autoflash)
#   IO0 (autoflash, controller, connector jp2)
#   RTS, DTR (usb, autoflash)
#   LED_ANODE (led, battery)
#   IO5 (led, controller, connector jp2)
#   IO35 (controller, battery)
#   header nets VP, VN, PIR_OUT, GAS_A0, IO33, IO25, IO26, IO27,
#   IO14, IO12, DHT22_DATA (controller, connector jp1)
#   RXD0, TXD0 (controller, usb, connector jp2)

# -- Core power and strap ------------------------------------------------

connect(
    module.pin(2), ldo.pin(5), c1.pin(1),
    c7.pin(1), c8.pin(1), c9.pin(1), c10.pin(1),
    r1.pin(1), r9.pin(1),
    uart.pin("VCC"), uart.pin("V3"),
    jp1.pin(1),
    name="3V3",
)
connect(
    module.pin(1), module.pin(15), module.pin(38),
    ldo.pin(2), c1.pin(2), c3.pin(2),
    c7.pin(2), c8.pin(2), c9.pin(2), c10.pin(2),
    k1.pin(2), c4.pin(2),
    uart.pin("GND"),
    usb.pin(5), r5.pin(2),
    r7.pin(2), c6.pin(2), c2.pin(2), charger.pin(2),
    p1.pin(2), r17.pin(1),
    jp2.pin(1), jp2.pin(16),
    name="GND",
)
connect(
    usb.pin(1), q1.pin(1), r5.pin(1), d2.pin(2),
    charger.pin(4), c6.pin(1), r6.pin(1),
    name="VBUS",
)
# Charging and the battery node.
connect(
    r6.pin(2), led1.pin(2),
    name="LED1_ANODE",
)
connect(led1.pin(1), charger.pin(1), name="CHRG")
connect(
    charger.pin(3), c2.pin(1), p1.pin(1), r12.pin(1), q1.pin(3),
    name="VBAT",
)
connect(r7.pin(1), charger.pin(5), name="PROG")
# System rail: VBAT through Q1 (source on the rail), VBUS through D2,
# into the LDO. Q1's body diode must conduct battery-to-rail and block
# rail-to-battery: with AO3401A numbering (1 G, 2 S, 3 D) the diode runs
# D to S, so pin 3 on VBAT and pin 2 on VIN.
connect(q1.pin(2), d2.pin(1), r4.pin(1), ldo.pin(1), c3.pin(1),
        vin_flag.pin(1), name="VIN")
connect(r4.pin(2), ldo.pin(3), name="VIN_EN")

# -- Reset and auto (flash) ----------------------------------------------

connect(
    r1.pin(2), c4.pin(1), k1.pin(1), module.pin(3), dump.pin(6),
    name="RESET",
)
connect(
    dump.pin(3), module.pin(25),
    jp2.pin(13),
    name="IO0",
)
# CH340C modem lines: DTR/RTS drive the UMH3N transistor pair; with the
# KiCad UMH3N pin naming: E1(1) and B2(5) on RTS, B1(2) and E2(4) on DTR,
# C1(6) on RESET, C2(3) on IO0 (matches the PDF's printed wiring).
connect(uart.pin("~{RTS}"), dump.pin(1), dump.pin(5), name="RTS")
connect(uart.pin("~{DTR}"), dump.pin(2), dump.pin(4), name="DTR")

# -- Board LED -----------------------------------------------------------

connect(r9.pin(2), led2.pin(2), name="LED_ANODE")
connect(led2.pin(1), module.pin(29), jp2.pin(9), name="IO5")

# -- Battery voltage sense divider ---------------------------------------

connect(r12.pin(2), r17.pin(2), module.pin(7), name="IO35")

# -- Header IO nets (each also reaches the module) ------------------------

connect(module.pin(4), jp1.pin(3), name="VP")
connect(module.pin(5), jp1.pin(4), name="VN")
connect(module.pin(6), jp1.pin(5), name="PIR_OUT")
connect(module.pin(8), jp1.pin(6), name="GAS_A0")
connect(module.pin(9), jp1.pin(7), name="IO33")
connect(module.pin(10), jp1.pin(8), name="IO25")
connect(module.pin(11), jp1.pin(9), name="IO26")
connect(module.pin(12), jp1.pin(10), name="IO27")
connect(module.pin(13), jp1.pin(11), name="IO14")
connect(module.pin(14), jp1.pin(12), name="IO12")
connect(module.pin(16), jp1.pin(13), name="DHT22_DATA")
connect(module.pin(23), jp2.pin(15), name="IO15")
connect(module.pin(24), jp2.pin(14), name="IO2")
connect(module.pin(26), jp2.pin(12), name="IO4")
connect(module.pin(27), jp2.pin(11), name="IO16")
connect(module.pin(28), jp2.pin(10), name="LCD_SDA")
connect(module.pin(30), jp2.pin(8), name="IO18")
connect(module.pin(31), jp2.pin(7), name="LCD_SCL")
connect(module.pin(33), jp2.pin(6), name="IO21")
connect(module.pin(34), uart.pin(2), jp2.pin(5), name="RXD0")
connect(module.pin(35), uart.pin(3), jp2.pin(4), name="TXD0")
connect(module.pin(36), jp2.pin(3), name="IO22")
connect(module.pin(37), jp2.pin(2), name="IO23")

# Deliberately unconnected on the child sheet: the module's flash data
# pins 17 to 22 (SD2, SWP/SD3, SCS/CMD, SCK/CLK, SDO/SD0, SDI/SD1: the
# flash is inside the module) and module pin 32 (NC), the USB shield pad
# (the PDF symbol has no shield wire; tie strategy is a hardware
# decision, VERIFY), CH340C R232 and its CTS#/DSR#/RI#/DCD# modem inputs
# (dangling in the PDF), and the USB ID pin (pin 4: dangling in the
# PDF). The regulator's CE enable net is wired through R4 from VIN,
# exactly as drawn in the PDF; "VIN_EN" is only the name of that
# resistor-to-CE net, not a separate control rail.

# Registered by the main spec (kitchen_analyzer.py in this folder) with
# the nine boundary names: 3V3, GND, VBAT, VBUS, GAS_A0, DHT22_DATA,
# PIR_OUT, LCD_SDA, LCD_SCL. The script drives generation:
#     python3 scripts/refresh_py_to_sch.py kitchen_analyzer --export
