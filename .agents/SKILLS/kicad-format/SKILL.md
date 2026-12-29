---
name: "kicad-format"
description: "KiCad 9.kicad_sch S-expression format: header stamps, lib_symbols, pins, symbol instances, uuids, sheets, paper. Source is generated text; validate with kicad-cli. Templates in references/format.md."
---

# KiCad schematic format (.kicad_sch)

`.kicad_sch` S-expression templates:
Header facts:  Rule context:
 Generator emits everything;
you normally do not hand-author.

## Header and structure

- Header `(version 20250114)`, `(generator "eeschema")`,
  `(generator_version "9.0")`. Requires KiCad 9. Do not bump/alter;
  KiCad rewrites on upgrade.
- Every object carries fresh UUID v4 every run; never copy a UUID; never
  expect identical UUIDs across runs. Generator emits fresh ones.
- Paper: named `(paper "A4"...)`, custom verified `(paper "User" <w> <h>)`
  NOT bare `(paper <w> <h>)` (parser wants type first). `Design(width=,
  height=)`. `(paper "User"...)` `Failed to load schematic` otherwise.
- Used symbols embedded under `(lib_symbols...)`; custom symbols in
  project namespace `<ProjectName>:<Symbol>`; no unembedded `lib_id`.
- `sheet_instances` near end `(page "1")`; then `(embedded_fonts no)`.
- Unit sub-symbols named `Name_1_1`; `(symbol "Name_1_1"...)`. Missing
  rename => symbol without pins.
- Multi-unit symbol = one instance per unit `(unit N)`, stored Reference
  plain, rendered "U5A"/"U5B". `.agents/SKILLS/layout-engine/SKILL.md`.
- Source of truth generated `.kicad_sch`; SVG/PDF/netlist artifacts.
  `.agents/SKILLS/exports-validation/SKILL.md`. No YAML/JSON specs.
- No em dash in sheet text/captions.

## If it will not load

Compare sheet header + uuid wiring byte for byte against writer output
`generator/the generator package/drawing/writer.py`; regenerate
`the project build script <slug>`; do not bump version
stamp. `.agents/SKILLS/kicad-cli/SKILL.md`.

See

---

# KiCad 9 schematic format notes

Reference for hand-editing `.kicad_sch` files. Formats below were validated by
loading and exporting with KiCad KiCad 9 (`kicad-cli`). The generator
(`generator/the generator package/drawing/writer.py`, run via `the project build script`) emits all of
this correctly.

## Top level

```lisp
(kicad_sch
  (version 20250114)
  (generator "eeschema")
  (generator_version "9.0")
  (uuid "4c1f0a2e-6a3b-4f0e-9c3d-1a2b3c4d5e6f")
  (paper "A4")
  (title_block
    (title "LED indicator")
    (rev "1")
    (company "ACME")
    (date "2026-10-23")
  )
  (lib_symbols; one (symbol "Library:Name"...) per symbol used
  ); junctions, wires, labels, symbols, sheets, texts...
  (sheet_instances
    (path "/"
      (page "1")
    )
  )
  (embedded_fonts no)
)
```

- `version 20250114` is KiCad 9. KiCad 8 uses `20231120`; KiCad 9 opens both,
  KiCad 8 refuses a newer file.
- `(page "1")` is a **quoted string**.
- Section order is tolerant, but keep `lib_symbols` before instances and
  `sheet_instances` near the end.
- Coordinates are millimetres. Schematic Y grows **down**.

## Embedded symbols

Every `(lib_id...)` used by an instance must have a matching definition in
`lib_symbols`. Copy it from `installed symbol libraries/<Library>.kicad_sym` and
rename the outer symbol to the full `Library:Name`:

```lisp
(lib_symbols
  (symbol "Device:R"
    (pin_numbers (hide yes))
    (pin_names (offset 0))
    (exclude_from_sim no)
    (in_bom yes)
    (on_board yes)
    (property "Reference" "R" (at 2.032 0 90)
      (effects (font (size 1.27 1.27))))
    (property "Value" "R" (at 0 0 90)
      (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at -1.778 0 90)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "~" (at 0 0 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Description" "Resistor" (at 0 0 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (symbol "R_0_1"
      (rectangle (start -1.016 -2.54) (end 1.016 2.54)
        (stroke (width 0.254) (type default))
        (fill (type none))))
    (symbol "R_1_1"
      (pin passive line (at 0 3.81 270) (length 1.27)
        (name "~" (effects (font (size 1.27 1.27))))
        (number "1" (effects (font (size 1.27 1.27)))))
      (pin passive line (at 0 -3.81 90) (length 1.27)
        (name "~" (effects (font (size 1.27 1.27))))
        (number "2" (effects (font (size 1.27 1.27)))))
    )
  )
)
```

