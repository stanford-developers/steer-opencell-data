# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_design import InterlayerMaterial
from steer_opencell_design import __version__
import pandas as pd
# %%
import os
os.environ["OPENCELL_ENV"] = "development"
# %%
db = DataManager()
# %%
db.get_table_names()
# %%
db.drop_table('interlayer_materials')
# %%
db.create_table(table_name='interlayer_materials', columns={
    'name': 'TEXT',
    'object': 'TEXT',
    'date': 'TEXT',
    'version': 'TEXT'
})
# %%
# materials: the inert solids of an anode-free anode's Interlayer (an Ag-C
# nucleation layer blends silver with a conductive additive and a binder from
# their own tables). Engine 1.7.0 or later reads them.
# Silver: $1,000/kg, the top of a material's specific-cost range in steer-materials
# (specific_cost_hard_range, 0-1000 $/kg). Spot was about $43/oz in mid-December 2026,
# about $1,380/kg, so the layer's cost is on the low side.

silver = InterlayerMaterial(name='Silver', density=10.49, specific_cost=1000.0, color='#C0C0C0')

materials = [silver]

pickled_materials = [m.serialize() for m in materials]
# %%
# store data for interlayer materials

db.insert_data(table_name='interlayer_materials', data=pd.DataFrame({
    'name': [m.name for m in materials],
    'object': pickled_materials,
    'date': [m.last_updated for m in materials],
    'version': [__version__ for m in materials],
}))
# %%
db.get_interlayer_materials(most_recent=False)
# %%
db.get_interlayer_materials()
# %% [markdown]
