---
name: "reverse-pass"
description: "Reverse pass refresh_sch_to_py.py: rebuild the generator package Python specs from a generated.kicad_sch hierarchy. Recovery rules, backups, documented fidelity losses, round-trip check. the generator package.reverse."
---

# Reverse pass: schematic -> Python spec

`the project reverse script` reads a generated schematic hierarchy and
rebuilds the project's Python specs from it. Companion of forward
`the project build script`. Thin CLI; logic in
`generator/the generator package/reverse.py`. Full convention `projects/README.md`;
script options `scripts/README.md`; rule
Also  (multi-unit merge, override
loss).

```bash
the project reverse script <slug>                         # -> projects/<slug>/*.py
the project reverse script --list                         # list generated schematics
the project reverse script the project --project-dir /tmp/scratch
the project reverse script --sch output/the project/the project.kicad_sch
the project reverse script the project --backup-dir /tmp/backups
```

- Reads `output/<slug>/<slug>.kicad_sch` + every sub-sheet beside it;
  slug, file name, or path. `--sch FILE`. `--project-dir`.
- Children rebuilt first; sibling designs imported by entry module.
- the generator package.reverse: `parse_schematic`, `build_spec`, `render_module`,
  `rebuild_project`, `store_backup`, `prune_backups`, `BACKUP_KEEP=3`.
- Exit codes: 0 = specs written, 1 = error. `.agents/SKILLS/kicad-cli/SKILL.md`.

## Backups

Every overwritten `.py` backed up first to `output/<slug>/backups/` as
`<name>-<timestamp>.py.bak`; last 3 kept; older pruned; `--backup-dir`
moves folder.  (back up first).

## Reconstruction (see reverse.py module docstring)

- symbol instance -> `Component(ref, symbol, at, rot, unit, Value,
  Footprint)`. Multi-unit shared Reference merges back to one Component;
  first instance rotation/origin kept; engine re-places.
- unknown lib id (no installed library) re-declared `custom_symbol(...)`
  + `pin(...)` decoded from embedded `lib_symbols`.
- net labels + wire stubs -> `connect(...)`; stubs sharing label form
  net; sheet-box stubs join through box; auto `N$<n>` nets -> nameless
  `connect()`, re-numbered identically by forward pass (net order
  preserved).
- dashed-frame rectangles -> `mark_blocks({...})`; heading recovered;
  block keys NOT text -> renumbered `block1, block2,...`.
- `(sheet...)` -> `add_sheet(title, filename, child, pins=[(name,
  direction),...])`; every child rebuilt + imported. `power_in`/
  `power_out` stored as KiCad `input`/`output`. `.agents/SKILLS/schematic-authoring/SKILL.md`.
- `at=` overrides NOT recovered; rebuilt re-derives positions from block
  flow. `.agents/SKILLS/layout-engine/SKILL.md`.

## Round-trip verification

Verified on `the project`: reverse then forward reproduces identical
wire / symbol / label profiles, the same ERC report, and an exactly equal
netlist; a round-trip correctness check for the generator itself.

## Documented fidelity losses

Hand-written comments/docstrings; original statement order (net order
preserved); original block names; `power_in`/`power_out` -> `input`/
`output`; per-unit rotation/origin of merged multi-unit part; explicit
`at=(x,y)`. Rewritten specs compile + generate again. Round-trip
correctness check for the generator itself; useful after editing
schematics in KiCad.

No YAML/JSON specs; generated `.kicad_sch` source of truth; artifacts
not hand-edited. `.agents/SKILLS/repo-integration/SKILL.md`.
