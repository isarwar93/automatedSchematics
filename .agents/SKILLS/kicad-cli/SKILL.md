---
name: "kicad-cli"
description: "Tested kicad-cli 9.0.8 reference for schematics: ERC, netlist, SVG/PDF export, version, paths. Prefer installed CLI --help over docs; this repo prefers scripts/refresh_py_to_sch.py."
---

# kicad-cli (schematic)

Verified against `kicad-cli 9.0.8`. Full cheat sheet:
 Run `kicad-cli <cmd> --help` after upgrade;
option names change between majors. If an option differs, trust
installed CLI `--help`.

## Inputs

```sh
kicad-cli --version      # or kicad-cli version
kicad-cli sch --help
```

`sch` commands take the `.kicad_sch` path directly. A `.kicad_pro` is
not required for ERC, netlist, BOM, plotting. Relative paths resolve
from current directory.

## ERC

```sh
kicad-cli sch erc -o output/<slug>/<slug>.erc.rpt <slug>.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch erc --severity-error --severity-warning -o output/<slug>/<slug>.erc.rpt output/<slug>/<slug>.kicad_sch
kicad-cli sch erc --help
```

Do not suppress ERC; explain each violation.
`.agents/SKILLS/exports-validation/SKILL.md`.

## Netlist

```sh
kicad-cli sch export netlist -o output/<slug>/<slug>.net <slug>.kicad_sch
kicad-cli sch export netlist --format kicadxml -o output/netlist.xml <slug>.kicad_sch
```

## SVG

```sh
kicad-cli sch export svg -o OUTDIR INPUT.kicad_sch
```

`-o` output DIRECTORY (created). Filename derived from schematic. Options:
`--pages 1,3`, `-t/--theme`, `-b/--black-and-white`,
`-e/--exclude-drawing-sheet` (no border/grid/title; use for diagrams),
`-n/--no-background-color`, `--default-font`, `--drawing-sheet`,
`-D/--define-var K=V`. Naming: single `<stem>.svg`; hierarchical
`<stem>.svg` + `<stem>-<sheetname>.svg`. `kicad-cli sch export svg --help`.
SVG filename for multi-sheet is `<project>-<sheetname>.svg`.

## PDF + render PNG

```sh
kicad-cli sch export pdf -o output/<slug>/<slug>.pdf <slug>.kicad_sch
pdftocairo -png -r 150 -singlefile output/<slug>/<slug>.pdf output/<slug>/<slug>
```

Rendering to PNG and looking is not optional. `.agents/SKILLS/exports-validation/SKILL.md`.

## Troubleshooting

```sh
kicad-cli version
kicad-cli sch erc --help
kicad-cli sch export svg --help
kicad-cli sch export netlist --format kicadxml -o output/netlist.xml <slug>.kicad_sch
kicad-cli sch upgrade <slug>.kicad_sch   # only after a backup
```

- `Failed to load schematic`: bare custom paper `(paper <w> <h>)`; parser
  wants type first `(paper "User" <w> <h>)`; or malformed node/bad
  version stamp; keep `(version 20250114) (generator "eeschema")
  (generator_version "9.0")`; regenerate. `.agents/SKILLS/kicad-format/SKILL.md`.
- `kicad-cli` cannot find symbols: library path; set `KICAD9_SYMBOL_DIR`
  or install `kicad-symbols`. `.agents/SKILLS/kicad-paths/SKILL.md`.
- SVG border/title block: add `--exclude-drawing-sheet`.
- ERC `pin_not_connected` / `label_dangling` / `power_pin_not_driven`:
  `.agents/SKILLS/kicad-geometry/SKILL.md` symptom table.

## Repo preference

In this repo prefer `python3 scripts/refresh_py_to_sch.py <slug> --export`
(or `<slug>` alone). Output `output/<slug>/`; exports kept with output;
`output/` ignored. `.agents/SKILLS/exports-validation/SKILL.md`.

---

# kicad-cli cheat sheet (schematic)

Verified against `kicad-cli 9.0.8`. Run `kicad-cli <cmd> --help` after an upgrade;
option names change between majors.

## Version and inputs

```sh
kicad-cli --version
kicad-cli sch --help
```

`sch` commands take the `.kicad_sch` path directly. A `.kicad_pro` is not
required for ERC, netlist, BOM, or plotting. Relative paths resolve from the
current directory.

## SVG

```sh
kicad-cli sch export svg -o OUTDIR INPUT.kicad_sch
```

`-o/--output` is a **directory** (created when missing). The file name is derived
from the schematic, not from `-o`.

| Option | Effect |
| ------ | ------ |
| `-o, --output DIR` | output directory |
| `--pages 1,3` | only these page numbers (1-based); default all |
| `-t, --theme NAME` | colour theme, e.g. `"KiCad Classic"`, `"KiCad Default"` |
| `-b, --black-and-white` | monochrome |
| `-e, --exclude-drawing-sheet` | no border, grid references, or title block |
| `-n, --no-background-color` | transparent background instead of the theme colour |
| `--default-font NAME` | override the font, e.g. `"Inter"` |
| `--drawing-sheet FILE` | custom worksheet (`.kicad_wks`) |
| `-D, --define-var K=V` | override a project variable; repeatable |

Output naming:

- single sheet: `<schematic-stem>.svg`
- hierarchical project: `<schematic-stem>.svg` for the root and
  `<schematic-stem>-<sheetname>.svg` for each child sheet
