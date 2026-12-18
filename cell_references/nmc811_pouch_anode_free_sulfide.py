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
cell_name = "NMC811 Anode-Free Sulfide Pouch Cell"

#####################
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
# A sulfide (argyrodite) solid-state cell with an anode-free anode: a composite
# NMC811 | Li6PS5Cl cathode, a Li6PS5Cl separator coated on the cathode, and a bare
# copper collector with an Ag-C nucleation layer, on which the lithium plates on
# the first charge. No liquid electrolyte. Needs steer-opencell-design 1.7.0 or later.
# Same footprint as the NMC811 Stacked Pouch Cell, so the two compare directly.

# set some standard materials

solid_electrolyte = ocd.SolidElectrolyte.from_database("Li6PS5Cl")
silver = ocd.InterlayerMaterial.from_database("Silver")
carbon_fibers = ocd.ConductiveAdditive.from_database("Vapor Grown Carbon Fibers")
carbon_black = ocd.ConductiveAdditive.from_database("Super P")
sulfide_binder = ocd.Binder.from_database("SBR")       # solvent-processed, sulfide-compatible
interlayer_binder = ocd.Binder.from_database("PVDF")   # the Ag-C layer is made apart from the sulfide
prismatic_material = ocd.PrismaticContainerMaterial.from_database("Steel")
# %%
# Create the cathode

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
    active_materials={cathode_active_material: 75},
    solid_electrolytes={solid_electrolyte: 22},
    conductive_additives={carbon_fibers: 2},
    binders={sulfide_binder: 1},
)

my_cathode = ocd.Cathode(
    formulation=cathode_formulation,
    current_collector=cathode_current_collector,
    mass_loading=30,
    porosity=8,
)
# %%
# Create the anode: a bare copper collector (formulation=None) with an Ag-C interlayer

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

interlayer = ocd.Interlayer(
    materials={silver: 25, carbon_black: 68, interlayer_binder: 7},
    thickness=10,
    porosity=40,
)

my_anode = ocd.Anode(
    formulation=None,
    current_collector=anode_current_collector,
    interlayer=interlayer,
)
# %%
# create the layup: a solid-electrolyte separator coated on the cathode

separator = ocd.SolidElectrolyteSeparator(
    solid_electrolytes={solid_electrolyte: 97},
    binders={sulfide_binder: 3},
    thickness=30,
    porosity=5,
    deposition="coated_on_cathode",
    width=300,   # the cathode's width and height: coated on the cathode, it covers it
    length=280,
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
# make the cell: no liquid electrolyte

cell = ocd.PouchCell(
    reference_electrode_assembly=my_stack,
    electrolyte=None,
    encapsulation=encapsulation,
    n_electrode_assembly=1,
    clipped_tab_length=10,
    name=cell_name,
    operating_voltage_window=(2.5, 4.2),
)

assert cell.electrolyte_system == "solid", cell.ionic_pathway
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
