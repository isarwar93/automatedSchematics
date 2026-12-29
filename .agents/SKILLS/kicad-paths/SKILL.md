---
name: "kicad-paths"
description: "KiCad KiCad 9 paths: symbol/footprint dirs, env vars (the symbol directory env var, the footprint directory env var, the 3D model directory env var...), config files, symbol-dir resolution order, symbol search. "
---

# KiCad paths and configuration

Default KiCad paths + env vars (KiCad KiCad 9, Linux). Full docs:

Condensed headless + symbol-dir resolution:
Rule:  Index:

## Local machine (verified KiCad KiCad 9)

- `kicad-cli` KiCad 9 at `kicad-cli`
- symbol libraries `installed symbol libraries` (`.kicad_sym`); 223 libs
- footprints `installed footprint libraries` (`.pretty`)
- no 3D models shipped; `the 3D model directory env var` points at empty
  `installed 3D model libraries`
- config `~/.config/kicad/9.0` (global library tables, per-tool settings,
  path storage/overrides).

## Headless symbol resolution

`the generator package.symbols.resolve.SymbolResolver` finds symbols + pins from
installed KiCad libraries. `kicad-cli` symbol path: set
`the symbol directory env var` or install `kicad-symbols`.
Symbol `lib_id` confirm via `the symbol search helper`
(`.agents/SKILLS/schematic-authoring/SKILL.md`).

```sh
the symbol search helper --search esp
the symbol search helper --search "Device:R"
the symbol search helper --lib Device --search R
the symbol search helper --list-libs
```

kicad-cli cannot find symbols => library path. `.agents/SKILLS/kicad-cli/SKILL.md`.

## Symbol namespaces

Real libraries first. Project-local custom symbols in project namespace
`<ProjectName>:<Symbol>`; no unembedded lib_id; project-namespace
`lib_symbol_issues` in ERC expected/benign (not in `sym-lib-table`).
`.agents/SKILLS/kicad-format/SKILL.md`,

---

# Default KiCad paths

Verified against KiCad KiCad 9 on this machine. Full reference:
 and  in the repository.

## Built-in path variables (KiCad 9)

| Variable | Value here |
| --- | --- |
| `the symbol directory env var` | `installed symbol libraries` |
| `the footprint directory env var` | `installed footprint libraries` |
| `the 3D model directory env var` | `installed 3D model libraries` (empty; install `kicad-packages3D`) |
| `the template directory env var` | `/usr/share/kicad/template` |
| `KICAD9_3RD_PARTY` | `~/.local/share/kicad/9.0/3rdparty` |
| `the user template directory env var` | `~/.local/share/kicad/9.0/template` |
| `the SPICE lib dir env var` | not defined by default |
| `the project directory env var` | current project directory (automatic, cannot be overridden) |

- Older-versioned variables (`KICAD8_*`, `KICAD7_*`) and the unversioned
  aliases (`KICAD_SYMBOL_DIR`, `KICAD_FOOTPRINT_DIR`) fall back to the current
  version's value.
- Values set in the GUI's Configure Paths dialog are stored in
  `~/.config/kicad/9.0/kicad_common.json` and are **not** visible to shell
  scripts. Real environment variables override everything and show read-only
  in that dialog.

## System directories

```
installed symbol libraries      # 223 *.kicad_sym libraries
installed footprint libraries   # the installed footprint libraries *.pretty libraries
/usr/share/kicad/template     # project/page templates
/usr/share/kicad/demos
/usr/share/kicad/scripting
```

## User directories

```
~/.config/kicad/9.0/          # settings, sym-lib-table, fp-lib-table, colors
~/.local/share/kicad/9.0/     # writable data: projects, 3rdparty, symbols, …
```

## Relevant to headless work

- `kicad-cli sch …` needs no library tables: `lib_symbols` are embedded in the
  `.kicad_sch`. Library paths matter only when *generating* sheets from
  libraries or running `kicad-cli sym export svg`.
- `generator/the generator package/symbols/resolve.py` resolves the symbol directory in this
  order: `the symbol directory env var` → `KICAD_SYMBOL_DIR` →
  `installed symbol libraries` → `~/.local/share/kicad/9.0/symbols`.
  On a default install only the `installed symbol libraries` fallback exists.
- Verify a library before hardcoding a `lib_id`:
  ```sh
  ls installed symbol libraries/Regulator_Linear.kicad_sym
  ```
- Redirect symbol resolution for a session:
  ```sh
  the symbol directory env var=/path/to/my/libs the project build script the project
  ```

---

# Default KiCad paths (Linux, KiCad 9)

The authoritative list of paths KiCad 9 uses, split into the three layers it
actually resolves:

1. [Path variables](#path-variables) (in-process substitutions like
   `${the symbol directory env var}`)