The `(effects...)` bodies are abbreviated above for readability; whitespace is
insignificant.

### Derived symbols (`extends`)

A library symbol such as `Amplifier_Operational:LM358` is:

```lisp
(symbol "LM358"
  (extends "LM2904")
  (property "Reference" "U"...)
  (property "Value" "LM358"...)
)
```

When embedding, KiCad flattens it:

1. Copy the parent (`LM2904`) definition.
2. Overlay the derived symbol's fields; properties are keyed by property name.
3. Keep the parent's unit sub-symbols, but rename them
   `LM358_1_1`, `LM358_2_1`,... (the prefix must match the symbol name).
4. Rename the outer symbol to `Amplifier_Operational:LM358`.

If the unit names still say `LM2904_1_1`, KiCad fails to load the file with
`Failed to load schematic`.

## Symbol instance

```lisp
(symbol
  (lib_id "Device:R")
  (at 101.6 88.9 0); X Y rotation (0/90/180/270, CCW)
  (unit 1)
  (exclude_from_sim no)
  (in_bom yes)
  (on_board yes)
  (dnp no)
  (uuid "0d9f7c2a-...")
  (property "Reference" "R1"
    (at 104.14 87.63 0)
    (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" "1k"
    (at 104.14 90.17 0)
    (effects (font (size 1.27 1.27)) (justify left)))
  (property "Footprint" "Resistor_SMD:R_0805_2012Metric"
    (at 101.6 88.9 0)
    (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "~"
    (at 101.6 88.9 0)
    (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" ""
    (at 101.6 88.9 0)
    (effects (font (size 1.27 1.27)) (hide yes)))
  (pin "1" (uuid "..."))
  (pin "2" (uuid "..."))
  (instances
    (project "board"
      (path "/4c1f0a2e-6a3b-4f0e-9c3d-1a2b3c4d5e6f"
        (reference "R1")
        (unit 1)
      )
    )
  )
)
```

- The `path` starts with `/` and the **root schematic's UUID**.
- `project` is normally the `.kicad_pro` name; a standalone file uses the file
  stem and still loads.
- List **all** pin numbers, including pins belonging to other units. A multi-unit
  part has one instance per unit, same `Reference`, different `(unit N)`.
- Reference prefixes: `R`, `C`, `L`, `D`, `Q`, `U`, `J`, `SW`, `#PWR`, `#FLG`.
  Power symbols use hidden references (`#PWR01`, `#FLG01`).
- Hidden standard properties are still required: `Footprint`, `Datasheet`,
  `Description`.
- The visible field position is independent of the symbol rotation, but the
  field **angle is relative to the symbol**. To keep text upright:
  `0°`/`180°` symbols use angle `0`; a `90°` symbol uses `270`; a `270°` symbol
  uses `90`. Writing `180` for a 180°-rotated symbol renders the text upside
  down. The generator handles this.

## Pin placement and rotation

Library pins are Y-up; schematic pins are Y-down.

```
0°    (X + px, Y - py)
90°   (X - py, Y - px)
180°  (X - px, Y + py)
270°  (X + py, Y + px)
```

`(px, py)` is the pin's `(at px py angle)` in the library unit sub-symbol
(`Name_0_1` for common pins, `Name_<unit>_1` for the selected unit). The
connection point is that `at`, not the far end of the pin line.

Example: `Device:R` pins are at `(0, 3.81)` and `(0, -3.81)`. At `(101.6, 88.9)`
rotation 0 they connect at `(101.6, 85.09)` and `(101.6, 92.71)`.

All these coordinates are multiples of 1.27 mm. Keep symbol origins and wire
endpoints on that grid.

## Wires, junctions, no-connects

```lisp
(wire
  (pts (xy 101.6 92.71) (xy 101.6 99.06))
  (stroke (width 0) (type default))
  (uuid "..."))

(junction
  (at 101.6 95.25)
  (diameter 0)
  (color 0 0 0 0)
  (uuid "..."))

(no_connect
  (at 101.6 97.79)
  (uuid "..."))
```

A junction must be at a point where wire **segments end**. If three wires meet
at a point on an existing wire's span, split the wire at that point first:

```lisp; before: one wire 92.71 -> 99.06, plus a horizontal branch at 95.25
(wire (pts (xy 101.6 92.71) (xy 101.6 95.25))...)
(wire (pts (xy 101.6 95.25) (xy 101.6 99.06))...)
(junction (at 101.6 95.25)...)
```