- `--pages` filters which files are produced; names do not change

Examples:

```sh
# documentation diagram: transparent, no page furniture
kicad-cli sch export svg --exclude-drawing-sheet --no-background-color \
  -o output/svg hardware/board.kicad_sch

# print version
kicad-cli sch export svg -b --pages 1 -o output/svg hardware/board.kicad_sch

# a specific sheet only
kicad-cli sch export svg --pages 2 -o output/svg hardware/board.kicad_sch
```

## PDF

```sh
kicad-cli sch export pdf -o OUT.pdf INPUT.kicad_sch
```

`-o/--output` is a **file**. If omitted, the PDF is written next to the input.

Options: `--pages`, `-t/--theme`, `-b/--black-and-white`,
`-e/--exclude-drawing-sheet`, `-n/--no-background-color`, `--default-font`,
`--drawing-sheet`, `-D`, plus:

| Option | Effect |
| ------ | ------ |
| `--exclude-pdf-property-popups` | no hover popups for fields |
| `--exclude-pdf-hierarchical-links` | no clickable sheet links |
| `--exclude-pdf-metadata` | no title/author PDF metadata |

```sh
kicad-cli sch export pdf \
  --exclude-pdf-property-popups --exclude-pdf-hierarchical-links \
  -o output/board.pdf hardware/board.kicad_sch
```

## PNG

KiCad has no PNG plotter. Rasterize the PDF:

```sh
# first page only, 300 dpi
pdftocairo -png -r 300 -singlefile output/board.pdf output/board

# every page: board-1.png, board-2.png,...
pdftocairo -png -r 300 output/board.pdf output/board
```

Other tools, if installed:

```sh
rsvg-convert -w 2400 output/svg/board.svg -o output/board.png
inkscape output/svg/board.svg --export-type=png --export-filename=output/board.png
magick -density 300 output/svg/board.svg output/board.png
```

PDF → SVG (vector, e.g. for a tool that cannot read `kicad-cli` output):

```sh
pdftocairo -svg output/board.pdf output/board.svg
```

## ERC

```sh
kicad-cli sch erc -o output/erc.rpt INPUT.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations \
  -o output/erc.rpt INPUT.kicad_sch
kicad-cli sch erc --format json -o output/erc.json INPUT.kicad_sch
```

| Option | Effect |
| ------ | ------ |
| `-o FILE` | report path |
| `--format report\|json` | output format (default `report`) |
| `--units in\|mm\|mils` | coordinate units in the report |
| `--severity-all` | errors, warnings, exclusions |
| `--severity-error`, `--severity-warning`, `--severity-exclusions` | select severities (combinable) |
| `--exit-code-violations` | non-zero exit when violations exist |

Exit code is `0` even with violations unless `--exit-code-violations` is given.
Use it in CI.

## Netlist

```sh
kicad-cli sch export netlist -o output/board.net INPUT.kicad_sch
kicad-cli sch export netlist --format spice -o output/board.cir INPUT.kicad_sch
```

Formats: `kicadsexpr` (default), `kicadxml`, `cadstar`, `orcadpcb2`, `spice`,
`spicemodel`, `pads`, `allegro`.

Inspect nets without a parser:

```sh
sed -n '/^(nets/,$p' output/board.net
```

## BOM

```sh
kicad-cli sch export bom -o output/bom.csv INPUT.kicad_sch
kicad-cli sch export bom -o output/bom.csv INPUT.kicad_sch \
  --fields "Reference,Value,Footprint,\${QUANTITY},\${DNP}" \
  --labels "Refs,Value,Footprint,Qty,DNP" \
  --group-by "Value,Footprint" --exclude-dnp
```

Useful flags: `--preset`, `--format-preset`, `--fields`, `--labels`,
`--group-by`, `--sort-field`, `--sort-asc`, `--filter`, `--exclude-dnp`,
`--include-excluded-from-bom`, delimiters. `${QUANTITY}` and `${DNP}` are
substitutions, not column names.

Legacy XML BOM (KiCad 5/6 scripts):

```sh
kicad-cli sch export python-bom -o output/bom.xml INPUT.kicad_sch
```

## Symbol (library) SVG

```sh
kicad-cli sym export svg -s LM358 -o output/symbols \
  /usr/share/kicad/symbols/Amplifier_Operational.kicad_sym

# whole library
kicad-cli sym export svg -o output/symbols \
  /usr/share/kicad/symbols/Device.kicad_sym
```

Options: `-s/--symbol NAME`, `-t/--theme`, `--black-and-white`,
`--include-hidden-pins`, `--include-hidden-fields`, `-o DIR`.

## Batch export

`kicad-cli` has no "export everything" command for schematics. Loop in shell or
use a jobset for PCB fabrication outputs. For docs:

```sh
for sch in hardware/*.kicad_sch; do
  kicad-cli sch export svg -o output/svg "$sch"
done
```

## Exit codes

| Code | Meaning |
| ---- | ------- |
| `0` | success (ERC may still contain violations without `--exit-code-violations`) |
| `3` | failed to load the schematic (syntax, version, or missing symbols) |
| `127` | command not found |

When `kicad-cli` prints `Failed to load schematic` with no detail,
regenerate the file (`python3 scripts/refresh_py_to_sch.py <slug>`) and check the
newest log under `~/.local/share/kicad/9.0/` if it exists.
