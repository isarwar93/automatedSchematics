---
name: "AGENTS"
description: "Starting point for agents in automatedSchematics. Read first. Points to self-contained skills in.agents/SKILLS, human readmes. KiCad schematic generator (kicadgen)."
---

# AGENTS.md - starting point for agents

Read this first. **kicadgen** is a Python-based KiCad schematic
generator. Convention: spec in, sheet out. A pure-Python project spec
`projects/<slug>/<slug>.py` builds a `kicadgen` `Design`;
`scripts/refresh_py_to_sch.py` writes a native editable `.kicad_sch`
(+ `.kicad_pro`) to `output/<slug>/`, optionally checked with kicad-cli
ERC/netlist/SVG. `scripts/refresh_sch_to_py.py` reverses schematic ->
python. Tested against KiCad 9.0.8.

Everything you need is in **`.agents/SKILLS/`**: self-contained,
single-topic skills. Pick the matching one; no separate rules,
references, or docs folders.

## Skills

See `.agents/SKILLS/README.md`.

- `kicad-schematics/SKILL.md` - master KiCad schematic skill; KiCad
  operating discipline; **definition of done**; common failures.
- `schematic-authoring/SKILL.md` - write a `projects/<slug>/<slug>.py`
  spec; components, pins, nets, custom symbols, placement, sheet
  annotations, block frames, hierarchical sheets.
- `layout-engine/SKILL.md` - placement, blocks, frames, overrides,
  routing, geometry verification.
- `exports-validation/SKILL.md` - kicad-cli ERC/netlist/SVG/PDF,
  connectivity, visual review, definition of done.
- `kicad-cli/SKILL.md` - tested kicad-cli reference + troubleshooting.
- `kicad-geometry/SKILL.md` - 1.27 mm grid, pin transform, symptom table.
- `kicad-format/SKILL.md` - `.kicad_sch` S-expression format.
- `kicad-paths/SKILL.md` - KiCad paths, env vars, config, symbol search.
- `reverse-pass/SKILL.md` - `refresh_sch_to_py.py`, `kicadgen.reverse`,
  backups, fidelity.
- `documentation/SKILL.md` - documentation conventions + accumulated
  house style; no em dash, no source-appendix lines, no repetitive skills.
- `repo-integration/SKILL.md` - repo layout, thin CLIs, source of truth,
  no fabrication, writing style, git discipline, **strict workspace
  boundary**.

## Where things live

- `.agents/AGENTS.md` - this starting point.
- `.agents/SKILLS/` - skills.
- `generator/kicadgen/` - generator package; see `generator/README.md`.
- `projects/` - project specs; see `projects/README.md`.
- `scripts/` - thin CLIs; see `scripts/README.md`.
- `tests/` - unittest suite. `output/` - generated; gitignored.
- root `README.md` - repo overview + links.

## Core rules (full detail in the named skill)

- **Strict workspace boundary.** Never touch anything outside this repo;
  no system installs; no commit/push/upload unless explicitly asked; stop
  + ask to write outside. `repo-integration`.
- **Source of truth + no fabrication.** Generated `.kicad_sch` is source
  of truth; artifacts not; never invent connections, values, pins, power,
  electrical data; unknown -> `UNKNOWN`/`VERIFY`, `DRAFT-n`; pin map
  unknown -> ask; verify against netlist. `repo-integration`,
  `kicad-schematics`.
- **Generated, not hand-authored.** Spec -> generate -> validate ->
  inspect. No YAML/JSON specs. `schematic-authoring`.
- **1.27 mm grid, exact pins, PWR_FLAG, `lib_symbols`.** `kicad-geometry`.
- **Scripts thin; workload in `generator/kicadgen`.** `repo-integration`.
- **Writing style.** No em dash; short sentences; `label: value`.
  `repo-integration`.
- **Git discipline.** `git status` + `git diff --check`; summarize; no
  commit/push/order without approval. `repo-integration`,
  `exports-validation`.

## Typical workflow

```bash
python3 scripts/refresh_py_to_sch.py <slug> --export   # python -> schematic + kicad-cli
python3 scripts/refresh_sch_to_py.py <slug>            # schematic -> python (reverse, backups)
python3 scripts/run_tests.py                           # test suite
```

Definition of done + non-negotiables: `kicad-schematics`.