A junction in the middle of a single unsplit wire is not treated as a
three-way connection and can split the net. The generator
(`generator/the generator package/drawing/writer.py`) avoids this by routing nets as labelled
pin stubs; if you hand-edit, split the wire yourself when you add the
junction.

## Labels

```lisp
(label "VOUT"
  (at 111.76 95.25 0)
  (effects (font (size 1.27 1.27)) (justify left))
  (uuid "..."))

(global_label "VCC"
  (shape input)
  (at 111.76 111.76 0)
  (effects (font (size 1.27 1.27)) (justify left))
  (uuid "...")
  (property "Intersheetrefs" "${INTERSHEET_REFS}"
    (at 111.76 111.76 0)
    (effects (font (size 1.27 1.27)) (hide yes))))

(hierarchical_label "SIG"
  (shape output)
  (at 101.6 105.41 0)
  (effects (font (size 1.27 1.27)) (justify left))
  (uuid "..."))
```

- `label`: local net name, one sheet only.
- `global_label`: connects by name across all sheets; `shape` is
  `input`/`output`/`bidirectional`/`tri_state`/`passive`.
- `hierarchical_label`: connects to a **sheet pin on the parent sheet**. Do not
  put one on the root sheet: ERC reports
  `Hierarchical label... cannot be connected to non-existent parent sheet`.
- A label connects only at its `(at)` point: place it on a wire endpoint, on a
  wire body, or on a pin. Otherwise ERC reports `label_dangling`.
- Rotation 180 flips the text justification to the right.

Power symbols (`power:GND`, `power:+5V`,...) are ordinary symbol instances
whose hidden power-input pin names the net. They do not appear as components in
the netlist. Use them instead of plain labels for rails.

## Text, buses, sheets

```lisp
(text "5V LED indicator"
  (exclude_from_sim no)
  (at 80.01 78.74 0)
  (effects (font (size 1.27 1.27)) (justify left bottom))
  (uuid "..."))

(bus
  (pts (xy 101.6 101.6) (xy 111.76 101.6))
  (stroke (width 0) (type default))
  (uuid "..."))

(bus_entry
  (at 101.6 101.6)
  (size 2.54 2.54)
  (stroke (width 0) (type default))
  (uuid "..."))
```

Hierarchical sheet (file must exist):

```lisp
(sheet
  (at 81.28 66.04)
  (size 41.91 43.18)
  (exclude_from_sim no)
  (in_bom yes)
  (on_board yes)
  (dnp no)
  (stroke (width 0) (type solid))
  (fill (color 0 0 0 0.0000))
  (uuid "...")
  (property "Sheetname" "power"
    (at 81.28 65.2775 0)
    (effects (font (size 1.524 1.524)) (justify left bottom)))
  (property "Sheetfile" "power.kicad_sch"
    (at 81.28 109.8301 0)
    (effects (font (size 1.524 1.524)) (justify left top)))
  (instances
    (project "board"
      (path "/<root uuid>"
        (page "2")))))
```

The child `.kicad_sch` defines the matching `hierarchical_label` pins, and its
own `sheet_instances` page numbering is assigned by the parent. Sheet pins are
separate `(pin "NAME" (shape input) (at...) (uuid...))` nodes inside `sheet`;
generate those in the GUI when possible.

## Editing safely

There is no script helper for hand-editing sheets; in this repository
sheets are regenerated from specs rather than edited. If a generated sheet
must be touched by hand (rare), change one logical thing, re-run
`kicad-cli sch erc`, and then mirror the change back into the project spec
so the next regeneration keeps it.

When editing text directly:

1. Change one logical thing at a time.
2. Never copy a `(uuid...)`; generate a fresh UUID v4.
3. Re-run the generator (`the project build script <slug>`) and
   `kicad-cli sch erc`.
4. Re-export and look at the result.

## Version differences

| Feature | `20231120` header | `20250114` header |
| ------- | ----------------- | ----------------- |
| KiCad support | KiCad 8 and 9 read it | KiCad 9 only; KiCad 8 refuses |
| `generator` | `"eeschema"` | `"eeschema"` |
| `generator_version` | absent | `"9.0"` |
| `embedded_fonts` | can be present | present |
| `Description` property | optional | standard |
| `(hide yes)` | accepted | accepted |

Generated sheets in this repository use `20250114` with
`(generator "eeschema")` and `(generator_version "9.0")`; they require
KiCad 9 to open. If a sheet must ever open in KiCad 8, that is a manual
compatibility change (header to `20231120`, drop `generator_version`); the
writer does not emit that form. Never bump the stamp just because a newer
KiCad version is installed.
