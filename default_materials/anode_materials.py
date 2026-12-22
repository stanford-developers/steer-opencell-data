# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_data.material_metadata import material_metadata_json
from steer_opencell_design import AnodeMaterial

from steer_materials import __version__

from expansion_coefficients import EXPANSION_COEFFICIENTS, with_expansion
import plotly.express as px
import pandas as pd
# %%
# The anodes carry an expansion coefficient (expansion_coefficients.py), a property from
# steer-opencell-design 1.10.0: an older engine would store the value unused. Stop before
# the table is dropped.
if not isinstance(getattr(AnodeMaterial, 'expansion_coefficient', None), property):
    raise RuntimeError("Build the anode materials with steer-opencell-design 1.10.0 or later.")
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
db = DataManager()
# %%
db.get_table_names()
# %%
db.drop_table('anode_materials')
# %%
db.create_table(table_name='anode_materials', columns={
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
# Si

# Parameters
max_specific_capacity = 3580  # mAh/g
round_trip_efficiency = 0.95  # 95% efficiency

# Create charge curve (0 to max capacity)
charge_curve = (
    pd.read_csv(
        '../local_data/active_materials/anode/Si (Vendor A - 420 mAh g).csv',
        names=['volts', 'soc'],
        skiprows=1
    ).assign(
        specific_capacity=lambda df: df.soc * max_specific_capacity,
        voltage=lambda df: df.volts,
        direction='charge'
    )
)

# Create discharge curve (max capacity to max * efficiency)
discharge_end_capacity = max_specific_capacity * round_trip_efficiency

discharge_curve = (
    charge_curve
    .copy()
    .assign(specific_capacity = lambda x: -x["specific_capacity"] + x["specific_capacity"].max())
    .sort_values('specific_capacity', ascending=True)
    .assign(
        specific_capacity=lambda df: df.specific_capacity * round_trip_efficiency,
        direction='discharge'
    )
    .reset_index(drop=True)
)

# Combine charge and discharge curves (downsample to every 5th point)
half_cell = pd.concat([
    charge_curve[['specific_capacity', 'voltage', 'direction']].iloc[::20],
    discharge_curve[['specific_capacity', 'voltage', 'direction']].iloc[::20]
], ignore_index=True)

# Create AnodeMaterial
si = AnodeMaterial(
    name = 'Si (Vendor A)',
    reference = 'Li/Li+',
    specific_cost = 15.00,
    density = 2.33,
    specific_capacity_curves = half_cell,
    color='#8B4513'
)

_plot_exporter.save(
    si.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# SiGr

# Parameters
max_specific_capacity = 440  # mAh/g
round_trip_efficiency = 0.95  # 95% efficiency

# Create charge curve (0 to max capacity)
charge_curve = (
    pd.read_csv(
        '../local_data/active_materials/anode/SiGr (Vendor A - 440 mAh g).csv',
        names=['volts', 'soc'],
        skiprows=1
    ).assign(
        specific_capacity=lambda df: df.soc * max_specific_capacity,
        voltage=lambda df: df.volts,
        direction='charge'
    )
    .sort_values('specific_capacity', ascending=True)
)

# Create discharge curve (max capacity to max * efficiency)
discharge_end_capacity = max_specific_capacity * round_trip_efficiency

discharge_curve = (
    charge_curve
    .copy()
    .assign(specific_capacity = lambda x: -x["specific_capacity"] + x["specific_capacity"].max())
    .sort_values('specific_capacity', ascending=True)
    .assign(
        specific_capacity=lambda df: df.specific_capacity * round_trip_efficiency,
        direction='discharge'
    )
    .reset_index(drop=True)
)

# Combine charge and discharge curves
half_cell = pd.concat([
    charge_curve[['specific_capacity', 'voltage', 'direction']],
    discharge_curve[['specific_capacity', 'voltage', 'direction']]
], ignore_index=True)

# Create AnodeMaterial
sigr = AnodeMaterial(
    name = 'SiGr (Vendor A)',
    reference = 'Li/Li+',
    specific_cost = 15.00,
    density = 2.33,
    specific_capacity_curves = half_cell,
    color='#8B4513'
)

_plot_exporter.save(
    sigr.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# hc1

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Hard Carbon (Vendor A - 330 mAh g).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

hc1 = AnodeMaterial(
    name = 'Hard Carbon (Vendor A)',
    reference = 'Na/Na+',
    specific_cost = 4.5,
    density = 1.5,
    specific_capacity_curves = half_cell,
    color='#1a1a1a'
)

_plot_exporter.save(
    hc1.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)

_plot_exporter.save(
    px.line(half_cell, x='specific_capacity', y='voltage', color='direction'),
    'line',
)
# %%
# hc2

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Hard Carbon (Vendor B - 300 mAh g).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

hc2 = AnodeMaterial(
    name = 'Hard Carbon (Vendor B)',
    reference = 'Na/Na+',
    specific_cost = 4.5,
    density = 1.5,
    specific_capacity_curves = half_cell,
    color='#1a1a1a'
)

_plot_exporter.save(
    hc2.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# hc4

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Hard Carbon (Vendor D1 - 300 mAh g).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

hc4 = AnodeMaterial(
    name = 'Hard Carbon (Vendor D)',
    reference = 'Na/Na+',
    specific_cost = 4.5,
    density = 1.5,
    specific_capacity_curves = half_cell,
    color='#1a1a1a'
)

_plot_exporter.save(
    hc4.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# hc5

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Hard Carbon (Vendor D2 - 300 mAh g).csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

hc5 = AnodeMaterial(
    name = 'Hard Carbon (Vendor E)',
    reference = 'Na/Na+',
    specific_cost = 4.5,
    density = 1.5,
    specific_capacity_curves = half_cell,
    color='#1a1a1a'
)

_plot_exporter.save(
    hc5.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# lead

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Lead.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

pb = AnodeMaterial(
    name = 'Lead',
    reference = 'Na/Na+',
    specific_cost = 2.50,
    density = 11.340,
    specific_capacity_curves = half_cell,
    color='#6e7f80'
)

_plot_exporter.save(
    pb.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Synthetic Graphite

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Synthetic Graphite.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

sg = AnodeMaterial(
    name = 'Synthetic Graphite',
    reference = 'Li/Li+',
    specific_cost = 6.70,
    density = 2.25,
    specific_capacity_curves = half_cell,
    color='#6e7f80'
)

_plot_exporter.save(
    sg.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Tin

half_cell = (
    pd.read_csv(
        '../local_data/active_materials/anode/Tin.csv',
        names=['specific_capacity', 'voltage', 'direction', 'id'],
        skiprows=1
    ).drop(
        columns=['id']
    ).assign(
        direction = lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'),
    )
)

# px.line(half_cell, x='specific_capacity', y='voltage', markers=True, color='direction').show()

tn = AnodeMaterial(
    name = 'Tin',
    reference = 'Na/Na+',
    specific_cost = 2.50,
    density = 7.31,
    specific_capacity_curves = half_cell,
    color='#6e7f80'
)

_plot_exporter.save(
    tn.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Cited reference anodes (0.1.17)
#
# Each curve is written from its published source by a script beside its CSV in
# local_data/active_materials/anode/ (named <material>_from_<source>.py), which checks
# the source file's checksum and documents the construction. The lithiation is the
# half cell's discharge (CC_DChg), as in the anodes above. Densities and costs, and
# where they come from, are in each material's metadata notes. Each description says
# whether the curve carries the first-cycle loss of a fresh electrode: the engine reads
# the difference between a curve's lithiation and its delithiation as that loss. Since
# 0.1.18 a curve measured after formation carries a cited first coulombic efficiency
# instead (<MATERIAL>_FIRST_COULOMBIC_EFFICIENCY, beside its material): the engine
# lengthens the first lithiation to the delithiation divided by it, keeping the
# delithiation.


def read_half_cell(path):
    """A half-cell CSV of this repo: CC_DChg rows are the discharge, the rest the charge."""
    return (
        pd.read_csv(path, names=['specific_capacity', 'voltage', 'direction', 'id'], skiprows=1)
        .drop(columns=['id'])
        .assign(direction=lambda x: x['direction'].apply(lambda y: 'discharge' if y == 'CC_DChg' else 'charge'))
    )


# %%
# Graphite (Vianode): the HYDRA project's graphite (Schmitt et al. 2026, CC BY 4.0)

graphite_vianode = AnodeMaterial(
    name = 'Graphite (Vianode)',
    reference = 'Li/Li+',
    specific_cost = 6.70,
    density = 2.25,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/anode/Graphite (Vianode).csv'),
    color='#5d686a'
)

# First coulombic efficiency (%). The curve was measured after formation, and its source
# holds no half-cell first cycle, so the value is set consistent with that source's full
# cell: Schmitt et al. (2026), Sci. Data 13, 1793 (as the curve), whose 1 Ah graphite/LNMO
# cell gives (91.03 +- 0.18) % in its first cycle. That bounds this graphite's at about
# 92.5 % or more; how the cell's loss splits between the electrodes is a judgment. A
# typical value predicts more loss than that cell measured: 90.5 %, derived here from
# Geserer et al. (2026), J. Electrochem. Soc. 173, 190517, doi:10.1149/1945-7111/aea9d2,
# who report a 37.0 mAh/g first-cycle loss (2 wt % FEC) and balance cells with a 390 mAh/g
# lithiation capacity: (390 - 37.0) / 390.
GRAPHITE_VIANODE_FIRST_COULOMBIC_EFFICIENCY = 92.5
graphite_vianode.first_coulombic_efficiency = GRAPHITE_VIANODE_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['Graphite (Vianode)'] = {
    "description": (
        "Graphite from Vianode (the EU HYDRA project's negative electrode). A measured "
        "half-cell quasi-OCV lithiation to 0.01 V and delithiation to 1.5 V vs Li/Li+ at C/50, "
        "25 °C: 345.1 mAh/g in and 340.0 mAh/g out. Measured after formation, so a fresh "
        "electrode's first-cycle loss is not in the curve: a first coulombic efficiency of "
        "92.5 %, consistent with the HYDRA cell's own first cycle, is applied instead "
        "(Synthetic Graphite's curve loses 6.4 %)."
    ),
    "manufacturer": "Vianode",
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
        "18 mm discs of the HYDRA0 negative electrode (96 wt % graphite, 1 wt % Super C45, "
        "1.5 wt % CMC, 1.5 wt % SBR; 7.3 mg/cm2 of graphite) in a three-electrode EL-CELL "
        "against lithium with a lithium reference, 1.2 M LiPF6 in EC:EMC 3:7 with 0.5 wt % FEC, "
        "at 25 °C, after two C/5 formation cycles. The data set's quasi-OCP file "
        "(hydra0_lithium_graphite_qocv.bdf.csv, version 7; the paper cites version 6, whose "
        "file is identical): lithiation to 0.01 V and delithiation to 1.5 V at 0.128 mA (C/50, "
        "50 h per branch). Capacity per gram uses the paper's mean active loading times the "
        "disc area (18.6 mg). The readings are thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. "
        "First coulombic efficiency 92.5 %, consistent with its own source's full cell (the "
        "data set holds no half-cell first cycle): the paper's 1 Ah graphite/LNMO cell gives "
        "(91.03 +- 0.18) % in its first cycle, about 28 mAh lost per g of graphite, which "
        "bounds this graphite's at about 92.5 % or more. Caveat: how the cell's loss splits "
        "between its two electrodes is a judgment. A typical value predicts more loss than "
        "that cell measured: 90.5 %, derived here from Geserer et al. (2026), J. Electrochem. "
        "Soc. 173, 190517, doi:10.1149/1945-7111/aea9d2, who report a 37.0 mAh/g first-cycle "
        "loss for Resonac SMG-A5 graphite (LP57 with 2 wt % FEC, 0.1C, 25 °C) and balance cells "
        "with a 390 mAh/g lithiation capacity. "
        "The paper names the supplier but not the grade. Density 2.25 g/cm3 from the paper's "
        "Table 2; cost assumed equal to Synthetic Graphite's. Built by "
        "local_data/active_materials/anode/Graphite_from_HYDRA0.py in steer-opencell-data."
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
            "label": "First-cycle loss of another graphite: Geserer et al. (J. Electrochem. Soc., 2026)",
            "url": "https://doi.org/10.1149/1945-7111/aea9d2",
            "kind": "paper",
        },
    ],
}

_plot_exporter.save(
    graphite_vianode.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Si-graphite: two IntelLiGent electrodes in SINTEF's half-cell OCV data set
# (Flores et al. 2026, CC BY 4.0)

sigr500 = AnodeMaterial(
    name = 'SiGr 500 (IntelLiGent)',
    reference = 'Li/Li+',
    specific_cost = 15.00,
    density = 2.25,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/anode/SiGr 500 (IntelLiGent).csv'),
    color='#737c86'
)

MATERIAL_METADATA['SiGr 500 (IntelLiGent)'] = {
    "description": (
        "Silicon-graphite composite from the EU IntelLiGent project (batch AQ-1; theoretical "
        "capacity 510 mAh/g in the data set). A measured half-cell pseudo-OCV first lithiation "
        "and delithiation vs Li/Li+ at C/50 with 8 h rests, 0.01-1.0 V, room temperature: "
        "581.9 mAh/g in and 504.3 mAh/g out. The first cycle, so the first-cycle loss (13.3 %) "
        "is included."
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
        "SINTEF: 14 mm discs of an aqueous-processed Si-graphite electrode (batch AQ-1: "
        "90.77 wt % active, 4.7 mg/cm2, 74 µm) in R2032 coin cells against lithium at room "
        "temperature. The data set's p-OCV protocol (five cycles at C/50 with an 8 h rest at "
        "each cut-off): the first lithiation, from the fresh electrode's 2.86 V, and the first "
        "delithiation of cell sintef-silicongraphite-R2032-intelligent1-70e745. Capacity per "
        "gram uses the data set's active mass, 7.25 mg; later cycles give about 505 mAh/g. The "
        "readings are thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. The data set does not say "
        "how much silicon the electrode holds, or in what form. Delithiation stops at 1.0 V. "
        "No companion paper yet. Density assumed equal to graphite's 2.25 g/cm3; cost assumed "
        "equal to SiGr (Vendor A)'s. Built by "
        "local_data/active_materials/anode/SiGr_from_SINTEF.py in steer-opencell-data."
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
    sigr500.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)

sigr940 = AnodeMaterial(
    name = 'SiGr 940 (IntelLiGent)',
    reference = 'Li/Li+',
    specific_cost = 15.00,
    density = 2.25,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/anode/SiGr 940 (IntelLiGent).csv'),
    color='#888e98'
)

MATERIAL_METADATA['SiGr 940 (IntelLiGent)'] = {
    "description": (
        "Silicon-graphite composite with more silicon, from the EU IntelLiGent project (batch "
        "AQ-2; theoretical capacity 1150 mAh/g in the data set). A measured half-cell pseudo-OCV "
        "first lithiation and delithiation vs Li/Li+ at C/50 with 8 h rests, 0.01-1.0 V, room "
        "temperature: 1134.1 mAh/g in and 942.7 mAh/g out. The first cycle, so the first-cycle "
        "loss (16.9 %) is included."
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
        "SINTEF: 14 mm discs of an aqueous-processed Si-graphite electrode (batch AQ-2: "
        "86.94 wt % active, 1.9 mg/cm2, 51 µm) in R2032 coin cells against lithium at room "
        "temperature. The data set's p-OCV protocol (five cycles at C/50 with an 8 h rest at "
        "each cut-off): the first lithiation, from the fresh electrode's 3.0 V, and the first "
        "delithiation of cell sintef-silicongraphite-R2032-intelligent2-0cf06a. Capacity per "
        "gram uses the data set's active mass, 2.93 mg; later cycles give about 933 mAh/g. The "
        "readings are thinned to stay within 0.01 mAh/g or 0.1 mV of every reading. The data set does not say "
        "how much silicon the electrode holds, or in what form. A thin, lab-loaded electrode. "
        "Delithiation stops at 1.0 V. No companion paper yet. Density assumed equal to "
        "graphite's 2.25 g/cm3; cost assumed equal to SiGr (Vendor A)'s. Built by "
        "local_data/active_materials/anode/SiGr_from_SINTEF.py in steer-opencell-data."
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
    sigr940.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# TNO: lab-made TiNb2O7 (Son et al. 2025; data CC BY 4.0), measured down to 0.1 V. An
# anode formulation without a cut-off of its own takes the lowest its materials allow, so
# cells use the whole curve; the extrapolation window lets a formulation's cut-off stop it
# anywhere up to 1.1 V (TNO is usually cycled above 1.0 V).

tno = AnodeMaterial(
    name = 'TNO',
    reference = 'Li/Li+',
    specific_cost = 35.00,
    density = 4.34,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/anode/TNO.csv'),
    color='#cfc8b8',
    extrapolation_window=1.0
)

MATERIAL_METADATA['TNO'] = {
    "description": (
        "TNO (TiNb2O7, lab-made). A measured half-cell formation cycle vs Li/Li+ at C/20: "
        "lithiation from 2.1 V to 0.1 V and delithiation to 2.5 V, 307.3 mAh/g in and "
        "274.9 mAh/g out. The first cycle, so its first-cycle loss (10.5 %) is included. "
        "Cells use the whole curve, down to 0.1 V, though TNO is usually cycled above 1.0 V, "
        "where 226 mAh/g of the lithiation lies."
    ),
    "manufacturer": None,
    "year": 2025,
    "source_type": "literature",
    "citation": (
        "Son, Y., Jang, H., Wen, B., Jo, C., Groombridge, A. S., Boies, A., Kim, M. G., "
        "De Volder, M. (2025), \"Compositional study of Ti-Nb oxide (TiNb2O7, Ti2Nb10O29, "
        "Ti2Nb14O39, and TiNb24O62) anodes for high power Li ion batteries\", Journal of "
        "Materials Chemistry A 13, 9878-9885, doi:10.1039/d4ta08141b (CC BY 3.0). Data: "
        "De Volder, M. (2025), Apollo, University of Cambridge, doi:10.17863/CAM.116030 "
        "(CC BY 4.0)."
    ),
    "notes": (
        "University of Cambridge: lab-synthesised TiNb2O7 in coin cells against lithium, "
        "TiNb2O7 : CMC/SBR : Super-P 8:1:1 on Cu foil at 1.5-2.0 mg/cm2, 1.3 M LiPF6 in "
        "EC:EMC:DEC 3:5:2 with 10 wt % FEC, 0.1-2.5 V, tested in triplicate. The first C/20 "
        "formation cycle of the paper's Fig. 2a, from the data set's 'Raw Data Set "
        "(Figure).xlsx'. The text gives 278 mAh/g reversible at 88.1 % for that cycle; this "
        "curve gives 274.9 mAh/g at 89.5 %, so it is probably one of the three cells. "
        "226 mAh/g of its 307 mAh/g lithiation comes above 1.0 V. An anode formulation "
        "without a cut-off of its own takes the lowest its materials allow, so cells use the "
        "curve down to 0.1 V; its extrapolation window lets a formulation's cut-off stop it "
        "anywhere up to 1.1 V (at 1.0 V the engine gives 225.9 mAh/g in and out, with no "
        "first-cycle loss and a delithiation that starts at 1.19 V). Temperature not stated. "
        "Density 4.34 g/cm3, crystallographic (monoclinic C2/m). Cost a rough estimate from "
        "its niobium content (about 54 wt %); no market price is published. Built by "
        "local_data/active_materials/anode/TNO_from_Son2025.py in steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (J. Mater. Chem. A, 2025)",
            "url": "https://doi.org/10.1039/d4ta08141b",
            "kind": "paper",
        },
        {
            "label": "Paper (open access, PubMed Central)",
            "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11891643/",
            "kind": "paper",
        },
        {
            "label": "Data (Apollo, CC BY 4.0)",
            "url": "https://doi.org/10.17863/CAM.116030",
            "kind": "data",
        },
    ],
}

_plot_exporter.save(
    tno.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Nb18W16O93: lab-made niobium tungsten oxide (Griffith et al. 2018; data CC BY 4.0)

nbw = AnodeMaterial(
    name = 'Nb₁₈W₁₆O₉₃',
    reference = 'Li/Li+',
    specific_cost = 45.00,
    density = 5.7,
    specific_capacity_curves = read_half_cell('../local_data/active_materials/anode/Nb18W16O93.csv'),
    color='#bdb6a2'
)

# First coulombic efficiency (%). The curve is the third cycle, so a value estimated from
# its own source is applied: Griffith et al. (2018), Nature 559, 556, data on Apollo
# (doi:10.17863/CAM.25332), "Nb18W16O93 cycles1-5 VvsQ.txt": this curve's delithiation
# over the measured first lithiation, 217.75 / 226.22 mAh/g = 96.26 % (the first
# delithiation is not published).
NBW_FIRST_COULOMBIC_EFFICIENCY = 96.3
nbw.first_coulombic_efficiency = NBW_FIRST_COULOMBIC_EFFICIENCY

MATERIAL_METADATA['Nb₁₈W₁₆O₉₃'] = {
    "description": (
        "Niobium tungsten oxide Nb18W16O93 (lab-made), a high-rate anode. A measured "
        "half-cell lithiation to 1.0 V and delithiation to 3.0 V vs Li/Li+ at C/5: "
        "219.2 mAh/g in and 217.8 mAh/g out. The third cycle, measured after the first two, "
        "so a fresh electrode's first-cycle loss is not in the curve: a first coulombic "
        "efficiency of 96.3 % estimated from the same data (its first lithiation took "
        "226.2 mAh/g) is applied instead."
    ),
    "manufacturer": None,
    "year": 2018,
    "source_type": "literature",
    "citation": (
        "Griffith, K. J., Wiaderek, K. M., Cibin, G., Marbella, L. E., Grey, C. P. (2018), "
        "\"Niobium tungsten oxides for high-rate lithium-ion energy storage\", Nature 559, "
        "556-563, doi:10.1038/s41586-018-0347-0. Data: \"Supporting Data - Niobium Tungsten "
        "Oxides for High-rate Lithium-ion Energy Storage\", Apollo, University of Cambridge, "
        "doi:10.17863/CAM.25332 (CC BY 4.0)."
    ),
    "notes": (
        "University of Cambridge: lab-synthesised Nb18W16O93 in coin cells against lithium, "
        "1.0-3.0 V. The C/5 lithiation and delithiation from the data set's "
        "Electrochemistry.zip ('Nb-W-O vs LTO VvsQgravimetric.txt'); the lithiation matches "
        "cycle 3 of the cycling file, whose first cycle lithiated 226.2 mAh/g. First coulombic "
        "efficiency 96.3 %, an estimate from its own data: this curve's delithiation over the "
        "first lithiation of 'Nb18W16O93 cycles1-5 VvsQ.txt' (from the pristine 2.52 V to "
        "1.0 V), 217.75 / 226.22 mAh/g. Caveat: the first delithiation is not published, so "
        "the true value may lie anywhere from about 96.1 % to 97.6 %. C/5 is the "
        "slowest rate in the data. Temperature and loading are not in the data set, and the "
        "paper is paywalled (its accepted manuscript is on Apollo). Nb16W5O55, the paper's "
        "other oxide, was left out: its only full C/5 pair gives back more than it took. "
        "Density 5.7 g/cm3, a crystallographic estimate for its 1 x 3 x 1 tungsten-bronze cell "
        "(Z = 1). Cost a rough estimate from its niobium and tungsten content; no market price "
        "is published. Built by local_data/active_materials/anode/NbW_from_Griffith2018.py in "
        "steer-opencell-data."
    ),
    "links": [
        {
            "label": "Paper (Nature, 2018)",
            "url": "https://doi.org/10.1038/s41586-018-0347-0",
            "kind": "paper",
        },
        {
            "label": "Data (Apollo, CC BY 4.0)",
            "url": "https://doi.org/10.17863/CAM.25332",
            "kind": "data",
        },
        {
            "label": "Accepted manuscript (Apollo)",
            "url": "https://www.repository.cam.ac.uk/handle/1810/282820",
            "kind": "paper",
        },
    ],
}

_plot_exporter.save(
    nbw.plot_underlying_specific_capacity_curves(width=900, height=500),
    'plot_underlying_specific_capacity_curves',
)
# %%
# Metal foils, for cells built charged: a foil comes full of its metal, which the first
# discharge takes out. In an electrode it is the only material, with a porosity of 0.


def metal_foil(name, reference, specific_capacity, density, specific_cost):
    """A foil's half-cell sits at 0 V over its whole capacity (mAh/g)."""
    foil = AnodeMaterial(
        name = name,
        reference = reference,
        specific_cost = specific_cost,
        density = density,
        specific_capacity_curves = pd.DataFrame({
            'specific_capacity': [0, specific_capacity, specific_capacity, 0],
            'voltage': [0.0] * 4,
            'direction': ['charge', 'charge', 'discharge', 'discharge'],
        }),
        color='#B8C0CC'
    )
    foil.made_charged = True
    return foil


lithium = metal_foil('Lithium', 'Li/Li+', 3861, density=0.534, specific_cost=100.00)

MATERIAL_METADATA['Lithium'] = {
    "description": (
        "Lithium metal foil, for cells built charged: it brings the lithium that a sulfur "
        "cathode lacks. Use it as the anode's only material, with a porosity of 0; each µm of "
        "foil is 0.0534 mg/cm2 of mass loading, and holds 0.206 mAh/cm2."
    ),
    "notes": (
        "A flat half-cell at 0 V. Capacity 3861 mAh/g (Faraday's law) and density 0.534 g/cm3. "
        "Cost $100/kg, an estimate for the metal as an ingot: battery-grade thin foil costs far "
        "more, and no published price for it was found."
    ),
}

sodium = metal_foil('Sodium', 'Na/Na+', 1166, density=0.968, specific_cost=3.00)

MATERIAL_METADATA['Sodium'] = {
    "description": (
        "Sodium metal foil, for cells built charged: it brings the sodium that a cathode made "
        "without it lacks. Use it as the anode's only material, with a porosity of 0; each µm of "
        "foil is 0.0968 mg/cm2 of mass loading, and holds 0.113 mAh/cm2."
    ),
    "notes": (
        "A flat half-cell at 0 V. Capacity 1166 mAh/g (Faraday's law) and density 0.968 g/cm3. "
        "Cost $3/kg, from Chinese trade-press prices of industrial sodium metal in 2024, good "
        "to about 40 %; not the price of a foil."
    ),
}

# %%
materials = [
    hc1, hc2, hc4, hc5, pb, sg, tn, si, sigr,
    graphite_vianode, sigr500, sigr940, tno, nbw, lithium, sodium
]

for material in materials:
    material.expansion_coefficient = EXPANSION_COEFFICIENTS[material.name]["value"]

pickled_materials = [m.serialize() for m in materials]
# %%

db.insert_data(table_name='anode_materials', data=pd.DataFrame({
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
db.get_anode_materials(most_recent=True)
