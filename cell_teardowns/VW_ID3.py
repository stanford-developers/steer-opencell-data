# %%
# ============================================================================
# TEARDOWN METADATA
# ----------------------------------------------------------------------------
# Shown in OpenCell's info modal for this cell (/cell-loader/teardowns/<slug>)
# and uploaded with it. Fields and rules: steer_opencell_data/teardown_metadata.py.
# An upload keeps what admins have edited in the app unless it is run with
# --metadata override. Use None for anything not known yet.
# ============================================================================
METADATA = {
    "description": (
        "The Volkswagen ID.3's automotive pouch cell, rated 78 Ah: a stack of 18 "
        "double-sided NMC (Ni 0.65, Mn 0.20, Co 0.15) cathodes and 19 double-sided "
        "graphite anodes, with 38 cut separator sheets."
    ),
    "manufacturer": None,
    "model": "Volkswagen ID.3 pouch cell",
    "year": None,
    "source_type": "literature",
    "performed_by": "F. J. Günter and N. Wassiliadis, Technical University of Munich",
    "teardown_date": "Published March 2022",
    "citation": (
        "Günter, F. J. and Wassiliadis, N. (2022), \"State of the Art of "
        "Lithium-Ion Pouch Cells in Automotive Applications: Cell Teardown and "
        "Characterization\", J. Electrochem. Soc. 169 030515."
    ),
    "notes": (
        "The paper does not name the cell maker (Volkswagen builds the car). Modelled with NMC622, the database's "
        "closest cathode to NMC 65/20/15, scaled to the measured energy; the electrode "
        "recipes, separator material and electrolyte are not reported and are assumed. "
        "Both tabs sit on one edge of the stack here; the cell has them at opposite ends."
    ),
    "links": [
        {
            "label": "Paper (J. Electrochem. Soc.)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/ac4e11",
            "kind": "paper",
        },
    ],
}
SLUG = None  # URL slug; None derives it from cell_name
# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_data.teardown_metadata import TEARDOWN_COLUMNS, teardown_columns
import steer_opencell_design as ocd
# %%
# User Inputs
#
# Sources: Günter and Wassiliadis (2022), J. Electrochem. Soc. 169 030515 (GW below), Table A·I
# (electrodes), Table A·II (separator, pouch), Table A·III (masses), Fig. 6c (balancing).
# Measured at C/50 and 20 °C: 79.9 Ah, 295.4 Wh, 1101.4 g (rated 78 Ah), 2.5-4.2 V.
# GW also report an N/P ratio of 1.04 (Table A·I, 5.23 / 5.02 mAh/cm2); only the cathode is
# calibrated here, so the model's N/P (about 1.3, from the database's graphite) is higher.

####################

table_name = 'teardowns'
cell_name = "VW ID.3"

####################
# %%
# Get materials from the database
cathode_current_collector_material = ocd.CurrentCollectorMaterial.from_database('Aluminum')
anode_current_collector_material = ocd.CurrentCollectorMaterial.from_database('Copper')
conductive_additive = ocd.ConductiveAdditive.from_database("Super P")
pvdf = ocd.Binder.from_database("PVDF")
cmc = ocd.Binder.from_database("CMC")
sbr = ocd.Binder.from_database("SBR")
# GW: separator material not reported; its apparent density (1.19 g/cm3) suggests a coated film
separator_material = ocd.SeparatorMaterial.from_database("Ceramic-coated PE")
aluminum = ocd.PrismaticContainerMaterial.from_database('Aluminum')
copper = ocd.PrismaticContainerMaterial.from_database('Copper')
# %%
# Create the cathode
# GW Table A·I: coated area 9.5 x 51 cm on 14 um Al, 18 sheets, each double-sided. The
# sheet is cut to the coated footprint plus an uncoated tab connection about 8 mm long (the
# +0.8 cm coating gap, p. 6) and 45.0-45.7 mm wide (0.63-0.64 mm2 over 14 um, pp. 7 and 9).
# With both tabs on one edge (see the notes) the engine keeps 5 mm between them and 1 mm
# from the foil edges, which leaves 89 mm for the two: each is 44.4 mm wide here.
cathode_current_collector = ocd.PunchedCurrentCollector(
    material=cathode_current_collector_material,
    width=95,
    height=510,
    tab_width=44.4,
    tab_height=8,
    tab_position=23.2,
    thickness=14,
)

# GW: LiNi0.65Mn0.2Co0.15O2 (ICP-AES); the database's closest cathode is NMC622, scaled
# below so the cell gives the measured 295.4 Wh (CATHODE_SCALING_PERCENTAGE).
CATHODE_SCALING_PERCENTAGE = 2.28
cathode_active_material = ocd.CathodeMaterial.from_database("NMC622")
cathode_active_material.irreversible_specific_capacity_scaling_percentage = CATHODE_SCALING_PERCENTAGE

# GW: the recipe is not reported; a typical automotive NMC recipe is assumed
cathode_formulation = ocd.CathodeFormulation(
    active_materials={cathode_active_material: 96},
    binders={pvdf: 2},
    conductive_additives={conductive_additive: 2},
)

