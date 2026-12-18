# %%
from steer_opencell_data.script_utils import build_plot_exporter

_plot_exporter = build_plot_exporter(__file__)
# %%
from steer_opencell_data.DataManager import DataManager
import steer_opencell_design as ocd
from steer_opencell_design.Constructions.Layups.Base import NPRatioControlMode
# %%
# User Inputs

####################

table_name = 'cell_references'
cell_name = "NMC811 Si-Composite Sulfide Cylindrical Cell"

#####################
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
# A wound sulfide (argyrodite) solid-state cell in a 4680 can: a composite NMC811 |
# Li6PS5Cl cathode, a composite silicon | Li6PS5Cl anode, and two freestanding
# Li6PS5Cl separator sheets wound with them (a sheet coated on the cathode cannot
# separate both faces of a wound electrode). Tabless collectors, as the LFP
# Cylindrical Tabless Cell's. No liquid electrolyte. Needs steer-opencell-design
# 1.7.0 or later.

# set some standard materials

solid_electrolyte = ocd.SolidElectrolyte.from_database("Li6PS5Cl")
carbon_fibers = ocd.ConductiveAdditive.from_database("Vapor Grown Carbon Fibers")
sulfide_binder = ocd.Binder.from_database("SBR")       # solvent-processed, sulfide-compatible
insulation = ocd.InsulationMaterial.from_database("Aluminium Oxide, 95%")
tape_material = ocd.TapeMaterial.from_database("Kapton")
prismatic_material = ocd.PrismaticContainerMaterial.from_database("Aluminum")

# the electrode length that fills a 46 mm can
electrode_length = 5800
# %%
# Create the cathode

cathode_current_collector = ocd.TablessCurrentCollector(
    material=ocd.CurrentCollectorMaterial.from_database('Aluminum'),
    width=66.5,
    length=electrode_length,
    coated_width=61.5,
    insulation_width=2.5,
    thickness=13.5,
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
    mass_loading=25,
    porosity=8,
    insulation_material=insulation,
    insulation_thickness=3,
)
# %%
# Create the anode: a silicon | argyrodite composite, with carbon fibres for the
# electrons; sized below to an N/P ratio of 1.1

anode_current_collector = ocd.TablessCurrentCollector(
    material=ocd.CurrentCollectorMaterial.from_database('Copper'),
    width=69.5,
    length=electrode_length + 50,
    coated_width=64.5,
    insulation_width=2.5,
    thickness=8,
)

anode_active_material = ocd.AnodeMaterial.from_database("Si (Vendor A)")

anode_formulation = ocd.AnodeFormulation(
    active_materials={anode_active_material: 60},
    solid_electrolytes={solid_electrolyte: 30},
    conductive_additives={carbon_fibers: 7},
    binders={sulfide_binder: 3},
)

my_anode = ocd.Anode(
    formulation=anode_formulation,
    current_collector=anode_current_collector,
    mass_loading=3,
    porosity=10,
    insulation_material=insulation,
    insulation_thickness=3,
)
# %%
# create the layup: two freestanding solid-electrolyte separator sheets

separator_inputs = dict(
    solid_electrolytes={solid_electrolyte: 97},
    binders={sulfide_binder: 3},
    thickness=30,
    porosity=5,
    deposition="freestanding",
    width=66.5,
    length=electrode_length + 400,
)

my_layup = ocd.Laminate(
    anode=my_anode,
    cathode=my_cathode,
    top_separator=ocd.SolidElectrolyteSeparator(**separator_inputs),
    bottom_separator=ocd.SolidElectrolyteSeparator(**separator_inputs),
)

# size the anode against the cathode, then hand the N/P back to the usual mode
my_layup.np_ratio_control_mode = NPRatioControlMode.FIXED_CATHODE
my_layup.np_ratio = 1.1
my_layup.np_ratio_control_mode = NPRatioControlMode.FIXED_ANODE

_plot_exporter.save(
    my_layup.plot_top_down_view(),
    'plot_top_down_view',
)
# %%
# create the jellyroll assembly

mandrel = ocd.RoundMandrel(
    diameter=5,
    length=100,
)

tape = ocd.Tape(
    material=tape_material,
    thickness=30,
    width=66.5,
)

my_jellyroll = ocd.WoundJellyRoll(
    laminate=my_layup,
    mandrel=mandrel,
    tape=tape,
    additional_tape_wraps=3,
    collector_tab_crumple_factor=50,
)
# %%
# make the encapsulation

cathode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=prismatic_material,
    radius=16,
    thickness=3,
    fill_factor=0.7,
)

anode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=prismatic_material,
    radius=16,
    thickness=3,
    fill_factor=0.7,
)

lid_assembly = ocd.CylindricalLidAssembly(
    material=prismatic_material,
    thickness=6,
    fill_factor=0.7,
)

canister = ocd.CylindricalCanister(
    material=prismatic_material,
    outer_radius=my_jellyroll.radius + 0.3,
    wall_thickness=0.2,
    height=my_jellyroll.total_height + lid_assembly.thickness + cathode_terminal_connector.thickness + anode_terminal_connector.thickness,
)

container = ocd.CylindricalEncapsulation(
    canister=canister,
    lid_assembly=lid_assembly,
    cathode_terminal_connector=cathode_terminal_connector,
    anode_terminal_connector=anode_terminal_connector,
)
# %%
# make the cell: no liquid electrolyte

cell = ocd.CylindricalCell(
    reference_electrode_assembly=my_jellyroll,
    encapsulation=container,
    electrolyte=None,
    operating_voltage_window=(2.5, 4.2),
    name=cell_name,
)

assert cell.electrolyte_system == "solid", cell.ionic_pathway
assert cell.ionic_pathway_complete, cell.ionic_pathway
# %%
_plot_exporter.save(
    cell.plot_cross_section(height=1200, width=1200),
    'plot_cross_section',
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
print(f"Diameter (mm): {2 * canister.outer_radius:.1f}, height (mm): {canister.height:.1f}")
print(f"Anode: {cell.reference_electrode_assembly.layup.anode.mass_loading:.2f} mg/cm2, N/P {cell.reference_electrode_assembly.layup.np_ratio:.3f}")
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

db.create_table(
    table_name=table_name,
    columns={
        'name': 'TEXT',
        'object': 'TEXT',
        'form_factor': 'TEXT',
        'internal_construction': 'TEXT',
        'date_created': 'TEXT',
        'version': 'TEXT',
        'chemistry': 'TEXT',
        'electrolyte_system': 'TEXT',
    }
)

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
