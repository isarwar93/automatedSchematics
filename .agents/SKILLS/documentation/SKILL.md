---
name: "documentation"
description: "Documentation conventions learned in this repo: human-readable small paragraphs, no em dash, no Source lines, no repetitive skills, self-contained skills, .agents/SKILLS structure, clean readmes."
---

# Documentation

Thin. Keep docs small, honest, human-readable; no repetition.

## Style

- **Small paragraphs**, one idea each, ~20 words. **No em dash anywhere**
  (labels, captions, comments, frontmatter, readmes, skills). `label: value`,
  comma, or a second short sentence.
- Human-readable; short; plain. No exaggeration. No source-appendix lines. No
  `## Source`. No scrub noise (stray `.agents/SKILLS`, `()`, dangling `,`/`;`).

## Readmes

- Keep root readme **small**; push detail to linked readmes.
- Separate readmes per area: root `README.md`, `generator/README.md`,
  `projects/README.md`, `scripts/README.md`. Root = intro + quick start +
  repo layout + read-further links; `generator` = package; `projects` =
  spec format.
- **Readmes can reference `.agents`.** No separate build-plan file.
- No future-upgrades section. Point to `generator/README.md` prototype
  scope where relevant.

## `.agents`

- `.agents` (agent folder).
- `.agents/AGENTS.md` = starting point for agents.
- `.agents/SKILLS/` = skills; **no** `rules/`, `references/`, `docs/`,
  separate build-plan file; source material folded into matching skills; no separate
  `00-index`.
- `.agents` clean; no junk; 0 broken links; no old agent-folder references.

## Skills

- One folder per skill: `.agents/SKILLS/<name>/SKILL.md`.
- Valid **YAML frontmatter**: `name` + `description`, **both quoted**;
  quote any value containing `:`. Closing `---`. No em dash. No source-appendix.
- **Self-contained**: pull in needed rules/references/docs info; don't point to removed `.agents/rules`, `.agents/references`, `.agents/docs`.
- **No repetitive skills**: merge duplicates; keep the one that makes most
  sense; remove the other; single canonical home + cross-links. Slim
  `AGENTS.md` to starting-point index; `kicad-schematics` = schematic
  skill.
- `.agents/SKILLS/README.md` index. `.agents/AGENTS.md`.

## Cross-links

Repo readmes link to each other; readmes can reference `.agents`. Skills link sibling
`.agents/SKILLS/<name>/SKILL.md`, not removed sources. Validate YAML +
markdown links.

## What we learned (this repo)

- kicadgen `.kicad_sch` source of truth; no hand-authored sheets; no
  YAML/JSON specs; thin CLIs; no fabrication; `UNKNOWN`/`VERIFY`.
  (Detail in `kicad-schematics`, `schematic-authoring`, `repo-integration`; not here.)

- **Every project** documents itself in **one `readme.md`** inside `projects/<slug>/`; don't create separate per-file `.md`s and don't put too much info project related in python files.
