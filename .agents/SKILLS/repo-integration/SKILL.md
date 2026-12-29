---
name: "repo-integration"
description: "Repo layout + conventions for the generator package: strict workspace boundary, thin CLI scripts, the generator package package, projects/, scripts/test_scripts/tests/, output/, generated source of truth, no YAML/JSON specs, no fabrication, writing style, git discipline."
---

# Repository integration

Canonical detail: `.agents/AGENTS.md`. Sibling skills:
`.agents/SKILLS/kicad-schematics/SKILL.md` (KiCad workflow + definition
of done), `.agents/SKILLS/schematic-authoring/SKILL.md` (spec format),
`.agents/SKILLS/exports-validation/SKILL.md` (exports + checks),
`.agents/SKILLS/reverse-pass/SKILL.md` (reverse pass),
`.agents/SKILLS/kicad-format/SKILL.md`,
`.agents/SKILLS/kicad-cli/SKILL.md`. Generator design + roadmap:
 Human readmes: root `README.md`,
`generator/README.md`, `projects/README.md`, `scripts/README.md`.

## Strict workspace boundary

Never edit, create, delete, or change anything outside this workspace
repository.

- All edits, file creations, deletions, and builds happen inside the
  repository root only.
- Do not touch files in `~/`, `/etc/`, `/usr/`, `/opt/`, mounted drives,
  network locations, or any other path outside the repo.
- Do not install system packages, run `apt`, `pip install` outside a
  venv, or modify global environment outside the repo.
- Do not commit, push, pull, or upload to remotes unless explicitly
  asked.
- If a task requires writing outside the repo (docs repos, hardware
  repo, PCBs, orders), stop and ask the user first.

## Layout

```text
<repository root>/.agents/             # agent folder (AGENTS.md + SKILLS/)
    AGENTS.md          # starting point for agents
    SKILLS/            # self-contained agent skills, one folder per skill
  generator/           # the generator package package (core/, symbols/, drawing/,
                       # export/ + api.py, cli.py, reverse.py)
  scripts/             # thin CLIs (see below)
  projects/            # pure-Python circuit specs, one per slug
  scripts/test_scripts/tests/           # unittest suite
  output/              # generated schematics/ERC/netlist/SVG; runtime; gitignored
```

`.agents/` has no separate `rules/`, `references/`, or `docs/` folders;
that material is folded into the matching `.agents/SKILLS/`. `output/` is gitignored.

Human readmes (`README.md`, `generator/README.md`, `projects/README.md`,
`scripts/README.md`) are tracked and point to each other.
`.agents/AGENTS.md` is the agent starting point.

## Scripts are thin

`scripts/*` are thin CLI entry points only: argument parsing, path
resolution, file writing. All workload (spec loading, generation,
parsing, reconstruction, rendering) lives in `generator/the generator package`.

- `the project build script`: python -> schematic (forward pass).
- `the project reverse script`: schematic -> python (reverse pass); a
  reverse tool never reimplements generator logic in a script; it calls
  `the generator package.reverse.rebuild_project`. `.agents/SKILLS/reverse-pass/SKILL.md`.
- `the test runner`: unittest runner, all or selected tests.
- `the symbol search helper`: `lib_id` lookup in installed KiCad symbol libraries.

`python3 the test runner` runs the suite. `scripts/README.md`
documents every flag.

## Spec in, sheet out

Generation is Python-only. A project spec in `the project spec`
builds a `Design` with the `the generator package` API (`from the generator package import
Design, Component, connect, custom_symbol, pin`; `the generator package` put on
`sys.path`, no install). `the project build script` loads it and
writes a native, editable KiCad `.kicad_sch` to
`output/<slug>/<slug>.kicad_sch`, plus a `.kicad_pro` (one KiCad project
per output folder, so a `.kicad_pcb` can join). With `--export` the
script also runs `kicad-cli` ERC, netlist, and SVG checks.

The generated `.kicad_sch` is the single source of truth; SVG, PDF,
netlist are generated artifacts. There is no file-based spec format;
never add YAML or JSON specs. Hierarchical child sheets are written as
their own `.kicad_sch` next to the root. `.agents/SKILLS/schematic-authoring/SKILL.md`.

Project slugs map to their source repositories (for example
`the project` maps to the `kitchenAnalyzer` hardware repo). A new
project needs its own slug, its own symbol namespace, and its own
CONFIRMED/UNKNOWN list for hardware facts from outside. The folder
convention: entry `<slug>.py`, helpers/child sheets alongside, project
folder on `sys.path`, only entry executed. `projects/README.md`.

## Source of truth, no fabrication

Generated `.kicad_sch` single source of truth; artifacts never replace
it; never hand-edit generated output. Never fabricate hardware
connections, component values, pin assignments, power requirements, or
electrical characteristics to make a diagram look complete.

- Unknown supporting part (e.g. a pull-up or series resistor not in the
  source repo): keep the direct connection and mark it `UNKNOWN`; mark
  symbol value `STATUS LED (CONNECTION TBD)` / `1S LiPo (POWER PATH
  VERIFY)`, and put an explicit `UNKNOWN` line on the sheet as text.
- Pin map unavailable: ask. Do not guess pins.
- Mark uncertainty in symbol values; keep title revision `DRAFT-n`.
- Confirm verified facts against generated netlist/net labels, not
  memory. `.agents/SKILLS/kicad-schematics/SKILL.md`,
  `.agents/SKILLS/kicad-geometry/SKILL.md`.

the project details are documented once, in
`projects/the project/readme.md` (+ `documentation` skill): source
`https://github.com/isarwar93/kitchenAnalyzer`; ESP32 the board + the remaining parts +
the remaining parts + the remaining parts + the remaining parts I2C LCD; `the child project` sub-sheet; nine boundary
nets; `the project symbol namespace`; CONFIRMED pin map + UNKNOWN/VERIFY. Custom
symbol namespace follows slug. `.agents/SKILLS/schematic-authoring/SKILL.md`.
`projects/the project/readme.md`.

## Writing style (generated sheet text + captions + frontmatter)

- No em dash anywhere, including diagram labels, captions, comments, and
  YAML frontmatter. `label: value`, a comma, or a second short sentence.
- Short sentences, one idea each, roughly 20 words or fewer; technical,
  clear, honest tone, no exaggerated language.
- Keep `UNKNOWN`/`VERIFY` markers consistent between generated sheet
  text and surrounding prose.
- Circuit schematics come from KiCad exports only; never redraw a
  circuit by hand in another medium.
- Skill frontmatter `name` + `description` quoted; no `## Source` lines.

## Git discipline

`git status --short` and `git diff --check` before and after editing.
Summarize files changed, electrical changes, assumptions made, ERC
results, and unverified items. No commit, push, or order without
explicit user approval. `output/` is gitignored.
`.agents/SKILLS/exports-validation/SKILL.md`.
