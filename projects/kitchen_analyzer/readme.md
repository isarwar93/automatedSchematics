# kitchen_analyzer

Source: https://github.com/isarwar93/kitchenAnalyzer
Design: ESP32 LOLIN32 kitchen monitor with an MQ-2 gas/smoke module, DHT22
temperature/humidity sensor, PIR motion sensor, 16x2 I2C LCD, and a
single-cell LiPo battery input.

The LOLIN32 board is not a custom symbol on this sheet: it is represented
by the "LOLIN32 internal (D32)" hierarchical sub-sheet box. The board
electronics follow the LOLIN D32 rev 1.0.0 schematic
(local/sch_d32_v1.0.0.pdf, title "D32", dated 2018-04-08, ESP-WROOM-32);
they live in the sibling file lolin32_internal.py in this folder, which
also carries the verified header pin tables (both headers are 1x16P and
number their pins 1 to 16) and the wire-for-wire PDF verification notes.
Double clicking the "LOLIN32 internal (D32)" sheet box in KiCad opens the
child file lolin32_internal.kicad_sch.

The nine signals the kitchen analyzer uses cross the sheet boundary by
name (sheet pin = parent net = child net): 3V3, GND, VBAT, VBUS, GAS_A0
(module IO32), DHT22_DATA (IO13), PIR_OUT (IO34), LCD_SDA (IO17),
LCD_SCL (IO19). Every boundary net exists on this sheet as a labelled
stub at the module symbol and on the sheet box; KiCad joins them by name.

Module and display symbols (parent sheet):

- The 16x2 LCD is the real KiCad symbol Display_Character:LCD-016N002L
  (its description reads: LCD 12x2, 8 bit parallel bus, 3V or 5V VDD).
  Because the firmware drives it over I2C, the PCF8574 I2C backpack is
  its own custom symbol (pin style mirrors Interface_Expansion:PCF8574T:
  SCL input, SDA/P0 to P7 bidirectional), and the chain is ESP32 I2C,
  backpack, then the LCD's parallel bus in 4-bit mode.
- No DHT22 symbol ships with KiCad, so the DHT22 module symbol mirrors
  Sensor:DHT11: pin 1 VDD (power_in), pin 2 DATA (bidirectional), pin 3
  NC (no_connect), pin 4 GND (power_in).
- No MQ-2 symbol ships with KiCad; the MQ-2 module symbol is modelled on
  Sensor_Gas:MQ-6's pin style (short pin names, signal pins passive-side,
  power pins power_in), but keeps the module's actual four wires.

Deliberately unconnected (documented, not forgotten): the MQ-2 DO pin
(firmware uses the analog output), LCD DB0 to DB3 (4-bit mode uses DB4
to DB7), LCD VO/A/K and backpack P3 (trim pot and backlight circuitry
live on the backpack board, VERIFY), and the DHT22 NC pad. The spare
LOLIN32 header pins float, they were removed together with the U1
symbol block and are documented on the sub-sheet (readme.md)
together with the onboard LED2 on IO5 and the UNKNOWN firmware
status-LED GPIO.

ERC notes (parent sheet): the deliberate float above is reported by
ERC. PWR_FLAG markers on GND, VBAT and VBUS mark where power enters the
circuit nets. The lib_symbol_issues warnings about the KitchenAnalyzer
library are expected for a project-namespace library; child sheet ERC sanctions documented here. On the parent, VBUS
carries both PWR_FLAG and the sheet pin output (faithful to reality:
USB power enters an otherwise unwired rail).

