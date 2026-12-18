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
        "LG's high-energy 21700 cell, rated 5 Ah and 18.2 Wh: a wound jelly roll of an "
        "NMC811 cathode and a graphite-SiOx anode, with one welded tab on each electrode."
    ),
    "manufacturer": "LG Chem (now LG Energy Solution)",
    "model": "INR21700-M50",
    "year": None,
    "source_type": "literature",
    "performed_by": "Chen, O'Regan, Kendrick et al., WMG (University of Warwick) and University of Birmingham",
    "teardown_date": "Published May 2020 and June 2022",
    "citation": (
        "Chen, C.-H., Brosa Planella, F., O'Regan, K., Gastol, D., Widanage, W. D., "
        "Kendrick, E. (2020), \"Development of Experimental Techniques for "
        "Parameterization of Multi-scale Lithium-ion Battery Models\", J. Electrochem. "
        "Soc. 167 080534; O'Regan, K., Brosa Planella, F., Widanage, W. D., Kendrick, E. "
        "(2022), \"Thermal-electrochemical parameters of a high energy lithium-ion "
        "cylindrical battery\", Electrochim. Acta 425 140700."
    ),
    "notes": (
        "Scaled to the datasheet's 18.2 Wh. The electrode recipes are not reported and "
        "are assumed; the SiOx (10 wt% of the anode's active material) is modelled as "
        "silicon scaled to 1400 mAh/g. Separator length and the electrolyte fill are "
        "assumed: the reported 3.80 g of electrolyte fills only about 55 % of the pores."
    ),
    "links": [
        {
            "label": "Chen et al. 2020 (J. Electrochem. Soc.)",
            "url": "https://iopscience.iop.org/article/10.1149/1945-7111/ab9050",
            "kind": "paper",
        },
        {
            "label": "O'Regan et al. 2022 (Electrochim. Acta)",
            "url": "https://doi.org/10.1016/j.electacta.2022.140700",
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
# Sources: Chen et al. (2020), J. Electrochem. Soc. 167 080534 (C20 below): Table II
# (thicknesses, loadings, porosities), Figs S1-S2 (electrode layouts), SI Table S1
# (datasheet). O'Regan et al. (2022), Electrochim. Acta 425 140700 (O22 below): Fig. 1 and
# Table 3 (roll, tabs, can), Table 4 (masses), Table 7 (densities), SI Fig. S2 (electrode
# layout and tab positions). Cell: 5 Ah, 18.20 Wh (datasheet), 2.5-4.2 V, 68.38 g,
# 21.00 mm x 70.00 mm. Where the papers differ, C20's dimensions are used.

####################

table_name = 'teardowns'
cell_name = "LG M50"

####################
# %%
# Get materials from the database
aluminum_foil = ocd.CurrentCollectorMaterial.from_database('Aluminum')
copper_foil = ocd.CurrentCollectorMaterial.from_database('Copper')
carbon_fibres = ocd.ConductiveAdditive.from_database("Vapor Grown Carbon Fibers")
carbon_black = ocd.ConductiveAdditive.from_database("Super P")
pvdf = ocd.Binder.from_database("PVDF")
cmc = ocd.Binder.from_database("CMC")
sbr = ocd.Binder.from_database("SBR")
# C20: a ceramic-coated polyolefin separator (polyethylene assumed)
separator_material = ocd.SeparatorMaterial.from_database("Ceramic-coated PE")
steel = ocd.PrismaticContainerMaterial.from_database('Steel')
aluminum = ocd.PrismaticContainerMaterial.from_database('Aluminum')
# %%
# Create the cathode
# C20 Table II and Fig. S2: Al foil 16.3 um, 800 x 65 mm (O22 SI Fig. S2: 64 mm), coated
# 790 mm on each face with one 10 mm uncoated slot for the tab, 60-61 cm from the outer
# end. The roll is wound from x = 0 at the core, so the slot is at 190-200 mm (O22 SI Fig.
# S2: 18.5 cm from the inner end; O22 Fig. 1: 5.1 mm from the core). O22 Table 3: one
# tab, 3.5 x 70 mm, 0.1 mm thick, spanning the foil (5 mm beyond it).
cathode_tab = ocd.WeldTab(
    material=aluminum_foil,
    width=3.5,
    length=70,
    thickness=100,
)

cathode_current_collector = ocd.TabWeldedCurrentCollector(
    material=aluminum_foil,
    length=800,
    width=65,
    thickness=16.3,
    weld_tab=cathode_tab,
    weld_tab_positions=[195],
    skip_coat_width=10,
    tab_overhang=5,
)

# C20: Al-doped NMC811 (Li0.833Ni0.80Mn0.08Co0.08Al0.04O2), scaled below so the cell gives
# the datasheet's 18.2 Wh (CATHODE_SCALING_PERCENTAGE)
CATHODE_SCALING_PERCENTAGE = 2.42
cathode_active_material = ocd.CathodeMaterial.from_database("NMC811")
cathode_active_material.irreversible_specific_capacity_scaling_percentage = CATHODE_SCALING_PERCENTAGE

# C20: carbon fibres and an unidentified binder, 3-4 % inactive in all; 96 / 2 / 2 assumed
cathode_formulation = ocd.CathodeFormulation(
    active_materials={cathode_active_material: 96},
    binders={pvdf: 2},
    conductive_additives={carbon_fibres: 2},
)

# C20 Table II, O22 Table 7: 75.6 um and 24.69 mg/cm2 per side, so 3.27 g/cm3
my_cathode = ocd.Cathode(
    formulation=cathode_formulation,
    current_collector=cathode_current_collector,
    mass_loading=24.69,
    calender_density=3.27,
)
# %%
# Create the anode
# C20 Table II and Fig. S1: Cu foil 11.7 um, 860 x 65 mm (O22 SI Fig. S2: 88.0 cm), coated
# 775 mm on one face and 835 mm on the other. O22 SI Fig. S2: the rest is bare at the
# outer end, 8.5 cm (O22: 9.5 cm) on the outward face and 2.5 cm on the inward face; the
# tab sits on the bare copper with its inner edge 1 cm from the end and protrudes 1.5 cm.
# O22 Table 3: one tab, 4.0 x 50 mm, 0.1 mm thick. The skip-coat width falls within the
# bare end and has no effect.
anode_tab = ocd.WeldTab(
    material=copper_foil,
    width=4,
    length=50,
    thickness=100,
)

anode_current_collector = ocd.TabWeldedCurrentCollector(
    material=copper_foil,
    length=860,
    width=65,
    thickness=11.7,
    weld_tab=anode_tab,
    weld_tab_positions=[852],
    skip_coat_width=4,
    tab_overhang=15,
    bare_lengths_a_side=(0, 85),
    bare_lengths_b_side=(0, 25),
)

graphite = ocd.AnodeMaterial.from_database("Synthetic Graphite")
# C20: SiOx (x = 0.64), its capacity not reported; the database's silicon is scaled to
# 1400 mAh/g, the SiOx capacity Dickinson et al. (2026) use for a similar anode
silicon_oxide = ocd.AnodeMaterial.from_database("Si (Vendor A)")
silicon_oxide.irreversible_specific_capacity_scaling_percentage = (1400 / 3410.7 - 1) * 100

# C20: graphite : SiOx 90 : 10 in the active material, a water-based binder; the recipe
# (96 % active) is assumed
anode_formulation = ocd.AnodeFormulation(
    active_materials={graphite: 86.4, silicon_oxide: 9.6},
    binders={cmc: 1.5, sbr: 1.5},
    conductive_additives={carbon_black: 1},
)

# C20 Table II, O22 Table 7: 85.2 um and 14.85 mg/cm2 per side, so 1.74 g/cm3
my_anode = ocd.Anode(
    formulation=anode_formulation,
    current_collector=anode_current_collector,
    mass_loading=14.85,
    calender_density=1.74,
)
# %%
# make the layup
# C20 and O22 p. 9: two separators about 12 um thick. Their width is taken as the measured
# roll height, 65.8 mm (O22 Table 3); their lengths are not reported and are assumed.
top_separator = ocd.Separator(
    material=separator_material,
    width=65.8,
    length=900,
    thickness=12,
)

bottom_separator = ocd.Separator(
    material=separator_material,
    width=65.8,
    length=920,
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
# O22 Fig. 1 and p. 9: a 3.3 mm core hole, about 23 turns to a 20.3 mm roll. Its 20 um
# wrapping film (about 0.1 g, estimated) is left out: the engine sizes a wrap to the
# electrodes and centres it on the layup with its tabs, 5 mm low here (the anode tab
# protrudes further), which would make the roll 71 mm tall, too tall for the can.
mandrel = ocd.RoundMandrel(
    diameter=3.3,
    length=65,
)

my_jellyroll = ocd.WoundJellyRoll(
    laminate=my_layup,
    mandrel=mandrel,
    # The tabs exit at the top (positive) and bottom (O22); 85 % of their protrusion is
    # taken to fold away against the cap and can bottom (assumed)
    collector_tab_crumple_factor=85,
)
# %%
# C20 p. 7 and O22 SI Table S1: 21.00 x 70.00 mm; O22 Table 3 (which prints 71 mm): a
# 0.34 mm wall; O22 p. 10: stainless steel. O22 Table 4: the casing weighs 10.64 g, less
# than a 0.34 mm wall would (about 13 g). The lid and terminal connectors are assumed.
my_cathode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=0.3,
    radius=21 / 2,
    fill_factor=0.5,
)

my_anode_terminal_connector = ocd.CylindricalTerminalConnector(
    material=aluminum,
    thickness=0.3,
    radius=21 / 2,
    fill_factor=0.5,
)

my_lid = ocd.CylindricalLidAssembly(
    material=steel,
    thickness=1.0,
    radius=21 / 2,
    fill_factor=0.7,
)

my_canister = ocd.CylindricalCanister(
    material=steel,
    outer_radius=21 / 2,
    height=70,
    wall_thickness=0.34,
)

my_encapsulation = ocd.CylindricalEncapsulation(
    cathode_terminal_connector=my_cathode_terminal_connector,
    anode_terminal_connector=my_anode_terminal_connector,
    lid_assembly=my_lid,
    canister=my_canister,
)
# %%
# O22 p. 10 and Table 4: 3.80 g of electrolyte (3.33 g evaporated plus its salt, 3.12 cm3).
# That fills only about 55 % of the pores computed here, so the pores are filled. The
# composition is not reported; density and cost are assumed.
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
