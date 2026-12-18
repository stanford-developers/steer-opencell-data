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
        "Molicel's high-power 21700 cell, rated 4.5 Ah: a wound jelly roll of an NCA "
        "cathode and a graphite-SiOx anode (5.7 wt% SiOx), with two welded cathode tabs "
        "and three welded anode tabs."
    ),
    "manufacturer": "Molicel",
    "model": "INR21700-P45B",
    "year": None,
    "source_type": "literature",
    "performed_by": "Dickinson, Zor, Lukow, O'Regan and White",
    "teardown_date": "Published 2026",
    "citation": (
        "Dickinson, E. J. F., Zor, C., Lukow, K., O'Regan, K., White, G. (2026), "
        "\"Physics-Based Parameterization of a High-Power Silicon-Graphite Lithium-Ion "
        "Battery: Electrochemical Model of the Molicel P45B Cell\", J. Electrochem. Soc. "
        "173 190507."
    ),
    "notes": (
        "NCA is not in the database: the cathode is modelled with NMC811, scaled to the "
        "cell's rated 4.5 Ah. The 5.7 wt% SiOx is modelled as silicon scaled to the "
        "paper's 1400 mAh/g. Tab sizes are chosen to match the weighed tab masses; the "
        "separator material, electrolyte and can wall are not reported and are assumed."
    ),
    "links": [
        {
            "label": "Paper (J. Electrochem. Soc.)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/aea1c1",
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
# Sources: Dickinson et al. (2026), J. Electrochem. Soc. 173 190507 (D26 below): Table I
# (electrode geometry and loadings), Table II (compositions, porosities), supplementary
# Fig. S4 (coated segments and tabs), Tables S1-S3 (masses). Cell: 4.5 Ah rated,
# 2.5-4.2 V, 66.73 g, 21.11 mm x 70.04 mm.

####################

table_name = 'teardowns'
cell_name = "Molicel P45B"

####################
# %%
# Get materials from the database
aluminum_foil = ocd.CurrentCollectorMaterial.from_database('Aluminum')
copper_foil = ocd.CurrentCollectorMaterial.from_database('Copper')
carbon = ocd.ConductiveAdditive.from_database("Super P")
pvdf = ocd.Binder.from_database("PVDF")
cmc = ocd.Binder.from_database("CMC")
sbr = ocd.Binder.from_database("SBR")
# D26: separator material not reported; 0.79 g/cm3 apparent suggests a coated film
separator_material = ocd.SeparatorMaterial.from_database("Ceramic-coated PE")
tape_material = ocd.TapeMaterial.from_database("Kapton")
steel = ocd.PrismaticContainerMaterial.from_database('Steel')
aluminum = ocd.PrismaticContainerMaterial.from_database('Aluminum')
# %%
# Create the cathode
# D26 Table I and Fig. S4: Al foil 14.6 um, 1370 x 63 mm, coated over 1297 mm on the
# outer face and 1260 mm on the inner face (no bare ends). Two welded tabs in uncoated
# zones of 20 and 24 mm, at 333-353 mm and about 1003-1028 mm from the outer end. The
# remaining uncoated length (taped zones) is given here as a bare end on each face.
# D26 Table S1: the two tabs weigh 0.155 g together; their size is not reported, so a
# 4 x 70 mm, 0.1 mm Al tab (0.076 g) is assumed.
cathode_tab = ocd.WeldTab(
    material=aluminum_foil,
    width=4,
    length=70,
    thickness=100,
)

cathode_current_collector = ocd.TabWeldedCurrentCollector(
    material=aluminum_foil,
    length=1370,
    width=63,
    thickness=14.6,
    weld_tab=cathode_tab,
    weld_tab_positions=[343, 1015.5],
    skip_coat_width=22,
    tab_overhang=7,
    bare_lengths_a_side=(0, 29),
    bare_lengths_b_side=(0, 66),
)

# D26: NCA (Ni 88-93, Co 5-10, Al 1.4-1.8 at%) is not in the database; NMC811 stands in,
# scaled below so the cell gives its rated 4.5 Ah (CATHODE_SCALING_PERCENTAGE)
CATHODE_SCALING_PERCENTAGE = 6.22
cathode_active_material = ocd.CathodeMaterial.from_database("NMC811")
cathode_active_material.irreversible_specific_capacity_scaling_percentage = CATHODE_SCALING_PERCENTAGE

# D26 Table II: 96 wt% active, the 4 % inactive split carbon : PVDF 50 : 50
cathode_formulation = ocd.CathodeFormulation(
    active_materials={cathode_active_material: 96},
    binders={pvdf: 2},
    conductive_additives={carbon: 2},
)

# D26 Table I: 14.2 mg/cm2 per side, 38.9 um per side, so 3.65 g/cm3
my_cathode = ocd.Cathode(
    formulation=cathode_formulation,
    current_collector=cathode_current_collector,
    mass_loading=14.2,
    calender_density=3.65,
)
# %%
# Create the anode
# D26 Table I and Fig. S4: Cu foil 7.8 um, 1475 x 64 mm. Outer face: 85 mm bare, 634
# coated, 12 bare (middle tab), 709 coated, 35 bare. Inner face: bare 22 and 35 mm at the
# ends and 21, 12 and 25 mm between four coated segments (1360 mm). Three welded tabs: at
# the outer end, the middle (719-731 mm) and the inner end; they weigh 0.342 g together,
# so a 4 x 70 mm, 45 um Cu tab (0.113 g) is assumed. The inner face's two tab-less gaps
# are added to its bare ends.
anode_tab = ocd.WeldTab(
    material=copper_foil,
    width=4,
    length=70,
    thickness=45,
)

anode_current_collector = ocd.TabWeldedCurrentCollector(
    material=copper_foil,
    length=1475,
    width=64,
    thickness=7.8,
    weld_tab=anode_tab,
    weld_tab_positions=[11, 725, 1457.5],
    skip_coat_width=12,
    tab_overhang=6,
    bare_lengths_a_side=(85, 35),
    bare_lengths_b_side=(43, 60),
)

graphite = ocd.AnodeMaterial.from_database("Synthetic Graphite")
# D26 Table II: SiOx at 1400 mAh/g; the database's silicon (3411 mAh/g) is scaled to it
silicon_oxide = ocd.AnodeMaterial.from_database("Si (Vendor A)")
silicon_oxide.irreversible_specific_capacity_scaling_percentage = (1400 / 3410.7 - 1) * 100

# D26 Table II: graphite 85.2 + SiOx 5.7 wt% active; the 9.2 % inactive split
# carbon : CMC : SBR 50 : 25 : 25
anode_formulation = ocd.AnodeFormulation(
    active_materials={graphite: 85.2, silicon_oxide: 5.7},
    binders={cmc: 2.3, sbr: 2.3},
    conductive_additives={carbon: 4.6},
)

# D26 Table I: 7.9 mg/cm2 per side, 50.8 um per side, so 1.56 g/cm3
my_anode = ocd.Anode(
    formulation=anode_formulation,
    current_collector=anode_current_collector,
    mass_loading=7.9,
    calender_density=1.56,
)
# %%
# make the layup
# D26 Table I: two separators, 12 um, 65 mm high, 1573 and 1595 mm long
top_separator = ocd.Separator(
    material=separator_material,
    width=65,
    length=1573,
    thickness=12,
)

bottom_separator = ocd.Separator(
    material=separator_material,
    width=65,
    length=1595,
    thickness=12,
)

my_layup = ocd.Laminate(
    anode=my_anode,
    cathode=my_cathode,
    top_separator=top_separator,
    bottom_separator=bottom_separator,
)
# %%
# create the jellyroll assembly
# D26: no mandrel; a 3.63 mm core void by X-ray CT; about 36 turns to a 20.7 mm roll
mandrel = ocd.RoundMandrel(
    diameter=3.63,
    length=65,
)

tape = ocd.Tape(
    material=tape_material,
    thickness=30,
    width=64,
)

my_jellyroll = ocd.WoundJellyRoll(
    laminate=my_layup,
    mandrel=mandrel,
    tape=tape,
    additional_tape_wraps=2,
    # the tabs are folded onto the cap and the can bottom: 85 % of their protrusion folds
    # away (as for the LG M50)
    collector_tab_crumple_factor=85,
)
# %%
# D26: a steel can, 21.11 mm across and 70.04 mm terminal to terminal; body 8.53 g and lid
# 2.40 g (Table S3). The wall is not reported (about 0.2 mm from the roll and can
# diameters); the lid and the terminal connectors are sized to the weighed masses.
my_cathode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=0.3,
    radius=21.11 / 2,
    fill_factor=0.5,
)

my_anode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=0.3,
    radius=21.11 / 2,
    fill_factor=0.5,
)