Hardware review items (VERIFY/UNKNOWN, not invented): MQ-2 heater and
output levels on a 3V3 rail, LCD and backpack supplied at 3.3 V (the
LCD tolerates 3 V VDD per the KiCad symbol description; most I2C
backpacks want 5 V), DHT22 DATA pull-up, PIR supply taken from VBAT
(battery, 3.0 to 4.2 V, because no 5V pin exists on the header) and the
PIR OUT high level feeding IO34 (not 5 V tolerant, input only), the
firmware status-LED GPIO, and the battery connector wiring. Both BT1
(parent sheet, the off-board battery source for the analyzer) and P1
(child sheet, the board's own PH-2-W0 connector) sit on VBAT: the first
represents the user's battery, the second the board's wiring.


## `lolin32_internal` sub-sheet (`lolin32_internal.py`)

Child `kitchen_analyzer` hierarchical sheet "LOLIN32 internal (D32)":
`lolin32_internal.py` -> `lolin32_internal.kicad_sch` (`lolin32_internal_sheet`
block); `kitchen_analyzer.py` imports it and registers `design`; double
click opens child. Verified **wire-for-wire** vs LOLIN D32 rev 1.0.0
(`local/sch_d32_v1.0.0.pdf`, title "D32", 2018-04-08, ESP-WROOM-32; crops
read at 600 dpi). Child `Design(name="KitchenAnalyzer_LOLIN32_internal",
paper="A3", orientation="landscape", revision="DRAFT-2")`, project
nickname `KitchenAnalyzer`, `KitchenAnalyzer:*`. Blocks `mark_blocks`
(POWER/ESP32 MODULE/HEADERS/USB UART/AUTO FLASH/RESET/ONBOARD LED/BATTERY
CHARGING) + `block_boxes`. `R17 at=(246.38, 147.32)`. 

### Header pin tables (both 1x16P, pins 1..16)

JP1: 1=3V3, 2=RESET, 3=VP, 4=VN, 5=IO34, 6=IO32, 7=IO33, 8=IO25, 9=IO26,
10=IO27, 11=IO14, 12=IO12, 13=IO13, 14=EN, 15=VBUS, 16=VBAT.

JP2: 1=GND, 2=IO23, 3=IO22, 4=TXD0, 5=RXD0, 6=IO21, 7=IO19, 8=IO18,
9=IO5, 10=IO17, 11=IO16, 12=IO4, 13=IO0, 14=IO2, 15=IO15, 16=GND.

### Board electronics (as in `lolin32_internal.py`)

- **Power.** Battery VBAT -> system VIN through P-MOSFET **Q1 CJ2301**
  (`Transistor_FET:AO3401A`, gate->VBUS via **R5 100k** pull-down; body
  diode D->S, pin3 VBAT, pin2 VIN); **D2 B5819** Schottky VBUS->VIN;
  **C3 1uF** VIN; **U3 ME6211** (`Regulator_Linear:ME6211C33M5`, value
  ME6211; CE->VIN via **R4 100k**; VOUT 3V3; **C1 1uF**; also ME6211C33M5
  name). 3V3 decoupling **C7 10uF, C8 100nF**. VIN `PWR_FLAG #FLG4`.
  VIN_EN = R4->CE net, not a separate rail.
- **Battery.** **U6 TP4054** charger, no KiCad symbol, custom
  `KitchenAnalyzer:TP4054`, SOT-23-5: 1 CHRG (open_collector), 2 GND,
  3 BAT (power_out), 4 VCC (power_in), 5 PROG. VBUS->VCC **C6 10uF**;
  CHRG open-drain -> LED1 cathode; **LED1 anode->VBUS R6 2k**; **CHRG**
  net; BAT->VBAT **C2 10uF**; **PROG R7 2k**. **P1** board battery
  connector `Connector_Generic:Conn_01x02` value `PH-2-W0`: pin1 VBAT,
  pin2 GND. **IO35** battery-sense divider **R12 100k** VBAT + **R17
  100k** GND. 
- **USB UART.** **P2** `Connector:USB_B_Micro` USB-MICRO_5P 5P: 1 VBUS,
  2 D-, 3 D+, 4 ID, 5 GND (+Shield pad floats, tie VERIFY). **U4 CH340C**
  (`Interface_USB:CH340C`): TXD pin2->RXD0, RXD pin3->TXD0, V3 pin4 +
  VCC pin16 3V3; **R232**, **CTS#**, **DSR#**, **RI#**, **DCD#** float;
  **XI/XO** no-connect; **C9 10uF, C10 100nF** 3V3/GND.
- **Auto flash.** **U5 UMH3N** (`Transistor_BJT:UMH3N`), dual-unit placed
  U5A/U5B. KiCad pins: **E1(1)+B2(5)->RTS**, **B1(2)+E2(4)->DTR**,
  **C1(6)->RESET**, **C2(3)->IO0**; CH340C `~{RTS}`/`~{DTR}` drive;
  RESET/IO0; nets by plain ref+pin. 
- **Reset.** **R1 10k** EN->3V3, **C4 100nF** EN, **K1** `Switch:SW_Push`
  RESET button; **RESET** net; EN.
- **Onboard LED.** **R9 2k** 3V3->LED2, **LED2 cathode IO5**, active low
  (IO5 low lights); no external status-LED; firmware status-LED GPIO
  UNKNOWN. **IO5** net. 
- **Core.** **U2 `RF_Module:ESP32-WROOM-32D`** value `ESP-WROOM-32`
  (module itself U2; parent board symbol owns U1). Module pins wired as
  printed: GND 1/15/38, 3V3 2, RESET->EN 3, VP->SENSOR_VP 4, VN->
  SENSOR_VN 5, IO34 6, IO35 7, IO32 8, IO33 9, IO25 10, IO26 11, IO27
  12, IO14 13, IO12 14, IO13 16, IO15 23, IO2 24, IO0 25 (+auto-flash),
  IO4 26, IO16 27, IO17 28, IO5 29 (LED2), IO18 30, IO19 31, IO21 33,
  RXD0 34, TXD0 35, IO22 36, IO23 37. **Pin 32 NC**; flash pins **17..22
  (SD2,SD3,CMD,CLK,SD0,SD1)** inside module unconnected. 
- **Headers.** JP1/JP2 `Connector_Generic:Conn_01x16` value `1x16P`. 

### Nine boundary nets (name; sheet pin = parent net = child net)

3V3, GND, VBAT, VBUS, GAS_A0 (IO32), DHT22_DATA (IO13), PIR_OUT (IO34),
LCD_SDA (IO17), LCD_SCL (IO19). Remaining LOLIN32 header pins float; no
status-LED circuit. 

### Child-sheet unconnected + ERC

Unconnected: module flash pins 17..22 + pin32 NC; USB shield pad;
CH340C R232 + CTS#/DSR#/RI#/DCD#; USB ID pin4; CE wired via R4. ERC
child: PWR_FLAG VIN; `lib_symbol_issues` `KitchenAnalyzer*` benign;
intentional: **3V3 three power outputs** (ME6211 VOUT + CH340C V3 +
header 3V3); CH340C R232 floats. Parent USB-powered VBAT VERIFY. 

Generate: `python3 scripts/refresh_py_to_sch.py kitchen_analyzer --export`.
