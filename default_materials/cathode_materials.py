# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_data.material_metadata import material_metadata_json
from steer_opencell_design import CathodeMaterial
from steer_materials import __version__
from expansion_coefficients import EXPANSION_COEFFICIENTS, with_expansion
import pandas as pd
# %%
# The cathodes carry an expansion coefficient (expansion_coefficients.py), a property from
# steer-opencell-design 1.10.0: an older engine would store the value unused. Stop before
# the table is dropped.
if not isinstance(getattr(CathodeMaterial, 'expansion_coefficient', None), property):
    raise RuntimeError("Build the cathode materials with steer-opencell-design 1.10.0 or later.")
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
db = DataManager()
# %%
db.get_table_names()
# %%
db.drop_table('cathode_materials')
# %%
db.create_table(table_name='cathode_materials', columns={
    'name': 'TEXT',
    'object': 'TEXT',
    'date': 'TEXT',
    'version': 'TEXT',
    'reference': 'TEXT',
    'metadata': 'TEXT'
})
# %%
# Material metadata (shown in OpenCell's Materials Database and uploaded with the
# material): fields and rules in steer_opencell_data/material_metadata.py. The reason
# for each material's expansion coefficient is added when the table is written.
MATERIAL_METADATA = {}
# %%
# LFP

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/LFP.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

lfp = CathodeMaterial(
    name = 'LFP',
    reference = 'Li/Li+',
    specific_cost = 6.70,
    density = 3.6,
    specific_capacity_curves = half_cell,
    color='#2c2c2c',
    extrapolation_window=0.5
)

