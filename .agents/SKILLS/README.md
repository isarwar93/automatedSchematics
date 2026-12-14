# Skills

One folder per skill. Each skill is `<name>/SKILL.md` with valid YAML
frontmatter (`name`, `description`, both quoted). Start at
`.agents/AGENTS.md`.

Skills are self-contained: repo conventions, rules, tested `kicad-cli`
references, `.kicad_sch` format templates, KiCad paths/config, source of
truth, no fabrication, writing style, and git discipline live in the
matching skill. There are no separate `.agents/rules`, `.agents/references`,
or `.agents/docs` folders, and no  No em dash. No
source-appendix lines.

## kicad-schematics

Master KiCad schematic skill: non-negotiables, repo workflow, definition
of done, common failures, KiCad operating discipline, source of truth,
validation philosophy. `kicad-schematics/SKILL.md`.

## schematic-authoring

Write a `projects/<slug>/<slug>.py` spec: components, pins, nets, custom
symbols, placement, sheet annotations, block frames, hierarchical sheets,
folder convention, generated-sheet facts, writing style.
`schematic-authoring/SKILL.md`.

## layout-engine

Coordinate ownership, 1.27 mm grid, blocks/columns/bands, multi-unit,
frames, `mark_blocks`/`block_boxes`, `at=`, routing, SVG audit.
`layout-engine/SKILL.md`.

## exports-validation

kicad-cli ERC/netlist/SVG/PDF pipeline, connectivity, SVG readback,
visual + electrical review, definition of done, git discipline.
`exports-validation/SKILL.md`.

## kicad-cli

Tested kicad-cli 9.0.8 reference: ERC, netlist, SVG, PDF, render,
troubleshooting. `kicad-cli/SKILL.md`.

## kicad-geometry

1.27 mm grid, pin transform table, junction/embedding rules, `PWR_FLAG`,
no-connect, symptom-to-fix table. `kicad-geometry/SKILL.md`.

## kicad-format

`.kicad_sch` S-expression format: header stamps, `lib_symbols`, paper,
UUIDs, sheets, unit naming, don't-hand-author. `kicad-format/SKILL.md`.

## kicad-paths

KiCad 9.0.8 paths, env vars, config, symbol-dir resolution, symbol
search, namespaces. `kicad-paths/SKILL.md`.

## reverse-pass

`refresh_sch_to_py.py`, `kicadgen.reverse`, backups, reconstruction,
round-trip verification, fidelity losses. `reverse-pass/SKILL.md`.

## repo-integration

Repo layout, strict workspace boundary, thin CLIs, spec-in/sheet-out,
source of truth, no fabrication, no YAML/JSON, writing style, git
discipline. `repo-integration/SKILL.md`.

## documentation

Documentation conventions: human-readable small paragraphs, no em dash,
no source-appendix lines lines, no repetitive skills, self-contained skills, `.agents`
/ `.agents/SKILLS` structure, readme rules, valid quoted YAML. Thin.
`documentation/SKILL.md`.

## Cross-references

- Starting point: `.agents/AGENTS.md`.
- Human readmes: `README.md`, `generator/README.md`, `projects/README.md`, `scripts/README.md`.
- Generator design is in `generator/README.md`; future upgrades in root `README.md`.