# GW Table A·I: 27.9 mg/cm2 per side (with dried electrolyte residue), 87.3 um per side,
# so 3.20 g/cm3
my_cathode = ocd.Cathode(
    formulation=cathode_formulation,
    current_collector=cathode_current_collector,
    mass_loading=27.9,
    calender_density=3.20,
)
# %%
# Create the anode
# GW Table A·I: coated area 9.7 x 51.2 cm on 12 um Cu, 19 sheets, each double-sided, 1 mm
# beyond the cathode on every edge; the tab connection is 45.0 mm wide (0.54 mm2 over
# 12 um), 44.4 mm here (see the cathode). Both tabs sit on the top edge, side by side.
# GW are inconsistent on this foil: 12 um is stated, but its weighed mass (64.6 g, Table
# A·III) implies about 8 um; the stated thickness is used.
anode_current_collector = ocd.PunchedCurrentCollector(
    material=anode_current_collector_material,
    width=97,
    height=512,
    tab_width=44.4,
    tab_height=8,
    tab_position=73.8,
    thickness=12,
)

anode_active_material = ocd.AnodeMaterial.from_database("Synthetic Graphite")

# GW: graphite flakes, no silicon (< 0.05 wt%); synthetic graphite and the recipe are not
# reported, a typical water-based graphite recipe is assumed
anode_formulation = ocd.AnodeFormulation(
    active_materials={anode_active_material: 96},
    binders={cmc: 1.5, sbr: 1.5},
    conductive_additives={conductive_additive: 1},
)

# GW Table A·I: 18.1 mg/cm2 per side, 115.3 um per side, so 1.57 g/cm3
my_anode = ocd.Anode(
    formulation=anode_formulation,
    current_collector=anode_current_collector,
    mass_loading=18.1,
    calender_density=1.57,
)
# %%
# make the layup and the stack
# GW Table A·II: 38 cut separator sheets, 17.6 um, 10 x 51.7 cm, each laminated to an
# electrode (no Z-fold): S-A-S-C ... C-S-A-S
separator = ocd.Separator(
    material=separator_material,
    thickness=17.6,
    width=100,
    length=517,
)

my_layup = ocd.MonoLayer(
    cathode=my_cathode,
    anode=my_anode,
    separator=separator,
)

# 18 cathodes, 19 anodes
my_stack = ocd.PunchedStack(
    layup=my_layup,
    n_layers=18,
)
# %%
# create the electrolyte and the pouch
# GW: the composition is not reported; 75.1 g evaporated from the cell (a lower bound). The
# pores are filled here; density and cost are assumed.
my_electrolyte = ocd.Electrolyte(
    name="Electrolyte (composition not reported)",
    density=1.2,
    specific_cost=2.5,
    color="#FF9D00",
)

# GW Table A·II: deep-drawn aluminium composite, 144 um, two layers. Density and cost are
# assumed: GW's 50.9 g of packaging (Table A·III) would need about 3 g/cm3, more than an
# aluminium laminate can weigh.
top_laminate = ocd.LaminateSheet(
    areal_cost=0.06,
    density=1.6,
    thickness=144,
)

bottom_laminate = ocd.LaminateSheet(
    areal_cost=0.06,
    density=1.6,
    thickness=144,
)

# GW Table A·I: tabs 4.5 x 4 cm, 22.5 mm2 in cross-section (0.5 mm thick); Al on the
# cathode, Ni-plated Cu on the anode. Whole, they weigh about 2.4 g (Al) and 8.1 g (Cu);
# GW weighed 1.4 g and 2.3 g, probably cut pieces.
cathode_terminal = ocd.PouchTerminal(
    material=aluminum,
    width=45,
    length=40,
    thickness=0.5,
)

anode_terminal = ocd.PouchTerminal(
    material=copper,
    width=45,
    length=40,
    thickness=0.5,
)

my_encapsulation = ocd.PouchEncapsulation(
    top_laminate=top_laminate,
    bottom_laminate=bottom_laminate,
    cathode_terminal=cathode_terminal,
    anode_terminal=anode_terminal,
)
# %%
ELECTROLYTE_OVERFILL = 0

# GW p. 7 and Table A·II: sealed only at the two tab ends, 53.5 cm long; the long sides are
# folded (0.1 mm, the engine's least). The clipped tab length is assumed.
cell = ocd.PouchCell(
    reference_electrode_assembly=my_stack,
    encapsulation=my_encapsulation,
    electrolyte=my_electrolyte,
    electrolyte_overfill=ELECTROLYTE_OVERFILL,
    n_electrode_assembly=1,
    clipped_tab_length=8,
    side_seal_thickness=0.1,
    top_seal_thickness=8,
    bottom_seal_thickness=8,
    operating_voltage_window=(2.5, 4.2),
    name=cell_name,
)
# %%
_plot_exporter.save(
    cell.plot_mass_breakdown(),
    'plot_mass_breakdown',
)
# %%
_plot_exporter.save(
    cell.plot_capacity_curve(height=800, width=1000),
    'plot_capacity_curve',
)
# %%
print(f"Capacity (Ah): {cell.reversible_capacity}")
print(f"Energy (Wh): {cell.energy}")
print(f"Mass (g): {cell.mass}")
# %%
import pandas as pd
import datetime as dt
from steer_opencell_design import __version__


db = DataManager()

db.ensure_columns(table_name, TEARDOWN_COLUMNS)
db.remove_data(table_name=table_name, condition=f"name = '{cell.name}'")

# insert the cell into the database
db.insert_data(table_name=table_name, data=pd.DataFrame({
    'name': [cell.name],
    'object': [cell.serialize()],
    'form_factor': [cell.form_factor],
    'internal_construction': [cell.internal_construction],
    'date_created': [dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
    'version': [__version__],
    'chemistry': [cell.reference_chemistry],
    'electrolyte_system': [cell.electrolyte_system],
    **teardown_columns(METADATA, SLUG, cell_name)
}))

db.get_data(table_name)
# %%
cell = ocd.PouchCell.from_database(name=cell_name, table_name=table_name)
