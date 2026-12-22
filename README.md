# steer-opencell-data

Reference data for the OpenCell platform. Contains the local SQLite reference database (`database.db`), the source scripts used to build it, and a CLI tool for migrating records to an AWS backend.

This package provides the **development-mode backend** for `from_database()` in [steer-opencell-design](https://github.com/stanford-developers/steer-opencell-design) and [steer-core](https://github.com/stanford-developers/steer-core): when `OPENCELL_ENV=development` (the default), objects are loaded from the bundled SQLite database with no network calls.

## Install

The database file is stored with [Git LFS](https://git-lfs.com/), so make sure Git LFS is installed before cloning:

```bash
git lfs install
git clone https://github.com/stanford-developers/steer-opencell-data.git
cd steer-opencell-data
pip install -e .
```

Or install directly with pip (also requires Git LFS):

```bash
pip install git+https://github.com/stanford-developers/steer-opencell-data.git
```

## Usage

With the package installed, development mode works out of the box:

```python
import steer_opencell_design as ocd

cathode = ocd.CathodeMaterial.from_database("LFP")
```

The `DataManager` can also be used directly:

```python
from steer_opencell_data.DataManager import DataManager

db = DataManager()
print(db.get_table_names())
```

## Repository Layout

| Path | Contents |
| --- | --- |
| `steer_opencell_data/database.db` | SQLite reference database (Git LFS) |
| `steer_opencell_data/DataManager.py` | SQLite-backed DataManager |
| `steer_opencell_data/cli/` | AWS migration CLI |
| `default_materials/` | Scripts that build the material tables |
| `cell_references/` | Scripts that build generic reference cell designs, the solid-state one included (see [Solid-state cells](#solid-state-cells)) |
| `cell_teardowns/` | Scripts that build teardown-based cell models; each defines the cell's `METADATA` (see [Teardown metadata](#teardown-metadata)) |
| `production_processes/` | Scripts that build the manufacturing `processes`, `machines` and `factories` tables (see [Manufacturing data](#manufacturing-data)) |
| `local_data/` | Source half-cell curves and material property CSVs |
| `solid_state_cells/` | Earlier solid-state scripts built on the liquid APIs (not in `database.db`) |

## Rebuilding the Database

The database is rebuilt by running the scripts in `default_materials/`, `cell_references/`, `cell_teardowns/` and `production_processes/`. These scripts require additional packages, available via the `build` extra plus a separate install of `steer-opencell-design` (kept out of the hard dependencies to avoid a circular requirement):

```bash
pip install -e ".[build]"
pip install steer-opencell-design
```

`production_processes/processes.py` and `production_processes/factories.py` also need `steer-opencell-production` 1.2.x. It is private, so it is not in the `build` extra (pip would look a listed name up on PyPI, where anyone could publish one): install its release wheel first, for example from `gh release download v1.2.0 --repo stanford-developers/steer-opencell-production`. Each script refuses another engine series.

Each script is a Jupyter-style (`# %%`) script that drops and recreates its table, so run them deliberately — they modify `database.db` in place.

`default_materials/cathode_materials.py` and `anode_materials.py` need `steer-opencell-design` 1.10.0 or later, for the expansion coefficients and the materials made charged (0.1.19), and refuse an older engine before dropping their table.

### Stored cells must be settled

The engine keeps an anode at least as wide as its cathode, and a separator at least as wide as the electrode it covers, but it applies these rules only when the layup recomputes. A cell saved against them is changed by its first edit, even one that sets a value it already has, so an unedited design's mass or energy moves for no visible reason (OpenCell bug 4).

`tests/test_no_op_edits.py` sets each stored cell's cathode and then its anode again and requires the mass and energy to stay the same. It needs `steer-opencell-design`; CI installs the release the cells were saved with.

In 0.1.11 six cells were corrected:
- **TESLA 4680:** the cathode coating was set to 69.5 mm (Ank et al. 2023, Fig. 8; it was stored as 75 mm, wider than the anode's 73 mm), and the separators to 73 mm. 0.1.12 completes it (below).
- **Four reference cells** (LFP and NFM111 Cylindrical Tabless, LFP and NFPP Flat Wound Prismatic): separators are now 128 mm, the anode's coating; they were 127 mm.
- **NMC811 Cylindrical Tabbed Cell:** separators are now 130 mm, the electrodes' width; they were 127 mm.

In 0.1.12 the TESLA 4680 follows the paper's Fig. 8 throughout. The engine's `coated_width` includes the insulation strip (the active band is `coated_width - insulation_width`), so:
- **Cathode:** 71.5 mm coated with a 2 mm edge (69.5 mm active); 0.1.11's 69.5 mm with a 3 mm edge left 66.5 mm active.
- **Anode:** 74.5 mm coated with a 1.5 mm edge (73 mm active). The anode's edge is a primer in the paper; it is modelled with the same insulation material.
- **Separators:** 74.5 mm, the anode's coated band (the paper measures 71 mm).
- **NMC811:** an irreversible specific capacity scaling of -1.91 %, which brings the cell to the paper's 82.75 Wh (232.5 Wh/kg x 355.9 g).
- **Result:** 346.4 g, 82.75 Wh and 22.63 Ah.

### Teardowns from the literature

0.1.13 adds three teardowns built from published papers. Each script cites its source table or figure for every input:
- **VW ID.3** (`cell_teardowns/VW_ID3.py`): Günter and Wassiliadis (2022), J. Electrochem. Soc. 169 030515. The automotive pouch cell: a punched stack of 18 NMC cathodes and 19 graphite anodes, 79.9 Ah and 295.4 Wh measured.
- **LG M50** (`cell_teardowns/LG_M50.py`): Chen et al. (2020), J. Electrochem. Soc. 167 080534, and O'Regan et al. (2022), Electrochim. Acta 425 140700. A tabbed 21700, NMC811 | graphite-SiOx, 5 Ah and 18.2 Wh.
- **Molicel P45B** (`cell_teardowns/Molicel_P45B.py`): Dickinson et al. (2026), J. Electrochem. Soc. 173 190507. A tabbed high-power 21700, NCA | graphite-SiOx, 4.5 Ah.

How they are built:
- **Measured values:** geometry, loadings and densities are the papers', and the coated areas match the papers'.
- **Calibration:** each cathode material's irreversible specific capacity scaling (`CATHODE_SCALING_PERCENTAGE`) is set so the cell gives the paper's energy (the ID.3, the M50) or its rated capacity (the P45B, whose paper gives no energy).
- **Stand-ins for materials not in the database:**
  - NMC622 for the ID.3's NMC 65/20/15;
  - SiOx as silicon scaled to 1400 mAh/g.
- **The P45B's NCA** is the database's `NCA` (see [Material metadata](#material-metadata)): since 0.1.15 the measured half-cell curve of the NCA in Panasonic's NCR18650B, scaled 15.27 % to the P45B's rated capacity (15.15 % in 0.1.15, before engine 1.8.1). 0.1.14 used an equilibrium curve from that paper's open-circuit potential, and 0.1.13 used NMC811.
- **The NCA's first coulombic efficiency** (87 %, since 0.1.18) is left out of the P45B, which keeps the measured curve and its 0.1.16 numbers. With it, the cell's discharge would end at its cathode, and the paper's anode cannot hold the first charge of a 4.5 Ah discharge: the cell gives at most 4.48 Ah, at an N/P ratio of 1.00.
- **The P45B's terminal connectors** (since 0.1.15) fill the space between the folded tabs and the lid and base, so the tabs meet them in the side view; they are almost massless.
- **Assumptions:** anything a paper does not report, such as electrode recipes or the separator material, is assumed and marked so in the script.
- **Winding direction:** the engine winds a tabbed foil from x = 0 at the core, so positions a paper measures from the outer end are mirrored.

## Material metadata

Since 0.1.14 a material table may carry a `metadata` column (`cathode_materials` since
0.1.14, `anode_materials` since 0.1.17): JSON text saying where a material's data come from
(description, manufacturer, year, source type, citation, notes and links), or `NULL`. The
build script fills it from its `MATERIAL_METADATA` dict,
`steer_opencell_data/material_metadata.py` holds the rules, `tests/test_material_metadata.py`
checks the stored column against the script, and `migrate_record` uploads it as the item's
`metadata` map, which OpenCell's Materials Database shows. To change only the metadata of a
material already uploaded (an empty column removes it from the item):

```bash
python -m steer_opencell_data.cli.migrate_record --table cathode_materials --name NCA --update-columns metadata
```

The first material with metadata is **NCA** (`default_materials/cathode_materials.py`). Since
0.1.15 it is the NCA of Panasonic's NCR18650B: a C/40 half-cell charge and discharge measured
at the Hawai'i Natural Energy Institute on electrodes harvested from a fresh cell (Dubarry,
Zenodo doi:10.5281/zenodo.60232, CC0; Devie and Dubarry, Batteries 2, 28, 2016). 200.6 mAh/g
on charge and 199.3 mAh/g on discharge between 3.0 V and 4.35 V, with about 40 mV of
hysteresis; 4.74 g/cm³. `local_data/active_materials/cathode/NCA_from_Dubarry.py` writes
`NCA.csv` from the published archive and documents each step. (0.1.14's NCA was an
equilibrium curve from Dickinson et al. (2026)'s open-circuit potential.) The electrodes come
from a formed cell and were conditioned before the measurement, so since 0.1.18 the NCA
carries a typical first coulombic efficiency, 87.0 % (Kang et al. 2008, *J. Mater. Sci.* 43,
4701), which lengthens its first charge to 229.1 mAh/g (see [Cited reference
materials](#cited-reference-materials-0117)).

When a cell charges a material below its measured cutoff, the engine cuts both branches of
its curve at that voltage and shifts the discharge to meet the charge there (steer-core's
`truncate_and_shift_segments`). For a curve with hysteresis and a small first-cycle loss, like
this NCA's, that shift made the discharge give back more than the charge put in: in 0.1.15
(engine 1.8.0) the P45B's cathode read 221.5 mAh/g charged and 227.1 discharged at its solved
cutoff, 4.252 V. Since engine 1.8.1 such a discharge ends where the charge began and starts
where it ended, dropping from the cutoff onto its own branch, so the alignment no longer makes a
material report more discharge than charge capacity (a positive reversible-capacity scaling
still can). 0.1.16 re-saves the three cells this changed with engine 1.8.1:
- **Molicel P45B:** re-scaled to 15.27 % so it keeps its rated 4.5 Ah, at 16.36 Wh (16.44 before).
- **NFPP Flat Wound Prismatic Cell:** 61.72 Ah and 172.3 Wh (63.12 Ah and 176.3 Wh before).
- **Vendor G7 NFPP:** 7.20 Ah and 20.41 Wh (7.32 Ah and 20.82 Wh before).

`tests/test_material_metadata.py` records the behaviour.

### Cited reference materials (0.1.17)

0.1.17 adds eleven materials, each from a published measurement under an open licence and
each with its citation in its metadata. A script beside each CSV in
`local_data/active_materials/` writes the CSV from the downloaded source, checks the source
file's checksum (the repository's published MD5, else a recorded SHA-256), and documents each
step; run it with `python -I <script> <source>`. Logged readings are thinned
(Ramer-Douglas-Peucker) to those that keep each curve within 0.01 mAh/g or 0.1 mV of every
reading. The other rows of the two tables are kept byte for byte; the anode rows that predate
the column had no metadata until 0.1.19 (below).

| Material | Source | Curve | First coulombic efficiency (0.1.18) | Script |
|---|---|---|---|---|
| LNMO | Schmitt et al. 2026, *Sci. Data* 13, 1793; Zenodo 10.5281/zenodo.21677554 | Johnson Matthey LNMO, quasi-OCV after formation, 3.0-4.9 V, 25 °C (about C/20) | 91.5 %, consistent with its source's 1 Ah cell (91.03 % first cycle) | `cathode/LNMO_from_HYDRA0.py` |
| NMC111, NMC532 | Flores et al. (SINTEF) 2026, Zenodo 10.5281/zenodo.20086298 | Commercial electrode sheets, first cycle at C/50 with 8 h rests, 3.0-4.3 V | The curve's own | `cathode/NMC_from_SINTEF.py` |
| LCO | Qian et al. 2018, *Nat. Commun.* 9, 4918, source data | Reagent-grade LiCoO2, third cycle at 27.4 mA/g, 3.0-4.6 V | 92.34 %, measured: its source's first cycle (Fig. 4a) | `cathode/LCO_from_Qian2018.py` |
| LMFP | McDaniel et al. 2025, *J. Electrochem. Soc.* 172, 120522, Fig. 3a | Commercial LiMn0.6Fe0.4PO4, second cycle at C/10, 2.5-4.4 V, 30 °C (digitized) | 96.05 %, stated: its source's text on Fig. 3a ("96%") | `cathode/LMFP_from_McDaniel2025.py` |
| LMO | Liu et al. 2019, *Nat. Commun.* 10, 4721, Supplementary Fig. 2a | LiMn2O4 at 0.1C, 3.4-4.3 V (digitized) | The curve's own | `cathode/LMO_from_Liu2019.py` |
| Graphite (Vianode) | Schmitt et al. 2026 (as LNMO) | Quasi-OCP at C/50 after formation, 0.01-1.5 V, 25 °C | 92.5 %, consistent with its source's 1 Ah cell (as LNMO) | `anode/Graphite_from_HYDRA0.py` |
| SiGr 500 / SiGr 940 (IntelLiGent) | Flores et al. (SINTEF) 2026 | Two Si-graphite batches, first cycle at C/50 with 8 h rests, 0.01-1.0 V | The curve's own | `anode/SiGr_from_SINTEF.py` |
| TNO | Son et al. 2025, *J. Mater. Chem. A* 13, 9878; Apollo 10.17863/CAM.116030 | Lab-made TiNb2O7, C/20 formation cycle, 0.1-2.5 V; cells use it down to 0.1 V (a formulation's cut-off can stop it at up to 1.1 V) | The curve's own | `anode/TNO_from_Son2025.py` |
| Nb₁₈W₁₆O₉₃ | Griffith et al. 2018, *Nature* 559, 556; Apollo 10.17863/CAM.25332 | Lab-made, C/5, 1.0-3.0 V | 96.3 %, estimated from its source's first lithiation | `anode/NbW_from_Griffith2018.py` |

Each description says whether the curve carries a fresh electrode's first-cycle loss: the
engine reads the difference between a curve's two branches as that loss. LNMO, Graphite
(Vianode), LCO, LMFP and Nb₁₈W₁₆O₉₃ were measured after it, as was the NCA (above), so since
0.1.18 each carries a first coulombic efficiency from a cited source instead (the table's
fourth column). This is steer-opencell-design 1.9.0's `first_coulombic_efficiency`: at any
voltage cut-off it lengthens the first charge to the reversible capacity divided by it, keeping
the discharge. Each value is a named constant beside its material in the build script
(`<MATERIAL>_FIRST_COULOMBIC_EFFICIENCY`). Each material's notes give the value's source, its
basis (the source's own measurement, a value stated there, an estimate from its data,
consistency with its source's full cell, or a typical value from another paper) and its main
caveat. LNMO's and the graphite's are set consistent with the HYDRA project's own 1 Ah cell
(91.03 % in its first cycle, which bounds them at about 91-92 % and 92.5 % or more; the split
between the electrodes is a judgment). Typical values from, or derived from, other papers would
lose more than that cell measured: 90.3 % (stated by Zhang et al. 2024) and 90.5 % (derived
here from the first-cycle loss and the lithiation capacity Geserer et al. 2026 report). Five
older materials also look measured after formation: Prussian White, NFM111 (Vendor A), Li₂S,
NVP and NFPP. They have no source for a first-cycle loss, so they keep their measured curves.

An engine older than 1.9.0 (1.8.1, say) loads these six rows and keeps the efficiency dormant in
the object, through recomputes, formulations and `serialize()`. It shows the stored curve, with
the efficiency applied, until the material's first recompute (any edit, or putting it in a
formulation), and uses the measured curve after that. 1.9.0 applies the dormant value again at
the material's next recompute, so a design saved by an app on engine 1.8.1 can shift on its
first edit under 1.9.0.

Each material's notes also give its caveats, its density and its cost and where they come
from: some densities are the source's, others crystallographic; several costs are assumed
equal to a similar material's (NMC622, LFP, Synthetic Graphite, SiGr (Vendor A)), LMO's is
Argonne's modelled production cost, and the rest are estimates. The two digitized curves carry
about +-0.5 mAh/g and +-5 mV (LMFP's more where its branches cross).

### Expansion on charge, and materials made charged (0.1.19)

Every active material carries an expansion coefficient, which steer-opencell-design 1.10.0's
`cell.at_state_of_charge()` uses to resize the electrodes: how much bigger the material is
charged than discharged, as a percentage of its as-made volume. The values, what kind of
number each is, why and their sources are in `default_materials/expansion_coefficients.py`;
the build scripts set them and store the rest as `justifications` in each material's
metadata (`steer_opencell_data/material_metadata.py`), which OpenCell's Material Database
shows beside the value. Nothing else in the 33 older rows changed.

- **Measured on coated electrodes** where such a measurement was found (NMC811, NMC622,
  NMC111, NCA, LCO, LNMO, Prussian White, the graphites). A coating often moves less than its
  crystals: NMC811's shrink by 5.1 %, its coatings end between 0.2 % thicker and 2.6 % thinner.
- **From the crystal** otherwise, times the share of the full conversion the material's curve
  reaches.
- **Estimated** for the silicon-graphites (a mixture of the two), NMC532 (between its
  neighbours), the hard carbons, and NFM111 and the P2/O3 oxide, whose sources disagree on the
  sign or are for a similar material.

Three new materials are made charged, for cells whose anode brings the lithium or sodium:

| Material | Capacity | Density | Cost |
| --- | --- | --- | --- |
| Sulfur | 1750 mAh/g, the half-cell behind Li₂S per gram of sulfur (5 % above theory, as measured) | 2.07 g/cm³ | $0.10/kg |
| Lithium (foil) | 3861 mAh/g at 0 V | 0.534 g/cm³ | $100/kg, for the ingot |
| Sodium (foil) | 1166 mAh/g at 0 V | 0.968 g/cm³ | $3/kg, not a foil's |

An engine older than 1.10.0 loads these rows but knows neither property: it changes no
electrode's size, and takes sulfur for a cathode that holds lithium.

## Solid-state cells

`cell_references/nmc811_pouch_anode_free_sulfide.py` builds the **NMC811 Anode-Free Sulfide
Pouch Cell**: a composite NMC811 | Li6PS5Cl cathode, a Li6PS5Cl separator coated on the
cathode, an anode-free copper collector with an Ag-C interlayer, and no liquid electrolyte.
It needs `steer-opencell-design` 1.7.0 or later, as do the two tables its materials come from:

| Table | Script | Holds |
| --- | --- | --- |
| `solid_electrolyte_materials` | `default_materials/solid_electrolyte_materials.py` | `SolidElectrolyte`s (Li6PS5Cl, 1.8 g/cm³, $50/kg; LLZO, 5.1 g/cm³, $50/kg, since 0.1.10) |
| `interlayer_materials` | `default_materials/interlayer_materials.py` | `InterlayerMaterial`s (silver) |

An engine older than 1.7.0 cannot read these rows (`MissingClassError`): an app on an older
engine lists the cell, since listings read metadata only, but cannot open it.

`cell_references/nmc811_cylindrical_si_composite_sulfide.py` (0.1.9) builds the **NMC811
Si-Composite Sulfide Cylindrical Cell**: a wound 4680 (46 x 80 mm) with tabless collectors,
the same composite NMC811 | Li6PS5Cl cathode (75 / 22 / 2 / 1), a composite silicon |
Li6PS5Cl anode (Si 60 / Li6PS5Cl 30 / VGCF 7 / SBR 3, 10 % porous, sized to an N/P ratio of
1.1), two freestanding 30 µm Li6PS5Cl separator sheets, and no liquid electrolyte.

`cell_references/nmc811_pouch_anode_free_llzo.py` (0.1.10) builds the **NMC811 Anode-Free
LLZO Pouch Cell**, steer-opencell-ssb-framework's D3 archetype (the architecture of
`solid_state_cells/QSE_5B.py`):
- **Cathode:** NMC811 97 / PVDF 1.5 / Super P 1.5 at 3.4 g/cm³ (26 % porous), with a liquid
  catholyte in its pores (no overfill).
- **Separator:** a dense, freestanding 20 µm LLZO separator, 1 mm beyond the anode.
- **Anode:** a bare copper collector, no interlayer.

Liquid in the cathode and a solid separator make it the one `hybrid` reference. It has the
anode-free sulfide pouch's footprint and NMC811 areal loading, so its 707 Wh match, and it
reaches 387 Wh/kg at $46.95.

## The electrolyte_system column

Since 0.1.9 the cell tables (`cell_references`, `teardowns`) have an `electrolyte_system`
column: what conducts ions in the cell, `liquid`, `solid`, `hybrid` (both) or `none`, the
engine's `cell.electrolyte_system` (1.7.0+). It is a listing column (`migrate_record`'s
`CELL_METADATA_COLUMNS`, and the data API's), so the app's Cell Loader can filter by it
without loading the cells. Every cell script stores it. To fill it on rows stored before
it existed, and then on the items already in production:

```bash
python -m steer_opencell_data.cli.backfill_electrolyte_system --dry-run   # then without
python -m steer_opencell_data.cli.migrate_record --table cell_references --name all \
    --update-columns electrolyte_system --dry-run                           # then --yes
```

`--update-columns` sets just those columns on the live items (one UpdateItem each): no cell
object is uploaded, and the data API must already return the column.

## Teardown metadata

Each teardown script defines a `METADATA` dict and an optional `SLUG` at the top:

```python
METADATA = {
    "description": None,          # free text (line breaks kept)
    "manufacturer": "Tesla",
    "model": "4680",
    "year": None,                 # release year, an int
    "source_type": "literature",  # in_house_teardown | literature | partner | vendor_datasheet | other
    "performed_by": "Ank et al., Technical University of Munich",
    "teardown_date": "Published December 2023",
    "citation": "...",
    "notes": None,
    "links": [                    # kind: glimpse | drive | paper | datasheet | other
        {"label": "Paper", "url": "https://...", "kind": "paper"},
    ],
}
SLUG = None  # URL slug; None derives it from cell_name ("tesla-4680")
```

OpenCell shows it in the cell's info modal at `/cell-loader/teardowns/<slug>` (the
link external sites such as Glimpse use), and admins can edit it in the app under Admin
Actions → Published cells. The rules (field lengths, http(s)-only links, slug format) are
in `steer_opencell_data/teardown_metadata.py`, mirrored by the data API and the app.

Running a script stores `METADATA`/`SLUG` in the `teardowns` table's `metadata` and `slug`
columns. To change **only** metadata without rebuilding cells:

```bash
python -m steer_opencell_data.cli.sync_metadata --dry-run   # show what would change
python -m steer_opencell_data.cli.sync_metadata             # update database.db
python -m steer_opencell_data.cli.sync_metadata --check     # CI: fail if out of date
```

Uploading decides what happens to metadata admins edited in the app:

| Option | Effect |
| --- | --- |
| `--metadata keep` (default) | Keep the app's metadata and slug; the repo only seeds teardowns that have none |
| `--metadata override` | Replace them with the repo's; a changed slug stays as an alias, so old links still work |
| `--metadata-only` | Update just the teardowns' metadata and slug — no cell objects are uploaded |
| `--carry-from "<old name>"` | For one teardown renamed in the repo: move the old item's slug, aliases and metadata to the new name |

Writes are conditional, so an admin edit made in the app during an upload is never
silently lost. `sync_database_to_aws.sh` takes `METADATA_MODE=keep|override` (override asks
for a typed confirmation).

## Manufacturing data

`production_processes/processes.py` builds the reference data of OpenCell Production
(the `steer-opencell-production` engine): the steps of a cell factory and one or more
machines for each step. `production_processes/factories.py` then builds the reference
factories of the app's Factory Loader from those machines, so run it after
`processes.py`. The machine values are dummy values.

| Table | One row per | Columns |
| --- | --- | --- |
| `processes` | step of the production chain | `name` (= `process_id`), `position`, `process_id`, `process_name`, `input_types` (a JSON list of class paths), `output_type`, `form_factor`, `internal_construction`, `date_created`, `version` |
| `machines` | machine that can run a step | `name`, `position`, `process_id`, `kind` (the engine's class name), `object` (the serialized machine), `date_created`, `version`, `reference` |
| `factories` | reference factory: a chain with a machine and a machine count on each step | `name`, `description`, `form_factor`, `internal_construction`, `cell_name` (the reference cell it is sized for), `object` (the serialized `FactoryTwin`), `date_created`, `version`, `reference` |

- `position` runs from 1 to N in chain order. The machines follow their processes.
  The factories have no position: the data API lists them by name.
- A factory holds no cell and no target. Its machine counts are the counts for 1 GWh a
  year of its `cell_name`, and it fits a cell with the same `form_factor` and
  `internal_construction`.
- `version` is the `steer-opencell-production` version that built the rows. The script
  refuses an engine outside 1.2.x, the version the app pins.
- A name is unique in its table and holds no `/`: the data API serves each row at
  `/manufacturing/{table}/{name}`, and API Gateway cannot route an encoded slash.

Upload them with `--table all --section manufacturing`, or one table with
`--table factories --name all`. A process is a metadata-only item: one DynamoDB item, with
no S3 object and no `s3_key`. A machine or a factory goes to S3 first, and then to DynamoDB
(an S3 object whose item fails to write is deleted). The OpenCell data API serves them
publicly at `GET /manufacturing/processes`, `GET /manufacturing/machines`,
`GET /manufacturing/factories` and `GET /manufacturing/{table}/{name}`.

## CLI Migration Tool

Migrate individual records from the local SQLite database to an AWS backend (DynamoDB + S3). Useful when new materials or cells are created locally and need to be published to a deployed OpenCell API.

### Prerequisites

```bash
# Install with CLI dependencies
pip install -e ".[cli]"

# Configure AWS credentials
aws configure
# or set AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION

# Set the migration target (required — there are no defaults)
export DYNAMODB_TABLE=my-dynamodb-table
export S3_BUCKET=my-s3-bucket
```

### Usage

**Interactive** (prompts you through each step):

```bash
python -m steer_opencell_data.cli.migrate_record
```

**Non-interactive** (for scripting):

```bash
python -m steer_opencell_data.cli.migrate_record --table cathode_materials --name LFP --yes
```

**A whole section** (`materials`, `cells` or `manufacturing`):

```bash
python -m steer_opencell_data.cli.migrate_record --table all --section manufacturing --yes
```

**Dry run** (preview without writing to AWS):

```bash
python -m steer_opencell_data.cli.migrate_record --dry-run
```

Before it writes anything, and in a dry run too, an upload refuses a name that holds `/`,
a name used twice in one table of the upload (the second item would replace the first),
and a SQLite column that the upload would not carry.

### Options

| Flag | Description |
| --- | --- |
| `--table TABLE` | Skip table selection prompt; `all` takes every table of `--section` |
| `--section materials\|cells\|manufacturing` | The section of `--table all` |
| `--name NAME` | Skip record selection prompt |
| `--yes, -y` | Skip confirmation prompt |
| `--dry-run` | Preview without writing to AWS |
| `--sqlite-path PATH` | Override database path (default: package's `database.db`) |
| `--metadata keep\|override` | Teardown metadata: keep the app's edits (default) or override them |
| `--metadata-only` | Update only teardowns' metadata and slug (no S3 upload) |
| `--carry-from OLD_NAME` | Move a renamed teardown's slug, aliases and metadata to the new name |
| `--verbose, -v` | Verbose logging |

### Environment Variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DYNAMODB_TABLE` | Yes | — | Target DynamoDB table |
| `S3_BUCKET` | Yes | — | Target S3 bucket |
| `AWS_REGION` | No | `us-east-2` | AWS region |

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines. Contributions require signing a [Contributor License Agreement](CLA.md).

## License

steer-opencell-data is dual-licensed:

- **Open source** — [GNU Affero General Public License v3.0 or later](https://www.gnu.org/licenses/agpl-3.0) (AGPL-3.0-or-later)
- **Commercial** — A separate commercial license is available for use without AGPL-3.0 copyleft requirements. Contact [nsiemons@stanford.edu](mailto:nsiemons@stanford.edu) for details.

See [LICENSE](LICENSE) for full terms.