2. [System-wide directories](#system-wide-directories) (installed data)
3. [Per-user directories](#per-user-directories) (config and writable data)

Version note: KiCad defines one variable per major version
(`KICAD7_*`, `KICAD8_*`, `KICAD9_*`). KiCad automatically resolves an older
versioned variable to the current one, e.g. `${KICAD8_FOOTPRINT_DIR}` falls
back to the `the footprint directory env var` value unless the old variable is explicitly
defined. The unversioned aliases (`KICAD_SYMBOL_DIR`, `KICAD_FOOTPRINT_DIR`)
behave the same way and are what installed library tables use.

## Path variables

Defined internally by KiCad (Preferences → Configure Paths…). They can also be
set as real system environment variables, which override the stored values;
externally-set variables then show as read-only in the dialog.

| Variable | Meaning | Default value on this machine | Package that ships it |
| --- | --- | --- | --- |
| `the symbol directory env var` | Standard symbol libraries | `installed symbol libraries` | `kicad-symbols` |
| `the footprint directory env var` | Standard footprint libraries | `installed footprint libraries` | `kicad-footprints` |
| `the 3D model directory env var` | Standard 3D model libraries | `installed 3D model libraries` | none (empty) |
| `the template directory env var` | Standard project templates | `/usr/share/kicad/template` | `kicad-templates` |
| `KICAD9_3RD_PARTY` | Downloads from the Plugin and Content Manager (plugins, libs, color themes) | `~/.local/share/kicad/9.0/3rdparty` | created on first use |
| `the user template directory env var` | Personal project templates | `~/.local/share/kicad/9.0/template` | created on first use |
| `the SPICE lib dir env var` | Personal SPICE simulation model libraries | *not defined by default* |: |
| `the project directory env var` | Absolute path of the current project directory | set automatically per project |: |

Notes:

- `the project directory env var` is always defined internally and **cannot** be redefined in the
  dialog or from the shell. `${the project directory env var}/lib/foo.net` is the idiomatic way to
  reference project-local files.
- Paths set in the Configure Paths dialog are *internal* to KiCad; they are
  stored in `kicad_common.json`, not exported as real environment variables
  (see `kicad-config-files` below).
- Headless scripts (this repo's `generator/the generator package/symbols/resolve.py`,
  `the project build script`) only see the process environment, so the effective
  lookup order there is: `the symbol directory env var` → `KICAD_SYMBOL_DIR` →
  `installed symbol libraries` → `~/.local/share/kicad/9.0/symbols`.
  Setting `the symbol directory env var` in your shell overrides the fallback order.

## System-wide directories

Installed by the Debian/Ubuntu packages, read-only:

```
installed symbol libraries      # the installed libraries (*.kicad_sym): Device, Connector_*, Amplifier_Operational, …
installed footprint libraries   # the installed footprint libraries libraries (*.pretty): Resistor_SMD, Package_SO, Connector_*, …
/usr/share/kicad/template     # project + page-size templates (*.kicad_pro, *.kicad_wks)
/usr/share/kicad/demos        # shipped example projects
/usr/share/kicad/plugins
/usr/share/kicad/schemas
/usr/share/kicad/scripting
/usr/share/kicad/resources
```

`3dmodels` is **not** shipped by this package set. Footprints carrying 3D model
references (`${the 3D model directory env var}/…`) will show without a model in the 3D
viewer; install `kicad-packages3D` for them.

## Per-user directories

Two XDG roots, both versioned per KiCad release (`9.0`):

```
~/.config/kicad/9.0/          # configuration (see kicad-config-files.md)
~/.local/share/kicad/9.0/
├── 3dmodels
├── 3rdparty                  # = KICAD9_3RD_PARTY
├── footprints
├── plugins
├── projects                  # where new projects are suggested by default
├── scripting
├── symbols
└── template                  # = the user template directory env var
```

## Advanced environment variables

Not shown in Configure Paths and **not usable in path substitutions**; they
only redirect where KiCad itself looks for its own data. Changing them does not
move anything; copy files manually.

| Variable | Meaning |
| --- | --- |
| `KICAD_CONFIG_HOME` | Base path of KiCad configuration (`~/.config/kicad` by default); one subdirectory per minor version |
| `KICAD_DOCUMENTS_HOME` | Base path of user-modifiable documents: projects, templates, scripts, libraries (`~/.local/share/kicad` by default) |
| `KICAD_STOCK_DATA_HOME` | Base path of installer/package-manager-managed stock data (default libraries) |

## Quick recipes

```sh
# Where does this KiCad keep symbols? (shell equivalent)
kicad-cli sym export svg -s R -o /tmp/r-test installed symbol libraries/Device.kicad_sym

# Check a library exists before hardcoding a lib_id
ls installed symbol libraries/Regulator_Linear.kicad_sym

# Run with a custom symbol location
the symbol directory env var=/path/to/my/libs the project build script the project
```

---

# KiCad configuration files (`~/.config/kicad/9.0`)

Where KiCad 9 keeps its settings on Linux, what each file is for, and how path
variables interact with it. The variable list lives in
the `kicad-paths` section above, the system-wide package layout is
described there.

## Location

One directory per KiCad version, so releases can coexist:

| Platform | Path |
| --- | --- |
| Linux | `~/.config/kicad/9.0` |
| Windows | `%APPDATA%\kicad\9.0` |
| macOS | `/Users/<user>/Library/Preferences/kicad/9.0` |

A new install offers to import settings from a previous version; symbol and
footprint library tables are **not** imported automatically. Redirect the whole
root with `KICAD_CONFIG_HOME` (see `kicad-paths` advanced variables).

## File map (as installed on this machine)

| Path | Purpose |
| --- | --- |
| `kicad_common.json` | Settings shared by all tools. Holds the `environment` section where Configure Paths values are stored (`"environment": { "vars": null }` on a fresh install = no overrides) |
| `sym-lib-table` | Global symbol library table: `.kicad_sym` libraries available to every project. Entries point at `${the symbol directory env var}` (the installed libraries here) |
| `fp-lib-table` | Global footprint library table: `.pretty` libraries. Entries point at `${the footprint directory env var}` (155 bundled library families) |
| `design-block-lib-table` | Global design-block library table (reusable schematic fragments, KiCad 9) |
| `kicad.json` | Project-manager settings |
| `eeschema.json` | Schematic editor settings |
| `pcbnew.json` | PCB editor settings |
| `cvpcb.json` | Footprint-assignment tool settings |
| `symbol_editor.json` | Symbol editor settings |
| `fpedit.json` | Footprint editor settings |
| `pl_editor.json` | Page layout editor settings (created on first use) |
| `3d_viewer.json` | 3D viewer settings |
| `colors/` | Stored color themes |
| `*.hotkeys` | Optionally imported hotkey files |

## Project-level overrides

The same library tables can be overridden per project, by files **in the
project directory** next to `<project>.kicad_pro`:

```
<project>/sym-lib-table
<project>/fp-lib-table
<project>/design-block-lib-table
```

Project tables take priority and may use `$(the project directory env var)` to reference
project-local libraries:

```lisp
(sym_lib_table
  (version 7)
  (lib (name "the project")(type "KiCad")(uri "${the project directory env var}/libs/the project.kicad_sym")(options "")(descr "Project-local modules"))
)
```

## How path variables interact with config

1. KiCad internally defines `KICAD9_*` defaults per platform (Linux:
   `/usr/share/kicad/…` for system data, `~/.local/share/kicad/9.0/…` for
   user data).
2. Values edited in **Preferences → Configure Paths…** are written into
   `kicad_common.json` under `environment.vars` and are internal to KiCad;
   they do not appear as process environment variables.
3. Real system environment variables with the same name override both the
   defaults and stored values, and then appear read-only in the dialog.
4. Older-versioned variables (`KICAD8_SYMBOL_DIR`, …) resolve to the current
   version's value unless explicitly defined.

Practical consequence for this repo: scripts run outside KiCad only ever see
(3). `generator/the generator package/symbols/resolve.py` therefore checks `the symbol directory env var` /
`KICAD_SYMBOL_DIR` in the process environment first, then falls back to
`installed symbol libraries` and `~/.local/share/kicad/9.0/symbols`.

## Headless relevance

`kicad-cli` does **not** read the library tables for schematic work: generated
`.kicad_sch` files embed every used symbol in their `lib_symbols` section, so
ERC/netlist/SVG work with no tables and no `the symbol directory env var`. Library paths
only matter when:

- generating sheets from library symbols (`the generator package`, run via
  `the project build script`),
- running `kicad-cli sym export svg …` against a `.kicad_sym` file.

## Do not edit by hand

`kicad_common.json` and per-tool `*.json` are machine-managed (KiCad rewrites
them wholesale, losing comments/formatting on save). Edit through the
Preferences dialogs, or delete a file to force regeneration. The library
tables (`sym-lib-table`, `fp-lib-table`) are hand-editable S-expressions.

---

# Docs

Reference documentation for this repository and the KiCad tooling it depends
on. Verified against KiCad KiCad 9 on Linux (Debian packages `kicad`,
`kicad-libraries`, `kicad-symbols`, `kicad-footprints`, `kicad-templates`).

| Doc | Contents |
| --- | --- |
| `kicad-paths` (above) | Default KiCad paths: path variables, system-wide directories, per-user directories, advanced environment variables |
| `kicad-config-files` (below) | Configuration files in `~/.config/kicad/9.0`: global library tables, per-tool settings, how paths are stored and overridden |

## Where else to look

- Agent starting point: `.agents/AGENTS.md`
  - `.agents/SKILLS/`: individual agent skills (index in `.agents/AGENTS.md`)
  - : condensed paths reference for headless work
  - : tested `kicad-cli` command reference
  - : `.kicad_sch` S-expression templates
- Agent rules:  (`repo-integration`; `00-index` load order appended)
- Spec examples: `the project specs`

## Related tools on this machine

- `kicad-cli KiCad 9` at `kicad-cli`
- 223 symbol libraries in `installed symbol libraries` (`.kicad_sym`)
- the installed footprint libraries footprint libraries in `installed footprint libraries` (`.pretty`)
- No `3dmodels` shipped by this package set (`the 3D model directory env var` points at
  `installed 3D model libraries`, which is empty)

## Sources

- KiCad 9.0 official documentation, "Paths configuration" and advanced
  environment variables: https://docs.kicad.org/9.0/en/kicad/kicad.html
