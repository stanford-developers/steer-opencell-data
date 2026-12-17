# %%
from steer_opencell_data.DataManager import DataManager
from steer_opencell_design import SolidElectrolyte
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
db.drop_table('solid_electrolyte_materials')
# %%
db.create_table(table_name='solid_electrolyte_materials', columns={
    'name': 'TEXT',
    'object': 'TEXT',
    'date': 'TEXT',
    'version': 'TEXT'
})
# %%
# materials: the solid electrolytes a formulation's solid_electrolytes slot or a
# SolidElectrolyteSeparator takes (engine 1.7.0 or later reads them)

li6ps5cl = SolidElectrolyte(name='Li6PS5Cl', density=1.8, specific_cost=50.0, color='#B8C4A0')

materials = [li6ps5cl]

pickled_materials = [m.serialize() for m in materials]
# %%
# store data for solid electrolytes

db.insert_data(table_name='solid_electrolyte_materials', data=pd.DataFrame({
    'name': [m.name for m in materials],
    'object': pickled_materials,
    'date': [m.last_updated for m in materials],
    'version': [__version__ for m in materials],
}))
# %%
db.get_solid_electrolyte_materials(most_recent=False)
# %%
db.get_solid_electrolyte_materials()
# %% [markdown]
