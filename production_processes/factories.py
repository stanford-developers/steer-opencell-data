# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_production import __version__
import datetime as dt
import pandas as pd

# The app loads these factories with the engine it pins (steer-opencell-production
# 1.2.x), so they must be serialized by a 1.2 engine. Stop before the table is
# dropped. Change ENGINE_SERIES together with the one in processes.py.
ENGINE_SERIES = "1.2."
if not __version__.startswith(ENGINE_SERIES):
    raise RuntimeError(
        f"Build the factories with steer-opencell-production "
        f"{ENGINE_SERIES}x. Version {__version__} is installed."
    )
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
from steer_opencell_design.Constructions.Cells.Base import _Cell
from steer_opencell_production.Factory import FactoryTwin, design, freeze
from steer_opencell_production.Graph import ProcessGraph, ProcessNode
from steer_opencell_production.Machines.Machine import _Machine
from steer_opencell_production.Solver import PlantSettings
# %%
# reference factories

# A reference factory is one production chain with a machine and a machine count on
# each process. The user loads it in the Factory Loader of the production app, then
# selects a cell.
#
# The table holds each factory as a serialized FactoryTwin (the 'object' column), as
# the 'machines' table holds each machine. A factory holds no cell and no target.
#
# Each chain is a list of (node id, process id, machine name, consumer). The consumer
# is the node that the node supplies, or 'sink' (the finished cell). The processes and
# the machines come from the 'processes' and 'machines' tables: run processes.py first.
#
# The machine counts are the counts for the annual target TARGET_GWh of the reference
# cell 'cell_name'. form_factor and internal_construction are the values of that cell:
# a factory fits only a cell with the same two values.

SINK_ID = "sink"
TARGET_GWh = 1.0

ELECTRODE_LINES = [
    ("slit_a", "anode_slitting", "Dummy anode slitter"),
    ("slit_c", "cathode_slitting", "Dummy cathode slitter"),
    ("cal_a", "anode_calendering", "Dummy anode calenderer", "slit_a"),
    ("cal_c", "cathode_calendering", "Dummy cathode calenderer", "slit_c"),
    ("coat_a", "anode_coating", "Dummy anode coater", "cal_a"),
    ("coat_c", "cathode_coating", "Dummy cathode coater", "cal_c"),
    ("mix_a", "anode_mixing", "Dummy anode mixer", "coat_a"),
    ("mix_c", "cathode_mixing", "Dummy cathode mixer", "coat_c"),
]


def wound_chain(assembly, assembler, winding, winder):
    """Return a chain with a winding step: the slitters supply the winder."""
    return [
        ("assy", assembly, assembler, SINK_ID),
        ("wind", winding, winder, "assy"),
        ELECTRODE_LINES[0] + ("wind",),
        ELECTRODE_LINES[1] + ("wind",),
        *ELECTRODE_LINES[2:],
    ]


def stacked_chain(assembly, assembler):
    """Return a chain with Z-fold stacking: the slitters supply the punchers."""
    return [
        ("assy", assembly, assembler, SINK_ID),
        ("stack", "zfold_stacking", "Dummy Z-fold stacker", "assy"),
        ("punch_a", "anode_punching", "Dummy anode puncher", "stack"),
        ("punch_c", "cathode_punching", "Dummy cathode puncher", "stack"),
        ELECTRODE_LINES[0] + ("punch_a",),
        ELECTRODE_LINES[1] + ("punch_c",),
        *ELECTRODE_LINES[2:],
    ]


# (name, description, reference cell, chain)
FACTORIES = [
    (
        "Cylindrical cell factory, wound",
        "Mixing to cylindrical assembly, with a winder. 10 processes.",
        "LFP Cylindrical Tabless Cell",
        wound_chain("cylindrical_assembly", "Dummy cylindrical assembler", "winding", "Dummy winder"),
    ),
    (
        "Pouch cell factory, Z-fold stacked",
        "Mixing to pouch assembly, with punchers and a Z-fold stacker. 12 processes.",
        "NMC811 Stacked Pouch Cell",
        stacked_chain("pouch_assembly", "Dummy pouch assembler"),
    ),
    (
        "Prismatic cell factory, flat wound",
        "Mixing to prismatic assembly, with a flat winder. 10 processes.",
        "LFP Flat Wound Prismatic Cell",
        wound_chain(
            "prismatic_assembly",
            "Dummy prismatic assembler, 30 cells per minute",
            "flat_winding",
            "Dummy flat winder",
        ),
    ),
    (
        "Prismatic cell factory, Z-fold stacked",
        "Mixing to prismatic assembly, with punchers and a Z-fold stacker. 12 processes.",
        "LFP Stacked Prismatic Cell",
        stacked_chain("prismatic_assembly", "Dummy prismatic assembler, 10 cells per minute"),
    ),
]

