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
    "manufacturer": "Molicel (E-One Moli Energy)",
    "model": "INR21700-P45B",
    "year": None,
    "source_type": "literature",
    "performed_by": "About:Energy Ltd, London (Dickinson, Zor, Lukow, O'Regan and White)",
    "teardown_date": "Published October 2026",
    "citation": (
        "Dickinson, E. J. F., Zor, C., Lukow, K., O'Regan, K., White, G. (2026), "
        "\"Physics-Based Parameterization of a High-Power Silicon–Graphite Lithium-Ion "
        "Battery: Electrochemical Model of the Molicel P45B Cell\", J. Electrochem. Soc. "
        "173 190507."
    ),
    "notes": (
        "The cathode is the database's NCA (measured half-cell data of the NCA in "
        "Panasonic's NCR18650B), scaled 15.27 % to the cell's rated 4.5 Ah: in this cell "
        "the P45B's higher-nickel NCA cycles about 12 % more capacity per gram, and the "
        "paper counts about 3 % more NCA (it enlarges the measured electrode area by 2.2 % "
        "to match full-cell data, and the model counts the 99 % of the cathode that faces "
        "the anode). "
        "The terminal connectors fill the space between the folded tabs and the lid and "
        "base, with almost no mass. The 5.7 wt% SiOx is modelled as silicon scaled to the "
        "paper's 1400 mAh/g. Tab sizes are chosen to match the weighed tab masses; the "
        "separator material, electrolyte composition and can wall are not reported and are "
        "assumed. Not modelled: the Kapton tape on the cathode (0.73 g) and the insulating "
        "discs (0.12 g)."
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
# Fig. S4 (coated segments and tabs, measured from the outer end), Tables S1-S4 (masses,
# inactive splits). Cell: 4.5 Ah rated, 2.5-4.2 V, 66.73 g, 21.11 mm x 70.04 mm.
# The engine winds each foil from x = 0 at the core, so Fig. S4's positions are mirrored
# here (x = foil length - distance from the outer end); the a side faces outward.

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
# zones of 20 and 24 mm, at 333-353 mm and about 1003-1028 mm from the outer end (so at
# 354.5 and 1027 mm from the core). The remaining uncoated length (the taped zones, 28 and
# 65 mm mid-sheet) is given here as a bare end at the core on each face.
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
    weld_tab_positions=[354.5, 1027],
    skip_coat_width=22,
    tab_overhang=7,
    bare_lengths_a_side=(29, 0),
    bare_lengths_b_side=(66, 0),
)

# D26: high-nickel NCA (Ni 88-93, Co 5-10, Al 1.4-1.8 at%). The database's NCA is the
# measured C/40 half-cell curve of the NCA in Panasonic's NCR18650B (Dubarry, Zenodo
# 10.5281/zenodo.60232); it is scaled below so the cell gives its rated 4.5 Ah
# (CATHODE_SCALING_PERCENTAGE). Unscaled the cell gives 3.89 Ah against the paper's
# 4.507 Ah. Per gram, that NCA cycles 179 mAh/g here (194 charged at this cell's 4.26 V
# cathode cutoff, 15 left where the anode's first-cycle loss ends the discharge) against
# 201 for the P45B's NCA (219 charged and 18 left, from D26's lithiation window in
# Table II): 12 % more. And D26 counts 3 % more NCA: it enlarges the measured electrode
# area by 2.2 % to match full-cell data (p. 10), while the engine counts the 99.0 % of
# the coated cathode that faces the anode.
CATHODE_SCALING_PERCENTAGE = 15.27
cathode_active_material = ocd.CathodeMaterial.from_database("NCA")
# Since data 0.1.18 the database's NCA carries a typical first coulombic efficiency
# (87 %), which this cell leaves out. With it the cell's discharge ends at the cathode,
# and D26's anode cannot hold the first charge of a 4.5 Ah discharge: at most 4.48 Ah,
# reached at N/P 1.00 with a 10.98 % scaling. So the cell keeps the NCA's measured curve.
cathode_active_material.first_coulombic_efficiency = None
cathode_active_material.irreversible_specific_capacity_scaling_percentage = CATHODE_SCALING_PERCENTAGE

# D26 Table II: 96 wt% active ("a reasonable assumption", p. 11); Table S4: the 4 %
# inactive split carbon : PVDF 50 : 50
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
# D26 Table I and Fig. S4, from the outer end: outer face 85 mm bare, 634 coated, 12 bare
# (middle tab), 709 coated, 35 bare; inner face 22 bare, then four coated segments (1360
# mm) with 21, 12 and 25 mm gaps, and 35 bare. Three welded tabs: in the outer-end zone
# (11 mm in, assumed), the middle (719-731 mm, so 750 mm from the core) and the inner-end
# zone (17.5 mm from the core, assumed); they weigh 0.342 g together, so a 4 x 70 mm,
# 45 um Cu tab (0.113 g) is assumed. The inner face's two tab-less gaps are added to its
# bare ends.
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
    weld_tab_positions=[17.5, 750, 1464],
    skip_coat_width=12,
    tab_overhang=6,
    bare_lengths_a_side=(35, 85),
    bare_lengths_b_side=(60, 43),
)

graphite = ocd.AnodeMaterial.from_database("Synthetic Graphite")
# D26 Table II: SiOx at 1400 mAh/g; the database's silicon (3411 mAh/g) is scaled to it
silicon_oxide = ocd.AnodeMaterial.from_database("Si (Vendor A)")
silicon_oxide.irreversible_specific_capacity_scaling_percentage = (1400 / 3410.7 - 1) * 100

# D26 Table II: graphite 85.2 + SiOx 5.7 wt% active (85.1 here, so the recipe sums to
# 100 %); Table S4: the 9.2 % inactive split carbon : CMC : SBR 50 : 25 : 25
anode_formulation = ocd.AnodeFormulation(
    active_materials={graphite: 85.1, silicon_oxide: 5.7},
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
# D26 p. 5 and Fig. S1c: no mandrel, a 3.63 mm core void by X-ray CT, a 20.7 mm roll. The
# wrapper (0.316 g, its material not reported) is modelled as Kapton, assumed.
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
# D26 p. 4: a steel can (stainless, Table S3), 21.11 mm across and 70.04 mm terminal to
# terminal; body 8.53 g and lid 2.40 g. The wall is not reported (about 0.2 mm from the
# roll and can diameters); wall and lid are sized to the weighed masses. The tabs weld
# straight to the lid and base (Fig. S3): the terminal connectors the engine needs fill the
# 1.53 mm between each folded tab and the lid or base, so the tabs meet them in the side
# view, and are made nearly massless (CONNECTOR_FILL; they weigh what 0.1 mm at 10 % did).
CONNECTOR_THICKNESS = 1.53
CONNECTOR_FILL = 0.1 * 0.1 / CONNECTOR_THICKNESS

my_cathode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=CONNECTOR_THICKNESS,
    radius=21.11 / 2,
    fill_factor=CONNECTOR_FILL,
)

my_anode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=CONNECTOR_THICKNESS,
    radius=21.11 / 2,
    fill_factor=CONNECTOR_FILL,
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
# D26 Table S3 and p. 4: 5.58 g of electrolyte, with no excess found (its composition is
# not measured; density and cost are assumed)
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
