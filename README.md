# kicadgen

Python-based KiCad schematic generator.

Describe a circuit as a small pure-Python file and kicadgen writes a
native, editable KiCad `.kicad_sch` — plus a `.kicad_pro` project file —
that opens as-is in KiCad (tested against KiCad 9.0.8). Every project
lives in `projects/<slug>/` with its entry spec `projects/<slug>/<slug>.py`.

## Quick start

```bash
# python -> schematic, then kicad-cli ERC / netlist / SVG
python3 scripts/refresh_py_to_sch.py kitchen_analyzer --export

# every project in projects/
python3 scripts/refresh_py_to_sch.py

# schematic -> python: rebuild specs from output/<slug>/, backing up what it overwrites
python3 scripts/refresh_sch_to_py.py kitchen_analyzer

# test suite
python3 scripts/run_tests.py
```

Output lands in `output/<slug>/`. Full CLI options for every script are
in [`scripts/README.md`](scripts/README.md).

## Repo layout

```
generator/   the kicadgen package (see generator/README.md)
projects/    one folder per project (see projects/README.md)
scripts/     helper scripts (see scripts/README.md)
scripts/test_scripts/tests/  unittest suite
```

## Read further

- [`generator/README.md`](generator/README.md) — the `kicadgen` package:
  pipeline, package layout, output conventions, prototype scope.
- [`projects/README.md`](projects/README.md) — how to write a project
  spec: components, pins, nets, custom symbols, placement, sheet
  annotations, block frames, hierarchical sheets.
- [`scripts/README.md`](scripts/README.md) — helper scripts: forward
  pass, reverse pass, tests, symbol-library search.
- [`.agents/AGENTS.md`](.agents/AGENTS.md) — agent starting point;
  self-contained skills in [`.agents/SKILLS/`](.agents/SKILLS).
# automatedSchematics
Python-based KiCad schematic generator. 

The generator works both ways: schematics can be converted into Python-based code, and Python-based code can be converted into schematics.