# A factory name is the key of the data API (GET /manufacturing/factories/{name}):
# unique, and never with a "/" (API Gateway cannot route an encoded "/").
names = [name for name, _, _, _ in FACTORIES]
if len(set(names)) != len(names) or any("/" in name for name in names):
    raise ValueError(f"Each factory name must be unique and hold no '/': {names}")
# %%
db = DataManager()
# %%
# the processes and the machines of the database

process_names = {
    row.process_id: row.process_name for row in db.get_data('processes').itertuples(index=False)
}
machines = {
    row.name: (row.process_id, row.object) for row in db.get_data('machines').itertuples(index=False)
}
cells = {row['name']: row for _, row in db.get_data('cell_references').iterrows()}
# %%
def build_factory(name, cell_name, chain):
    """Return the twin of *chain*, with the machine counts for TARGET_GWh of the cell."""
    graph = ProcessGraph()
    graph.add(ProcessNode(SINK_ID, "Finished cell"))
    graph.sink = SINK_ID
    for node_id, process_id, machine_name, _ in chain:
        machine_process, serialized = machines[machine_name]
        if machine_process != process_id:
            raise ValueError(f"'{machine_name}' is not a machine of the process '{process_id}'.")
        # Each node has its own machine object.
        graph.add(ProcessNode(node_id, process_names[process_id], _Machine.deserialize(serialized)))
    for node_id, _, _, consumer in chain:
        graph.connect(node_id, consumer)

    twin = FactoryTwin(id=name, name=name, graph=graph, plant=PlantSettings())
    cell = _Cell.from_database(cell_name, table_name='cell_references')
    return freeze(design(twin, cell, TARGET_GWh), name=name)


factories = [
    (name, description, cell_name, build_factory(name, cell_name, chain))
    for name, description, cell_name, chain in FACTORIES
]
# %%
for name, _, cell_name, twin in factories:
    print(name, '|', cell_name, '|', twin.machine_counts)
# %%
date_created = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
# %%
db.get_table_names()
# %%
db.drop_table('factories')
# %%
db.create_table(table_name='factories', columns={
    'name': 'TEXT',
    'description': 'TEXT',
    'form_factor': 'TEXT',
    'internal_construction': 'TEXT',
    'cell_name': 'TEXT',
    'object': 'TEXT',
    'date_created': 'TEXT',
    'version': 'TEXT',
    'reference': 'TEXT',
})
# %%
db.insert_data(table_name='factories', data=pd.DataFrame({
    'name': [name for name, _, _, _ in factories],
    'description': [description for _, description, _, _ in factories],
    'form_factor': [cells[cell_name]['form_factor'] for _, _, cell_name, _ in factories],
    'internal_construction': [
        cells[cell_name]['internal_construction'] for _, _, cell_name, _ in factories
    ],
    'cell_name': [cell_name for _, _, cell_name, _ in factories],
    'object': [twin.serialize() for _, _, _, twin in factories],
    'date_created': [date_created for _ in factories],
    'version': [__version__ for _ in factories],
    'reference': ["Dummy values" for _ in factories],
}))
# %%
db.get_data('factories')
# %%
# load every factory back and compare it with the factory that was saved

saved = {name: twin for name, _, _, twin in factories}
for _, row in db.get_data('factories').iterrows():
    loaded = FactoryTwin.deserialize(row['object'])
    if loaded.machine_counts != saved[row['name']].machine_counts:
        raise ValueError(f"'{row['name']}' does not load back with the same machine counts.")
    for node_id, node in loaded.graph.nodes.items():
        if node_id == SINK_ID:
            continue
        if node.machine.to_config() != saved[row['name']].graph.nodes[node_id].machine.to_config():
            raise ValueError(f"'{row['name']}': '{node_id}' does not load back with the same machine.")
# %%
