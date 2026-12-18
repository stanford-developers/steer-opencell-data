# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_data.material_metadata import material_metadata_json
from steer_opencell_design import CathodeMaterial
from steer_materials import __version__
import pandas as pd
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
# material): fields and rules in steer_opencell_data/material_metadata.py. A
# material missing here has no metadata.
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
# The high-nickel NCA of Molicel's INR21700-P45B: an equilibrium half-cell curve built
# from the positive-electrode OCP that Dickinson et al. (2026) publish with their
# parameter set. NCA.csv is written by
# local_data/active_materials/cathode/NCA_from_BPX.py, which documents the
# construction. Density is the paper's solid density (Table II); the cost is assumed
# equal to NMC811's.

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

MATERIAL_METADATA['NCA'] = {
    "description": (
        "High-nickel NCA (candidate stoichiometry LiNi0.9Co0.08Al0.02O2) from Molicel's "
        "INR21700-P45B cell. An equilibrium half-cell curve vs Li/Li+ built from the "
        "positive-electrode open-circuit potential that the paper publishes: 220.0 mAh/g "
        "on charge from 3.00 V to 4.30 V. The discharge retraces it to the paper's "
        "full-cell lithiation at SOC = 0, giving 203.4 mAh/g to 2.50 V; against lithium "
        "metal the measured potential is reversible."
    ),
    "manufacturer": None,
    "year": 2026,
    "source_type": "literature",
    "citation": (
        "Dickinson, E. J. F., Zor, C., Lukow, K., O'Regan, K., White, G. (2026), "
        "\"Physics-Based Parameterization of a High-Power Silicon–Graphite Lithium-Ion "
        "Battery: Electrochemical Model of the Molicel P45B Cell\", J. Electrochem. Soc. "
        "173 190507. doi:10.1149/1945-7111/aea1c1"
    ),
    "notes": (
        "The authors fitted the OCP to C/30 pseudo-OCV half-cell data of electrodes "
        "harvested from the cell (25 °C); this curve uses their BPX parameter set "
        "(supplementary data) with 278.9 mAh/g per unit of lithiation (Table II). The "
        "discharge stops at the paper's full-cell lithiation at SOC = 0 (0.937), a "
        "lithium-inventory limit used here as the material's first-cycle loss (92.5 % "
        "efficiency); the final drop to 2.50 V over 1 mAh/g is assumed. No hysteresis. "
        "Density 4.74 g/cm3 (Table II); cost assumed equal to NMC811's. Built by "
        "local_data/active_materials/cathode/NCA_from_BPX.py in steer-opencell-data. The "
        "paper and its supplementary data are CC BY-NC-ND 4.0."
    ),
    "links": [
        {
            "label": "Paper (J. Electrochem. Soc.)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/aea1c1",
            "kind": "paper",
        },
        {
            "label": "Supplementary data (BPX parameter set)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/aea1c1/data",
            "kind": "data",
        },
        {
            "label": "Licence of the paper and data (CC BY-NC-ND 4.0)",
            "url": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
            "kind": "other",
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
    li2s
]

pickled_materials = [m.serialize() for m in materials]
# %%

db.insert_data(table_name='cathode_materials', data=pd.DataFrame({
    'name': [m.name for m in materials],
    'object': pickled_materials,
    'date': [m.last_updated for m in materials],
    'version': [__version__ for m in materials],
    'reference': [m.reference for m in materials],
    'metadata': [material_metadata_json(MATERIAL_METADATA.get(m.name)) for m in materials]
}))
# %%
db.get_cathode_materials(most_recent=False)
# %%
db.get_cathode_materials(most_recent=True)
