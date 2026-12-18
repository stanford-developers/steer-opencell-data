# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
import steer_opencell_design as ocd
# %%
# User Inputs

####################

table_name = 'cell_references'
cell_name = "NMC811 Anode-Free LLZO Pouch Cell"

#####################
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
# An oxide solid-separator, anode-free cell (steer-opencell-ssb-framework's D3
# archetype, the architecture of solid_state_cells/QSE_5B.py): an NMC811 cathode whose
# pores hold a liquid catholyte, a dense freestanding LLZO separator, and a bare
# copper collector on which the lithium plates on the first charge. Liquid in the
# cathode and a solid separator make it a hybrid cell. Same footprint and cathode
# areal loading as the NMC811 Anode-Free Sulfide Pouch Cell, so the two compare
# directly. Needs steer-opencell-design 1.7.0 or later.

# set some standard materials

llzo = ocd.SolidElectrolyte.from_database("LLZO")
carbon_black = ocd.ConductiveAdditive.from_database("Super P")
binder = ocd.Binder.from_database("PVDF")
prismatic_material = ocd.PrismaticContainerMaterial.from_database("Steel")
# %%
# Create the cathode: NMC811 97 / PVDF 1.5 / Super P 1.5 (the D3 archetype's), at the
# sulfide pouch's NMC811 areal loading (22.5 mg/cm2 of active material)

cathode_current_collector_material = ocd.CurrentCollectorMaterial.from_database('Aluminum')

cathode_current_collector = ocd.PunchedCurrentCollector(
    material=cathode_current_collector_material,
    width=300,
    height=280,
    tab_height=30,
    tab_position=70,
    tab_width=80,
    thickness=12,
)

cathode_active_material = ocd.CathodeMaterial.from_database("NMC811")

cathode_formulation = ocd.CathodeFormulation(
    active_materials={cathode_active_material: 97},
    binders={binder: 1.5},
    conductive_additives={carbon_black: 1.5},
)

my_cathode = ocd.Cathode(
    formulation=cathode_formulation,
    current_collector=cathode_current_collector,
    mass_loading=22.5 / 0.97,
    calender_density=3.4,
)
# %%
# Create the anode: a bare copper collector (formulation=None), no interlayer

anode_current_collector_material = ocd.CurrentCollectorMaterial.from_database("Copper")

anode_current_collector = ocd.PunchedCurrentCollector(
    material=anode_current_collector_material,
    width=304,
    height=284,
    tab_height=30,
    tab_position=234,
    tab_width=80,
    thickness=10,
)

my_anode = ocd.Anode(
    formulation=None,
    current_collector=anode_current_collector,
)
# %%
# create the layup: a dense, freestanding 20 um LLZO separator, 1 mm beyond the
# anode on every side (the D3 archetype's overhang)

separator = ocd.SolidElectrolyteSeparator(
    solid_electrolytes={llzo: 100},
    thickness=20,
    porosity=0,
    deposition="freestanding",
    width=306,
    length=286,
)

my_layup = ocd.MonoLayer(
    cathode=my_cathode,
    anode=my_anode,
    separator=separator,
)

_plot_exporter.save(
    my_layup.plot_top_down_view(),
    'plot_top_down_view',
)
# %%
# create the stack assembly (a Z-fold cannot fold a solid-electrolyte separator)

my_stack = ocd.PunchedStack(
    layup=my_layup,
    n_layers=25,
)

_plot_exporter.save(
    my_stack.plot_side_view(),
    'plot_side_view',
)
# %%
# make the encapsulation

top_laminate = ocd.LaminateSheet(
    areal_cost=0.06,
    density=1.4,
    thickness=80
)

bottom_laminate = ocd.LaminateSheet(
    areal_cost=0.06,
    density=1.4,
    thickness=80
)

cathode_terminal_connector = ocd.PouchTerminal(
    material=prismatic_material,
    width=50,
    length=10,
    thickness=1
)

anode_terminal_connector = ocd.PouchTerminal(
    material=prismatic_material,
    width=50,
    length=10,
    thickness=1
)

encapsulation = ocd.PouchEncapsulation(
    top_laminate=top_laminate,
    bottom_laminate=bottom_laminate,
    cathode_terminal=cathode_terminal_connector,
    anode_terminal=anode_terminal_connector
)
# %%
# the catholyte: it fills the cathode's pores only (the dense separator and the bare
# anode have none), so no overfill. Density and price are the D3 archetype's.

catholyte = ocd.Electrolyte(
    name="1M LiPF6 in EC:EMC (catholyte)",
    density=1.18,
    specific_cost=4.1,
    color="#FFBE55"
)
# %%
# make the cell

cell = ocd.PouchCell(
    reference_electrode_assembly=my_stack,
    electrolyte=catholyte,
    electrolyte_overfill=0,
    encapsulation=encapsulation,
    n_electrode_assembly=1,
    clipped_tab_length=10,
    name=cell_name,
    operating_voltage_window=(2.5, 4.2),
)

assert cell.electrolyte_system == "hybrid", cell.ionic_pathway
assert cell.ionic_pathway_complete, cell.ionic_pathway

_plot_exporter.save(
    cell.plot_side_view(),
    'plot_side_view',
)

_plot_exporter.save(
    cell.plot_top_down_view(),
    'plot_top_down_view',
)
# %%
_plot_exporter.save(
    cell.plot_mass_breakdown(width=800, height=800),
    'plot_mass_breakdown',
)
# %%
_plot_exporter.save(
    cell.plot_cost_breakdown(width=800, height=800),
    'plot_cost_breakdown',
)
# %%
_plot_exporter.save(
    cell.plot_capacity_curve(width=1300, height=800),
    'plot_capacity_curve',
)
# %%
print(f"Ionic pathway: {cell.ionic_pathway}")
print(f"Cathode porosity (%): {my_stack.layup.cathode.porosity}")
print(f"Cost ($): {cell.cost}")
print(f"Mass (g): {cell.mass}")
print(f"Energy Density (Wh/L): {cell.volumetric_energy}")
print(f"Energy (Wh): {cell.energy}")
print(f"Energy Density (Wh/kg): {cell.specific_energy}")
print(f"Normalized Cost ($/kWh): {cell.cost_per_energy}")
# %%
import pandas as pd
import datetime as dt
from steer_opencell_design import __version__


db = DataManager()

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
}))

db.get_data(table_name)
# %%
size_mb = len(cell.serialize()) / (1024 ** 2)
print(f"{size_mb:.2f} MB")