_plot_exporter.save(
    lfp.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NNM

csv1 = '../local_data/active_materials/cathode/NaNiMn P2-O3 Composite - 4.1V.csv'
csv2 = '../local_data/active_materials/cathode/NaNiMn P2-O3 Composite - 4.25V.csv'
csv3 = '../local_data/active_materials/cathode/NaNiMn P2-O3 Composite - 4.35V.csv'

half_cells = []
for csv in [csv1, csv2, csv3]:

    half_cell = (
        pd.read_csv(
            csv,
            names=['specific_capacity', 'voltage', 'direction', 'id'],
            skiprows=1
        ).drop(
            columns=['id']
        ).assign(
            direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
        )
    )

    half_cells.append(half_cell)

nnm = CathodeMaterial(
    name = 'NaNiMn P2-O3 Composite',
    reference = 'Na/Na+',
    specific_cost = 11.00,
    density = 4.4,
    specific_capacity_curves = half_cells,
    color='#1f1f1f'
)

_plot_exporter.save(
    nnm.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NFM vendor 1

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NFM111 (Vendor A).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nfm1 = CathodeMaterial(
    name = 'NFM111 (Vendor A)',
    reference = 'Na/Na+',
    specific_cost = 8.00,
    density = 4.25,
    specific_capacity_curves = half_cell,
    color='#2b1f1a'
)

_plot_exporter.save(
    nfm1.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NFM vendor 2

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NFM111 (Vendor B).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nfm2 = CathodeMaterial(
    name = 'NFM111 (Vendor B)',
    reference = 'Na/Na+',
    specific_cost = 8.00,
    density = 4.25,
    specific_capacity_curves = half_cell,
    color='#2b1f1a'
)

_plot_exporter.save(
    nfm2.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NFM Vendor 3

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NFM111 (Vendor C).csv',
        names=['time', 'voltage', 'capacity', 'id', 'discharge_charge', 'charge_charge'],
        # names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).assign(
        direction = lambda x: x['id'].apply(lambda y: 'charge' if y == 0 else 'discharge')
    ).assign(
        specific_capacity = lambda x: x['capacity'] / (3.786e-3),
        direction = lambda x: x['time'].apply(lambda y: 'charge' if y < 25545.76 else 'discharge'),
    ).drop(
        columns=['id', 'charge_charge', 'discharge_charge', 'capacity']
    )
)

nfm3 = CathodeMaterial(
    name = 'NFM111 (Vendor C)',
    reference = 'Na/Na+',
    specific_cost = 8.00,
    density = 4.25,
    specific_capacity_curves = half_cell,
    color='#2b1f1a'
)

_plot_exporter.save(
    nfm3.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NFPP

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NFPP.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nfpp = CathodeMaterial(
    name = 'NFPP',
    reference = 'Na/Na+',
    specific_cost = 4.50,
    density = 2.95,
    specific_capacity_curves = half_cell,
    color='#7b3f00'
)

_plot_exporter.save(
    nfpp.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NMC622

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NMC622.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nmc622 = CathodeMaterial(
    name = 'NMC622',
    reference = 'Li/Li+',
    specific_cost = 17.6,
    density = 4.75,
    specific_capacity_curves = half_cell,
    color='#9daaa2'
)

_plot_exporter.save(
    nmc622.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NMC811

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NMC811.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nmc811 = CathodeMaterial(
    name = 'NMC811',
    reference = 'Li/Li+',
    specific_cost = 20.70,
    density = 4.8,
    specific_capacity_curves = half_cell,
    color='#7f8f87'
)

_plot_exporter.save(
    nmc811.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NCA
#
# The NCA of Panasonic's NCR18650B: a C/40 half-cell charge and discharge measured by
# Dubarry and co-workers on positive electrodes harvested from a fresh cell, published as a
# CC0 data set. NCA.csv is written by
# local_data/active_materials/cathode/NCA_from_Dubarry.py, which documents the
# construction. The density is Dickinson et al. (2026)'s for the high-nickel NCA of
# Molicel's P45B (Table II); the cost is assumed equal to NMC811's.

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NCA.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nca = CathodeMaterial(
    name = 'NCA',
    reference = 'Li/Li+',
    specific_cost = 20.70,
    density = 4.74,
    specific_capacity_curves = half_cell,
    color='#5b6b8c'
)

# First coulombic efficiency (%). The curve was measured after conditioning, on electrodes
# from a formed cell, and the data set holds no first cycle, so a typical value for NCA
# is applied: Kang et al. (2008), J. Mater. Sci. 43, 4701, doi:10.1007/s10853-007-2355-6
# (LiNi0.8Co0.15Al0.05O2, 3.0-4.3 V at 8 mA/g: "initial coulombic efficiencies of ...
# 87.0%").
NCA_FIRST_COULOMBIC_EFFICIENCY = 87.0
nca.first_coulombic_efficiency = NCA_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['NCA'] = {
    "description": (
        "NCA (LiNixCoyAlzO2) from Panasonic's NCR18650B cell. A measured half-cell charge "
        "and discharge vs Li/Li+ at C/40 between 3.0 V and 4.35 V, on positive electrodes "
        "harvested from a fresh cell: 200.6 mAh/g on charge and 199.3 mAh/g on discharge, "
        "with about 40 mV of hysteresis. Measured after formation, so a fresh electrode's "
        "first-cycle loss is not in the curve: a typical first coulombic efficiency for NCA, "
        "87.0 % (Kang et al. 2008), is applied instead."
    ),
    "manufacturer": None,
    "year": 2016,
    "source_type": "literature",
    "citation": (
        "Dubarry, M. (2016), \"Panasonic NCR18650B formation, RPT and half cell data set\", "
        "Zenodo, doi:10.5281/zenodo.60232 (CC0). Data of Devie, A., Dubarry, M. (2016), "
        "\"Durability and Reliability of Electric Vehicle Batteries under Electric Utility "
        "Grid Operations. Part 1: Cell-to-Cell Variations and Preliminary Testing\", "
        "Batteries 2, 28, doi:10.3390/batteries2030028."
    ),
    "notes": (
        "Hawai'i Natural Energy Institute: 0.97 cm2 discs of the positive electrode with one "
        "side's coating removed, in Swagelok cells against lithium; after conditioning (one "
        "cycle at C/45, six at C/3.5), the C/40 charge of the reference performance test "
        "and the C/40 discharge just before it, which differ by 0.6 %: a conditioned "
        "electrode, with little first-cycle loss. First coulombic efficiency 87.0 %, a "
        "typical value (the data set holds no first cycle, and the electrode comes from a "
        "formed cell): Kang et al. (2008), Journal of Materials Science 43, 4701, "
        "doi:10.1007/s10853-007-2355-6, LiNi0.8Co0.15Al0.05O2 (Fuji) in coin cells at 8 mA/g "
        "(about C/25), 3.0-4.3 V. Caveat: NCA's first-cycle loss is mostly kinetic, so at this "
        "curve's C/40 and 3.0 V it may be a little smaller; another supplier's NCA, in another "
        "electrolyte. Capacity per gram uses the data set's "
        "weight for electrode 2 (17.63 mg; the test's rate labels match it), which it does "
        "not say is the active material or the whole coating; electrode 1's 18.03 mg would "
        "give 2.2 % less. Density 4.74 g/cm3 "
        "from Dickinson et al. (2026), Table II (the high-nickel NCA of Molicel's P45B); "
        "cost assumed equal to NMC811's. Built by "
        "local_data/active_materials/cathode/NCA_from_Dubarry.py in steer-opencell-data. "
        "Data release 0.1.14's NCA was an equilibrium curve from Dickinson et al. (2026)."
    ),
    "links": [
        {
            "label": "Data set (Zenodo, CC0)",
            "url": "https://doi.org/10.5281/zenodo.60232",
            "kind": "data",
        },
        {
            "label": "Paper (Batteries, 2016)",
            "url": "https://doi.org/10.3390/batteries2030028",
            "kind": "paper",
        },
        {
            "label": "Density: Dickinson et al. (J. Electrochem. Soc., 2026)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/aea1c1",
            "kind": "paper",
        },
        {
            "label": "First coulombic efficiency: Kang et al. (J. Mater. Sci., 2008)",
            "url": "https://doi.org/10.1007/s10853-007-2355-6",
            "kind": "paper",
        },
    ],
}

_plot_exporter.save(
    nca.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NVP

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NVP.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nvp = CathodeMaterial(
    name = 'NVP',
    reference = 'Na/Na+',
    specific_cost = 20.00,
    density = 3.2,
    specific_capacity_curves = half_cell,
    color='#c2b280',
    extrapolation_window=0.3
)

_plot_exporter.save(
    nvp.plot_underlying_specific_capacity_curves(
        width=900,
        height=500
    ),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NVPF

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/NVPF.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

nvpf = CathodeMaterial(
    name = 'NVPF',
    reference = 'Na/Na+',
    specific_cost = 20.00,
    density = 3.3,
    specific_capacity_curves = half_cell,
    color="#7f7f7f"
)

_plot_exporter.save(
    nvpf.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Prussian White

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/Prussian White.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

pw = CathodeMaterial(
    name = 'Prussian White',
    reference = 'Na/Na+',
    specific_cost = 15.00,
    density = 2.0,
    specific_capacity_curves = half_cell,
    color="#83bffb"
)

_plot_exporter.save(
    pw.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Li2S
#
# The measured curve is a sulfur half-cell, referenced to a Li-In alloy anode. The
# cells this database backs are assembled discharged, so the cathode carrying the
# lithium is Li2S, not elemental sulfur -- two adjustments follow from that:
#   - voltage is shifted by the Li-In offset onto the Li/Li+ scale the material
#     declares (`reference='Li/Li+'` is only valid once this shift is applied).
#   - specific_capacity is rescaled by M(S)/M(Li2S), the same charge quoted against
#     the heavier lithiated formula unit (1753.96 mAh/g S becomes 1223.77 mAh/g Li2S).
# `specific_cost=0.0` matches the convention used for other materials whose cost is
# supplied by the bill-of-materials flow rather than the material object itself.
# The CSV's `direction` column spells the discharge branch `dischage`; the typo is in
# the committed data and is left alone, mapped here on read instead.

LI_IN_OFFSET_V = 0.62
S_MOLAR_MASS_G_PER_MOL = 32.06
LI2S_MOLAR_MASS_G_PER_MOL = 45.95
LI2S_CAPACITY_SCALING = S_MOLAR_MASS_G_PER_MOL / LI2S_MOLAR_MASS_G_PER_MOL

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/cathode/sulfur.csv',
    ).assign(
        direction = lambda x: x['direction'].replace({'dischage': 'discharge'}),
        voltage = lambda x: x['voltage'] + LI_IN_OFFSET_V,
        specific_capacity = lambda x: x['specific_capacity'] * LI2S_CAPACITY_SCALING,
    )
)

li2s = CathodeMaterial(
    name = 'Li₂S',
    reference = 'Li/Li+',
    specific_cost = 0.0,
    density = 1.66,
    specific_capacity_curves = half_cell,
    color='#E8C547'
)

_plot_exporter.save(
    li2s.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Sulfur
#
# The same half-cell as Li2S, per gram of sulfur as measured. It is made charged: a sulfur
# cathode holds no lithium, so a cell with one is built at 100 % state of charge, and its
# anode (a lithium foil) has to bring the lithium.

sulfur = CathodeMaterial(
    name = 'Sulfur',
    reference = 'Li/Li+',
    specific_cost = 0.10,
    density = 2.07,
    specific_capacity_curves = half_cell.assign(
        specific_capacity = lambda x: x['specific_capacity'] / LI2S_CAPACITY_SCALING
    ),
    color='#F2D749'
)
sulfur.made_charged = True

MATERIAL_METADATA['Sulfur'] = {
    "description": (
        "Elemental sulfur, for cells built charged: it holds no lithium, so the anode has to "
        "bring it (the reference Lithium foil). The half-cell behind the reference Li₂S, per "
        "gram of sulfur, measured against Li-In and moved onto Li/Li+ (+0.62 V): 1754 mAh/g "
        "in and 1750 out, 5 % more than sulfur can hold in theory (1672)."
    ),
    "notes": (
        "Density 2.07 g/cm3. Cost $0.10/kg, from the U.S. Geological Survey's Mineral "
        "Commodity Summaries 2024 (elemental sulfur)."
    ),
}

_plot_exporter.save(
    sulfur.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)

# %%
# Cited reference cathodes (0.1.17)
#
# Each curve is written from its published source by a script beside its CSV in
# local_data/active_materials/cathode/ (named <material>_from_<source>.py), which checks
# the source file's checksum and documents the construction. Densities and costs, and
# where they come from, are in each material's metadata notes. Each description says
# whether the curve carries the first-cycle loss of a fresh electrode: the engine reads
# the difference between a curve's charge and its discharge as that loss. Since 0.1.18 a
# curve measured after formation carries a cited first coulombic efficiency instead
# (<MATERIAL>_FIRST_COULOMBIC_EFFICIENCY, beside its material): the engine lengthens the
# first charge to the discharge divided by it, keeping the discharge.


def read_half_cell(path):
    """A half-cell CSV of this repo: CC_DChg rows are the discharge, the rest the charge."""
    return (
        pd.read_csv(path, names=['specific_capacity', 'voltage', 'direction', 'id'], skiprows=1)
        .drop(columns=['id'])
        .assign(direction=lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'))
    )


# %%
# LNMO: the HYDRA project's LNMO (Schmitt et al. 2026, CC BY 4.0)

lnmo = CathodeMaterial(
    name = 'LNMO',
    reference = 'Li/Li+',
    specific_cost = 9.40,
    density = 4.2,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/LNMO.csv'),
    color='#4a5d78'
)

# First coulombic efficiency (%). The curve was measured after formation, and its source
# holds no half-cell first cycle, so the value is set consistent with that source's full
# cell: Schmitt et al. (2026), Sci. Data 13, 1793 (as the curve), whose 1 Ah graphite/LNMO
# cell gives (91.03 +- 0.18) % in its first cycle. That bounds this LNMO's at about
# 91-92 % or more; how the cell's loss splits between the electrodes is a judgment. A
# typical value predicts more loss than that cell measured: Zhang et al. (2024), Nat.
# Commun. 15, 536, doi:10.1038/s41467-024-44858-3 (Li||LiNi0.5Mn1.5O4: "~90.3%").
LNMO_FIRST_COULOMBIC_EFFICIENCY = 91.5
lnmo.first_coulombic_efficiency = LNMO_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['LNMO'] = {
    "description": (
        "LNMO (LiNi0.5Mn1.5O4, Johnson Matthey) from the EU HYDRA project's 1 Ah graphite/LNMO "
        "cell. A measured half-cell quasi-OCV charge and discharge vs Li/Li+ between 3.0 V and "
        "4.9 V at 25 °C: 138.8 mAh/g on charge and 136.3 mAh/g on discharge. Measured after "
        "formation, so a fresh electrode's first-cycle loss is not in the curve: a first "
        "coulombic efficiency of 91.5 %, consistent with the HYDRA cell's own first cycle, is "
        "applied instead."
    ),
    "manufacturer": "Johnson Matthey",
    "year": 2026,
    "source_type": "literature",
    "citation": (
        "Schmitt, C., Johansson, A., Raynaud, X., Flores Cedeño, E. J., Mugisa, J., Sotta, D., "
        "Martin, A., Schaeffer, N., Debruyne, C., Reynier, Y., Clark, S., Kopljar, D. (2026), "
        "\"Comprehensive parameter set and electrochemical data for a 1 Ah graphite/LNMO battery "
        "cell for physical modelling as a blueprint for data reporting in battery research\", "
        "Scientific Data 13, 1793, doi:10.1038/s41597-026-08762-3. Data: Zenodo, "
        "doi:10.5281/zenodo.21677554 (CC BY 4.0)."
    ),
    "notes": (
        "18 mm discs of the HYDRA0 positive electrode (92 wt % LNMO, 4 wt % Super C65, 4 wt % "
        "PVDF; 17.8 mg/cm2 of LNMO) in a three-electrode EL-CELL against lithium with a lithium "
        "reference, 1.2 M LiPF6 in EC:EMC 3:7 with 0.5 wt % FEC, at 25 °C, after one C/10 and "
        "one C/5 formation cycle. The data set's quasi-OCV file "
        "(hydra0_lithium_lnmo_qocv.bdf.csv, version 7; the paper cites version 6, whose file is "
        "identical): one charge to 4.9 V and the discharge to 3.0 V at 0.33 mA, 7.3 mA/g. That "
        "is about C/20; the paper describes this test as a C/50 quasi-OCP. Capacity per gram "
        "uses the paper's mean active loading times the disc area (45.3 mg). The readings are "
        "thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. First coulombic "
        "efficiency 91.5 %, consistent with its own source's full cell (the data set holds no "
        "half-cell first cycle): the paper's 1 Ah graphite/LNMO cell gives (91.03 +- 0.18) % "
        "in its first cycle, about 12 mAh lost per g of LNMO, which bounds this LNMO's at "
        "about 91-92 % or more. Caveat: how the cell's loss splits between its two electrodes "
        "is a judgment. A typical value predicts more loss than that cell measured: Zhang et "
        "al. (2024), Nature Communications 15, 536, doi:10.1038/s41467-024-44858-3, give 90.3 % "
        "for Li||LiNi0.5Mn1.5O4 at C/10 in 1 M LiPF6 EC/DMC. Density 4.2 g/cm3 from the paper's "
        "Table 2. Cost an estimate: LMO's modelled $7/kg plus the nickel LNMO holds (16 wt %, "
        "at about $15/kg). Built by local_data/active_materials/cathode/LNMO_from_HYDRA0.py in "
        "steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (Scientific Data, 2026)",
            "url": "https://doi.org/10.1038/s41597-026-08762-3",
            "kind": "paper",
        },
        {
            "label": "Data set (Zenodo, CC BY 4.0)",
            "url": "https://doi.org/10.5281/zenodo.21677554",
            "kind": "data",
        },
        {
            "label": "Typical first coulombic efficiency: Zhang et al. (Nature Communications, 2024)",
            "url": "https://doi.org/10.1038/s41467-024-44858-3",
            "kind": "paper",
        },
    ],
}

_plot_exporter.save(
    lnmo.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# NMC111 and NMC532: SINTEF's half-cell OCV data set (Flores et al. 2026, CC BY 4.0)

nmc111 = CathodeMaterial(
    name = 'NMC111',
    reference = 'Li/Li+',
    specific_cost = 17.60,
    density = 4.75,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/NMC111.csv'),
    color='#a9b4ad'
)

MATERIAL_METADATA['NMC111'] = {
    "description": (
        "NMC111 (LiNi1/3Mn1/3Co1/3O2) on a commercial electrode sheet. A measured half-cell "
        "pseudo-OCV first charge and first discharge vs Li/Li+ at C/50 with 8 h rests, between "
        "3.0 V and 4.3 V at room temperature: 191.7 mAh/g on charge and 176.6 mAh/g on "
        "discharge. The first cycle, so the first-cycle loss (7.9 %) is included."
    ),
    "manufacturer": None,
    "year": 2026,
    "source_type": "literature",
    "citation": (
        "Flores, E., Krishnamurthi, S., Stokes-Rodriguez, K., Guldahl, J. C., Hakim, C., "
        "Clark, S., Wagner, N. P., Obrador Rey, S., Bernabeu-Santisteban, A. (2026), \"Half-Cell "
        "Open-Circuit Voltage of Several Lithium-Ion Battery Active Materials Measured under "
        "Various Electrochemical Protocols\", version 3, Zenodo, doi:10.5281/zenodo.20086298 "
        "(CC BY 4.0)."
    ),
    "notes": (
        "SINTEF: 14 mm discs of a commercial NMC111 electrode (90 wt % active, 13.3 mg/cm2, "
        "69 µm; the data set's batch ID reads 'customcells', probably the electrode's maker) "
        "in R2032 coin cells against lithium at room temperature. The data set's p-OCV "
        "protocol (five cycles at C/50 with an 8 h rest at each cut-off): the first charge and "
        "first discharge of cell sintef-nmc111-R2032-customcells-9d3ce5. Capacity per gram "
        "uses the data set's active mass, 20.43 mg: the coating's measured mass times the "
        "maker's 90 wt %, one value for both cells of the batch. The second cell gives 190.7 "
        "and 175.1 mAh/g. The readings are thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. Tested "
        "only to 4.3 V. No companion paper yet. Density and cost assumed equal to NMC622's. "
        "Built by local_data/active_materials/cathode/NMC_from_SINTEF.py in "
        "steer-opencell-data."
    ),
    "links": [
        {
            "label": "Data set (Zenodo, CC BY 4.0)",
            "url": "https://doi.org/10.5281/zenodo.20086298",
            "kind": "data",
        },
        {
            "label": "Battery Genome registry entry",
            "url": "https://w3id.org/battinfo/dataset/60jv-8pmb-8v8t-9y4s",
            "kind": "other",
        },
    ],
}

_plot_exporter.save(
    nmc111.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)

nmc532 = CathodeMaterial(
    name = 'NMC532',
    reference = 'Li/Li+',
    specific_cost = 17.60,
    density = 4.75,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/NMC532.csv'),
    color='#8fa098'
)

MATERIAL_METADATA['NMC532'] = {
    "description": (
        "NMC532 (LiNi0.5Mn0.3Co0.2O2) on a commercial electrode sheet. A measured half-cell "
        "pseudo-OCV first charge and first discharge vs Li/Li+ at C/50 with 8 h rests, between "
        "3.0 V and 4.3 V at room temperature: 191.6 mAh/g on charge and 177.2 mAh/g on "
        "discharge. The first cycle, so the first-cycle loss (7.5 %) is included."
    ),
    "manufacturer": None,
    "year": 2026,
    "source_type": "literature",
    "citation": (
        "Flores, E., Krishnamurthi, S., Stokes-Rodriguez, K., Guldahl, J. C., Hakim, C., "
        "Clark, S., Wagner, N. P., Obrador Rey, S., Bernabeu-Santisteban, A. (2026), \"Half-Cell "
        "Open-Circuit Voltage of Several Lithium-Ion Battery Active Materials Measured under "
        "Various Electrochemical Protocols\", version 3, Zenodo, doi:10.5281/zenodo.20086298 "
        "(CC BY 4.0)."
    ),
    "notes": (
        "SINTEF: 14 mm discs of a commercial NMC532 electrode (96.62 wt % active, 20.4 mg/cm2, "
        "96 µm; the data set's batch ID reads 'gelon', probably the electrode's maker) in "
        "R2032 coin cells against lithium at room temperature. The data set's p-OCV protocol "
        "(five cycles at C/50 with an 8 h rest at each cut-off): the first charge and first "
        "discharge of cell sintef-nmc532-R2032-gelon-2a2be3. Capacity per gram uses the data "
        "set's active mass, 31.40 mg, from the maker's loading of 20.4 mg/cm2 (a nominal value, "
        "the same for both cells), so mAh/g may be off by a few per cent. The second cell gives "
        "192.0 and 177.3 mAh/g. The readings are thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. "
        "Tested only to 4.3 V. No companion paper yet. Density and cost assumed equal to "
        "NMC622's. Built by local_data/active_materials/cathode/NMC_from_SINTEF.py in "
        "steer-opencell-data."
    ),
    "links": [
        {
            "label": "Data set (Zenodo, CC BY 4.0)",
            "url": "https://doi.org/10.5281/zenodo.20086298",
            "kind": "data",
        },
        {
            "label": "Battery Genome registry entry",
            "url": "https://w3id.org/battinfo/dataset/60jv-8pmb-8v8t-9y4s",
            "kind": "other",
        },
    ],
}

_plot_exporter.save(
    nmc532.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# LCO: reagent-grade LiCoO2 to 4.6 V (Qian et al. 2018, CC BY 4.0)

lco = CathodeMaterial(
    name = 'LCO',
    reference = 'Li/Li+',
    specific_cost = 35.00,
    density = 5.05,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/LCO.csv'),
    color='#3a4049'
)

# First coulombic efficiency (%). The curve is the third cycle, after two formation
# cycles, so its own source's first cycle is applied: Qian et al. (2018), Nat. Commun. 9,
# 4918, source data, sheet "Figure 4a", the bare LCO's cycle 1 (229.84 mAh/g discharged at
# 92.34 %).
LCO_FIRST_COULOMBIC_EFFICIENCY = 92.34
lco.first_coulombic_efficiency = LCO_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['LCO'] = {
    "description": (
        "LCO (LiCoO2, reagent grade). A measured half-cell charge and discharge vs Li/Li+ "
        "between 3.0 V and 4.6 V at 27.4 mA/g, room temperature: 212.6 mAh/g on charge and "
        "208.1 mAh/g on discharge. The third cycle, measured after two formation cycles, so a "
        "fresh electrode's first-cycle loss is not in the curve: the first cycle's measured "
        "coulombic efficiency, 92.34 % (same source), is applied instead."
    ),
    "manufacturer": "Aladdin (reagent grade)",
    "year": 2018,
    "source_type": "literature",
    "citation": (
        "Qian, J., Liu, L., Yang, J., Li, S., Wang, X., Zhuang, H. L., Lu, Y. (2018), "
        "\"Electrochemical surface passivation of LiCoO2 particles at ultrahigh voltage and its "
        "applications in lithium-based batteries\", Nature Communications 9, 4918, "
        "doi:10.1038/s41467-018-07296-6 (CC BY 4.0). Source data for Fig. 4c."
    ),
    "notes": (
        "Bare LiCoO2 (Aladdin, 99.8 %, used as received), 12.6 mg/cm2 electrodes in CR2032 coin "
        "cells against lithium with an EC/DEC (1:1) electrolyte, at room temperature, "
        "3.0-4.6 V. The bare LCO's third cycle in the paper's source data for Fig. 4c: the "
        "first at 27.4 mA/g (0.1C of LiCoO2's theoretical 274 mAh/g), after two at 13.7 mA/g. "
        "Those two cycles' curves are not in the source data, only their capacities and "
        "efficiencies (Fig. 4a). First coulombic efficiency 92.34 %, its own measurement: the "
        "bare LCO's cycle 1 in the source data's 'Figure 4a' sheet (229.84 mAh/g discharged, "
        "at 13.7 mA/g, 3.0-4.6 V). Caveat: bare LCO fades fast at 4.6 V (229.8 to 208.1 mAh/g "
        "discharged by the third cycle), so applied to the third cycle it gives a first "
        "charge of 225.4 mAh/g, not the measured 248.9. The readings are thinned to stay "
        "within 0.01 mAh/g or 0.1 mV of every reading. Reagent-grade powder, not a commercial high-voltage "
        "grade. Charged to 4.6 V: a cell charged to 4.2-4.45 V uses the curve up to its own "
        "limit. A commercial grade was looked at (Wang et al. 2026, Nature Communications 17, "
        "1421), but its source data hold only 1C curves in this window. Density 5.05 g/cm3, "
        "LiCoO2's crystallographic density. Cost an estimate from a 2025 supplier list price "
        "for commercial LCO, not a market benchmark. Built by "
        "local_data/active_materials/cathode/LCO_from_Qian2018.py in steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (Nature Communications, 2018)",
            "url": "https://doi.org/10.1038/s41467-018-07296-6",
            "kind": "paper",
        },
        {
            "label": "Source data for Fig. 4 (xlsx)",
            "url": "https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-018-07296-6/MediaObjects/41467_2018_7296_MOESM4_ESM.xlsx",
            "kind": "data",
        },
    ],
}

_plot_exporter.save(
    lco.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# LMFP: commercial LiMn0.6Fe0.4PO4, digitized (McDaniel et al. 2025, CC BY 4.0)

lmfp = CathodeMaterial(
    name = 'LMFP',
    reference = 'Li/Li+',
    specific_cost = 6.70,
    density = 3.5,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/LMFP.csv'),
    color='#4f5a3c'
)

# First coulombic efficiency (%). The curve is the second cycle, so its own source's first
# cycle is applied: McDaniel et al. (2025), J. Electrochem. Soc. 172, 120522, the text on
# Fig. 3a ("approximately 152 and 146 mAh g-1 ... a coulombic efficiency (CE) of 96%";
# 146 / 152 = 96.05 %).
LMFP_FIRST_COULOMBIC_EFFICIENCY = 96.05
lmfp.first_coulombic_efficiency = LMFP_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['LMFP'] = {
    "description": (
        "LMFP (LiMn0.6Fe0.4PO4, a commercial carbon-coated powder). A half-cell charge and "
        "discharge vs Li/Li+ at C/10 between 2.5 V and 4.4 V, 30 °C, digitized from a "
        "published figure: 148.3 mAh/g on charge and 146.4 mAh/g on discharge. The second "
        "cycle, measured after the first, so a fresh electrode's first-cycle loss is not in "
        "the curve: the paper's first-cycle coulombic efficiency, 96.05 % (152 and 146 mAh/g, "
        "stated as 96 %), is applied instead."
    ),
    "manufacturer": None,
    "year": 2025,
    "source_type": "literature",
    "citation": (
        "McDaniel, C., Gargye, A., Trask, S. E., Jansen, A. N., Abraham, D. P. (2025), "
        "\"Lithium-Ion Batteries with Lithium Manganese Iron Phosphate Cathodes and Lithium "
        "Titanate Anodes: Linking Electrode Dynamics to Cell Performance\", Journal of The "
        "Electrochemical Society 172, 120522, doi:10.1149/1945-7111/ae2892 (CC BY 4.0). "
        "Fig. 3a, digitized."
    ),
    "notes": (
        "Argonne National Laboratory (CAMP facility): electrodes of a commercial carbon-coated "
        "LiMn0.6Fe0.4PO4 (92 wt % active, 12.95 mg/cm2, 77 µm coating) in 2032 coin cells "
        "against lithium, 1.2 M LiPF6 in EC:EMC 3:7, at 30 °C, 2.5-4.4 V. The second cycle at "
        "C/10, digitized from the paper's high-resolution Fig. 3a: axes calibrated on the "
        "panel's own tick marks (worst tick 0.14 mAh/g and 3 mV off), each curve's centre line "
        "traced through its pixels. Expect about +-0.5 mAh/g and +-5 mV, more where the "
        "branches cross (59-62 mAh/g). The first 1-2 mAh/g of each branch run inside the axis "
        "line: each goes straight from its start voltage (2.70 V and 4.25 V, read where it "
        "darkens that line) to its first traced point. Below 2.53 V the frame hides the "
        "discharge's line, so its last steep stretch is extended to 2.50 V. First coulombic "
        "efficiency 96.05 %, stated in the source: the text on Fig. 3a gives first-cycle "
        "delithiation and lithiation capacities of about 152 and 146 mAh/g, 'a coulombic "
        "efficiency (CE) of 96%' (146 / 152 = 96.05 %), at this curve's C/10, 30 °C and "
        "2.5-4.4 V. Caveat: the capacities are given to the nearest mAh/g, so 95.4-96.7 %. "
        "Density 3.5 g/cm3, "
        "crystallographic (between LiFePO4's 3.60 and LiMnPO4's 3.43 at 60 % Mn). Cost assumed "
        "equal to LFP's. Built by local_data/active_materials/cathode/LMFP_from_McDaniel2025.py "
        "in steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (J. Electrochem. Soc., 2025)",
            "url": "https://doi.org/10.1149/1945-7111/ae2892",
            "kind": "paper",
        },
    ],
}

_plot_exporter.save(
    lmfp.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# LMO: spinel LiMn2O4, digitized (Liu et al. 2019, CC BY 4.0)

lmo = CathodeMaterial(
    name = 'LMO',
    reference = 'Li/Li+',
    specific_cost = 7.00,
    density = 4.28,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/cathode/LMO.csv'),
    color='#5c4b45'
)

MATERIAL_METADATA['LMO'] = {
    "description": (
        "LMO (LiMn2O4, spinel). A half-cell charge and discharge vs Li/Li+ at 0.1C between "
        "3.4 V and 4.3 V, digitized from a published figure: 125.0 mAh/g on charge and "
        "122.2 mAh/g on discharge. The paper's initial-capacity cycle, probably the first, so "
        "its 2.2 % first-cycle loss is included."
    ),
    "manufacturer": None,
    "year": 2019,
    "source_type": "literature",
    "citation": (
        "Liu, T., Dai, A., Lu, J., Yuan, Y., Xiao, Y., Yu, L., Li, M., Gim, J., Ma, L., Liu, J., "
        "Zhan, C., Li, L., Zheng, J., Ren, Y., Wu, T., Shahbazian-Yassar, R., Wen, J., Pan, F., "
        "Amine, K. (2019), \"Correlation between manganese dissolution and dynamic phase "
        "stability in spinel-based lithium-ion battery\", Nature Communications 10, 4721, "
        "doi:10.1038/s41467-019-12626-3 (CC BY 4.0). Supplementary Fig. 2a, digitized."
    ),
    "notes": (
        "Argonne National Laboratory: stoichiometric LiMn2O4 from solid-state synthesis "
        "(850 °C, 20 h), mixed 80:10:10 with carbon black and PVDF (about 10 mg of powder per "
        "electrode), in 2032 coin cells against lithium with 1.2 M LiPF6 in EC/EMC 3:7, "
        "3.4-4.3 V: the 0.1C curve the paper uses for the initial capacity (123 mAh/g "
        "reversible in its text). Digitized from the LiMn2O4 (blue) curves of Supplementary "
        "Fig. 2a, a 1065 x 437 px image in the supplementary PDF: axes calibrated on the "
        "panel's tick marks (worst tick 0.1 mAh/g and 1 mV off). Expect about +-0.5 mAh/g and "
        "+-5 mV. Temperature not stated. Density 4.28 g/cm3, crystallographic (spinel, "
        "a = 8.247 Å). Cost $7/kg, the modelled production cost of solid-state LMO in Susarla "
        "and Ahmed (2020), Argonne ANL/CSE-20/1, doi:10.2172/1607686. Built by "
        "local_data/active_materials/cathode/LMO_from_Liu2019.py in steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (Nature Communications, 2019)",
            "url": "https://doi.org/10.1038/s41467-019-12626-3",
            "kind": "paper",
        },
        {
            "label": "Supplementary information (PDF)",
            "url": "https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-019-12626-3/MediaObjects/41467_2019_12626_MOESM1_ESM.pdf",
            "kind": "data",
        },
        {
            "label": "Cost: Susarla and Ahmed (Argonne, 2020)",
            "url": "https://doi.org/10.2172/1607686",
            "kind": "other",
        },
    ],
}

_plot_exporter.save(
    lmo.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)

# %%
materials = [
    lfp,
    nnm,
    nfm1,
    nfm2,
    nfm3,
    nfpp,
    nmc622,
    nmc811,
    nca,
    nvp,
    nvpf,
    pw,
    li2s,
    sulfur,
    lnmo,
    nmc111,
    nmc532,
    lco,
    lmfp,
    lmo
]

for material in materials:
    material.expansion_coefficient = EXPANSION_COEFFICIENTS[material.name]["value"]

pickled_materials = [m.serialize() for m in materials]
# %%

db.insert_data(table_name='cathode_materials', data=pd.DataFrame({
    'name': [m.name for m in materials],
    'object': pickled_materials,
    'date': [m.last_updated for m in materials],
    'version': [__version__ for m in materials],
    'reference': [m.reference for m in materials],
    'metadata': [
        material_metadata_json(with_expansion(MATERIAL_METADATA.get(m.name), m.name))
        for m in materials
    ]
}))
# %%
db.get_cathode_materials(most_recent=False)
# %%
db.get_cathode_materials(most_recent=True)
