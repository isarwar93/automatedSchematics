# kicadgen

The schematic generator package, `generator/kicadgen`. Project specs do
`from kicadgen import ...`; `scripts/refresh_py_to_sch.py` puts
`generator/` on `sys.path` for the run, so no installation is needed.
`__version__` is `0.2.0`.

kicadgen converts a pure-Python circuit specification into a native,
editable `.kicad_sch`, then optionally validates it with `kicad-cli`.
Generation is Python-only: a spec builds a `Design` and calls
`Design.generate()`, which lands in `cli.py`'s `generate_circuit()`.

## Package layout

```
kicadgen/
├── core/           # circuit model + S-expression primitives
│   ├── model.py    # circuit model: components, pins, nets (connectivity only)
│   └── sexpr.py    # S-expression parser/serializer shared by all modules
├── symbols/        # symbol handling
│   ├── resolve.py  # resolves symbols + pins from installed KiCad libraries
│   └── custom.py   # synthesizes project custom symbols from the spec
├── drawing/        # placement, routing, file output
│   ├── layout.py   # placement (functional-block columns) + routing (stubs + labels)
│   └── writer.py   # native .kicad_sch writer + .kicad_pro project file
├── export/
│   └── validate.py # spec checks, ERC / netlist / SVG via kicad-cli
├── api.py          # spec-facing API (Design, Component, connect, ...)
├── cli.py          # pipeline driver: generate_circuit() ties the pipeline together
└── reverse.py      # reverse pass: rebuild Python specs from a generated .kicad_sch
```

## Pipeline

One folder per context under the package:

```
spec (core/model.py | api.py)
     -> symbols (symbols/resolve.py, symbols/custom.py)
     -> drawing (drawing/layout.py)
     -> writer  (drawing/writer.py)
     -> checks  (export/validate.py)
driven by cli.py's generate_circuit, exposed via api.py
```

## One design decision that matters

Separate electrical connectivity from schematic layout. First decide
*which pins must connect* (the net model); then decide *where symbols
and wires appear on the page* (the layout engine). Everything downstream
stays testable: the net model and the netlist agree because the writer
never invents a connection the model does not have.

`api.py` is the spec-facing layer on top. Public names re-exported from
`kicadgen`: `Design`, `Component`, `PinHandle`, `connect`, `pin`,
`custom_symbol`, `Circuit`, `Connection`, `Net`, `ModelComponent`. A
`Design` holds components plus nets and sub-sheets; `Design.generate()`
returns the generator exit-code convention: 0 = written clean, 1 =
invalid spec, 2 = written but ERC violations found. The thin scripts in
`scripts/` drive it from the command line; `refresh_py_to_sch.py` exits
0 when every project is written clean, 1 on a spec/tooling error or
(with `--export`) any ERC violations, and `refresh_sch_to_py.py` exits
0 on success, 1 on error. See [`scripts/README.md`](../scripts/README.md).

How to write a project spec — components, pins, nets, custom symbols,
placement, sheet annotations, block frames, hierarchical sheets — is
documented in [`projects/README.md`](../projects/README.md).

## Output

`Design.generate(output)` writes `<name>.kicad_sch` with fresh UUIDs
(no preservation of prior UUIDs) and writes a `.kicad_pro` project file
next to it, marking the output folder as one KiCad project so a PCB
layout (`.kicad_pcb`) can join. Hierarchical sub-sheets are written as
their own `.kicad_sch` files beside the root. With `export=True`
(`--export`), kicad-cli then runs ERC, netlist export, and SVG
rendering; artifacts stay in the project's `output/<slug>/` folder.

## KiCad project layout

```
KICAD PROJECT
(.kicad_pro)
      |
  +---+-----------+
  |           |
  v           v
SCHEMATIC     PCB
(.kicad_sch)  (.kicad_pcb)
  |             |
  v             v
SYMBOL        FOOTPRINT
  |             |
  v             v
PINS          PADS
  |             |
  v             v
NETS          TRACKS
  |             |
  +-----+-------+
        |
        v
  PHYSICAL CIRCUIT
```

## Reverse pass

`reverse.py` reads a generated schematic back and reconstructs an
equivalent `Design` spec: symbol instances, net labels + wire stubs,
custom symbols, dashed block frames, and hierarchical sheet boxes each
map back to a forward API call. `kicadgen.reverse` exposes
`parse_schematic`, `build_spec`, `render_module`, `rebuild_project`
(children rebuilt first, sibling designs imported), plus backup storage
(`store_backup`, `prune_backups`, `BACKUP_KEEP = 3`). The exact recovery
rules and documented fidelity losses are in `reverse.py`'s module
docstring. The CLI wrapper is `scripts/refresh_sch_to_py.py`. Notably,
hand-written comments/docstrings, original statement order (net order
is preserved), original block names, and explicit `at=(x, y)` overrides
(`position_type` included) do not survive the round trip; rebuilt blocks
are renumbered
`block1, block2, ...`; spec-level `power_in`/`power_out` sheet pins come
back as KiCad `input`/`output`; UUIDs are regenerated.

## Prototype scope

Nets are routed as labelled pin stubs. Multi-unit symbols place as one
instance per unit (rendered "U5A"/"U5B"). Hierarchical sheets carry
their child design and shared nets by name.

Wire-level routing for two-pin nets and updating existing schematics
(UUID preservation) are the next stages.
