---
name: "AGENTS"
description: "Starting point for agents in automatedSchematics. Read first. Points to self-contained skills in .agents/SKILLS, human readmes. KiCad schematic generator (the generator package)."
---

# AGENTS.md - starting point for agents

Read this first. **the generator package** is a Python-based KiCad schematic
generator. Convention: spec in, sheet out. A pure-Python project spec
`projects/<slug>/<slug>.py` builds a `the generator package` `Design`;
`scripts/refresh_py_to_sch.py` writes a native editable `.kicad_sch`
(+ `.kicad_pro`) to `output/<slug>/`, optionally checked with kicad-cli
ERC/netlist/SVG. `scripts/refresh_sch_to_py.py` reverses schematic ->
python. Tested against KiCad 9.0.8.

Everything you need is in **`.agents/SKILLS/`**: self-contained,
single-topic skills. Pick the matching one; no separate rules,
references, or docs folders.

## Skills

One folder per skill. Each skill is `<name>/SKILL.md` with valid YAML
frontmatter (`name`, `description`, both quoted).

Skills are self-contained: repo conventions, rules, tested `kicad-cli`
references, `.kicad_sch` format templates, KiCad paths/config, source of
truth, no fabrication, writing style, and git discipline live in the
matching skill. There are no separate `.agents/rules`,
`.agents/references`, or `.agents/docs` folders. No em dash. No
source-appendix lines.

- `kicad-schematics/SKILL.md` - master KiCad schematic skill:
  non-negotiables, repo workflow, definition of done, common failures,
  KiCad operating discipline, source of truth, validation philosophy.
- `schematic-authoring/SKILL.md` - write a `projects/<slug>/<slug>.py`
  spec: components, pins, nets, custom symbols, placement, sheet
  annotations, block frames, hierarchical sheets, folder convention,
  generated-sheet facts, writing style.
- `layout-engine/SKILL.md` - coordinate ownership, 1.27 mm grid,
  blocks/columns/bands, multi-unit, frames, `mark_blocks`/`block_boxes`,
  `at=`, routing, SVG audit.
- `exports-validation/SKILL.md` - kicad-cli ERC/netlist/SVG/PDF pipeline,
  connectivity, SVG readback, visual + electrical review, definition of
  done, git discipline.
- `kicad-cli/SKILL.md` - tested kicad-cli 9.0.8 reference: ERC, netlist,
  SVG, PDF, render, troubleshooting.
- `kicad-geometry/SKILL.md` - 1.27 mm grid, pin transform table,
  junction/embedding rules, `PWR_FLAG`, no-connect, symptom-to-fix table.
- `kicad-format/SKILL.md` - `.kicad_sch` S-expression format: header
  stamps, `lib_symbols`, paper, UUIDs, sheets, unit naming,
  don't-hand-author.
- `kicad-paths/SKILL.md` - KiCad 9.0.8 paths, env vars, config,
  symbol-dir resolution, symbol search, namespaces.
- `reverse-pass/SKILL.md` - `refresh_sch_to_py.py`, `the generator package.reverse`,
  backups, reconstruction, round-trip verification, fidelity losses.
- `documentation/SKILL.md` - documentation conventions: human-readable
  small paragraphs, no em dash, no source-appendix lines, no repetitive
  skills, self-contained skills, `.agents` / `.agents/SKILLS` structure,
  readme rules, valid quoted YAML. Thin.
- `repo-integration/SKILL.md` - repo layout, strict workspace boundary,
  thin CLIs, spec-in/sheet-out, source of truth, no fabrication, no
  YAML/JSON, writing style, git discipline.

## Where things live

- `.agents/AGENTS.md` - this starting point.
- `.agents/SKILLS/` - skills.
- `generator/the generator package/` - generator package; see `generator/README.md`.
- `projects/` - project specs; see `projects/README.md`.
- `scripts/` - thin CLIs; see `scripts/README.md`.
- `scripts/test_scripts/` - reusable test helper scripts, categorized in
  subfolders (`kicad_checks/`, `svg_audit/`, more as needed). For test
  purposes, all Python helper scripts live here.
- `scripts/test_scripts/tests/` - unittest suite. `output/` - generated; gitignored.
- root `README.md` - repo overview + links.

## Test helper script rules

- All Python scripts written for test purposes go in
  `scripts/test_scripts/`, organized into categorized subfolders
  (e.g. `kicad_checks/`, `svg_audit/`).
- Scripts must be reusable and general; no project-specific content.
- No script file greater than 400 lines; split into modules when longer.
- Every script file carries its purpose and an example runner command
  in its module docstring.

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
- **Scripts thin; workload in `generator/the generator package`.** `repo-integration`.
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

## Cross-references

- Starting point: `.agents/AGENTS.md`.
- Human readmes: `README.md`, `generator/README.md`, `projects/README.md`,
  `scripts/README.md`.
- Generator design is in `generator/README.md`; future upgrades in root
  `README.md`.

Definition of done + non-negotiables: `kicad-schematics`.