my_lid = ocd.CylindricalLidAssembly(
    material=steel,
    thickness=1.3,
    radius=21.11 / 2,
    fill_factor=0.7,
)

my_canister = ocd.CylindricalCanister(
    material=steel,
    outer_radius=21.11 / 2,
    height=70.04,
    wall_thickness=0.22,
)

my_encapsulation = ocd.CylindricalEncapsulation(
    cathode_terminal_connector=my_cathode_terminal_connector,
    anode_terminal_connector=my_anode_terminal_connector,
    lid_assembly=my_lid,
    canister=my_canister,
)
# %%
# D26 Table S3: 5.58 g of electrolyte (its composition is not measured)
my_electrolyte = ocd.Electrolyte(
    name="Electrolyte (composition not reported)",
    density=1.2,
    specific_cost=2.5,
    color="#FFBE55",
)

ELECTROLYTE_OVERFILL = 0

cell = ocd.CylindricalCell(
    reference_electrode_assembly=my_jellyroll,
    encapsulation=my_encapsulation,
    electrolyte=my_electrolyte,
    operating_voltage_window=(2.5, 4.2),
    electrolyte_overfill=ELECTROLYTE_OVERFILL,
    name=cell_name,
)
# %%
_plot_exporter.save(
    cell.plot_cross_section(height=800, width=800),
    'plot_cross_section',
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
cell = ocd.CylindricalCell.from_database(name=cell_name, table_name=table_name)
