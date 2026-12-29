---
name: "kicad-cli"
description: "Tested kicad-cli reference for schematics: ERC, netlist, SVG/PDF export, version, paths. Prefer installed CLI --help over docs."
---

# kicad-cli (schematic)

Run `kicad-cli <cmd> --help` after an upgrade; option names change between majors. If an option differs, trust the installed CLI `--help`.

## Version and inputs

```sh
kicad-cli --version
kicad-cli sch --help
```

`sch` commands take the `.kicad_sch` path directly. A `.kicad_pro` is not required for ERC, netlist, BOM, or plotting. Relative paths resolve from the current directory.

## ERC

```sh
kicad-cli sch erc -o output/erc.rpt INPUT.kicad_sch
kicad-cli sch erc --severity-all --exit-code-violations -o output/erc.rpt INPUT.kicad_sch
kicad-cli sch erc --format json -o output/erc.json INPUT.kicad_sch
```

| Option | Effect |
| ------ | ------ |
| `-o FILE` | report path |
| `--format report\|json` | output format (default `report`) |
| `--severity-all` | errors, warnings, exclusions |
| `--severity-error`, `--severity-warning`, `--severity-exclusions` | select severities (combinable) |
| `--exit-code-violations` | non-zero exit when violations exist |

Exit code is `0` even with violations unless `--exit-code-violations` is given. Use it in CI. Do not suppress ERC; explain each violation.

## SVG

```sh
kicad-cli sch export svg -o OUTDIR INPUT.kicad_sch
```

`-o/--output` is a **directory** (created when missing). The file name is derived from the schematic, not from `-o`.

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
- hierarchical project: `<schematic-stem>.svg` for the root and `<schematic-stem>-<sheetname>.svg` for each child sheet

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

kicad-cli sch export pdf -o OUTPUT.pdf INPUT.kicad_sch

-o/--output is a **file**. If omitted, the PDF is written next to the input.

Options: --pages, -t/--theme, -b/--black-and-white, -e/--exclude-drawing-sheet, -n/--no-background-color, --default-font, --drawing-sheet, -D. Plus:

| Option | Effect |
| ------ | ------ |
| --exclude-pdf-property-popups | no hover popups for fields |
| --exclude-pdf-hierarchical-links | no clickable sheet links |
| --exclude-pdf-metadata | no title/author PDF metadata |

Render PNG from PDF:

pdftocairo -png -r 300 output/board.pdf output/board

## Netlist

kicad-cli sch export netlist -o output/board.net INPUT.kicad_sch
kicad-cli sch export netlist --format spice -o output/board.cir INPUT.kicad_sch

Formats available: kicadsexpr (default), kicadxml, cadstar, orcadpcb2, spice, spicemodel, pads, allegro.

Inspect the netlist with your editor or a sed command to view the nets section.

## BOM

kicad-cli sch export bom -o output/bom.csv INPUT.kicad_sch

Useful flags: --preset, --format-preset, --fields, --labels, --group-by, --sort-field, --sort-asc, --filter, --exclude-dnp, --include-excluded-from-bom.

Legacy XML BOM: kicad-cli sch export python-bom -o output/bom.xml INPUT.kicad_sch

## Symbol (library) SVG

kicad-cli sym export svg -s SYMBOL_NAME -o output/symbols /usr/share/kicad/symbols/LIBRARY_NAME.kicad_sym

## Batch export

Loop over schematics in a shell script: for each sch in hardware/*.kicad_sch; do kicad-cli sch export svg -o output/svg "$sch"; done

## Exit codes

Exit code 0 means success (ERC may still have violations unless --exit-code-violations is given). Exit code 3 means failed to load the schematic. If kicad-cli prints Failed to load schematic, regenerate the file.

## Troubleshooting

If kicad-cli cannot find symbols, set KICAD9_SYMBOL_DIR environment variable or install kicad-symbols package.
