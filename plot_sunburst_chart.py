# Evan Reznicek
# December 11, 2024
# Make sunburst chart with main-case data

import os
import sys
sys.path.append('')

import numpy as np
import math
import pandas as pd
import openpyxl

import plotly.express as px

import plotly.io as pio
pio.kaleido.scope.default_flags = ["--disable-gpu"]

project_path = os.path.abspath('')

plot_directory = 'Plots//'

scenario_toplot = 'mid'
year_toplot = '2025'

filename_toplot = 'cost_table_results_'+scenario_toplot + 'deployment_'+year_toplot+'.xlsx'

filepath = os.path.join(project_path, 'results', 'Excel sheets',filename_toplot)
costs_df=pd.read_excel(filepath,sheet_name = 'Costs Broken Out').rename(columns = {'Unnamed: 0':'Subcategory'})

#costs_df = costs_df['Total Cost ($/kW)']

total_plant_cost = costs_df.loc[costs_df['Subcategory']=='Total Plant Cost','Total Cost ($/kW)'].tolist()[0]
total_plant_cost = round(total_plant_cost)

category_list = ['Total Primary Equipment Cost','Total Structural BOS Cost','Total Electrical BOS Cost','Total Indirect Cost','Total Plant Cost']

costs_df = costs_df.drop(costs_df[costs_df['Subcategory'].isin(category_list)].index)

n_categories_primequip = 3
n_categories_sbos = 10
n_categories_ebos = 5
n_categories_indirect = 9

primequip_subcats = costs_df.loc[0:n_categories_primequip,'Subcategory'].tolist()
sbos_subcats = costs_df.loc[n_categories_primequip+1:n_categories_primequip+n_categories_sbos,'Subcategory'].tolist()
ebos_subcats = costs_df.loc[n_categories_primequip+n_categories_sbos+2:n_categories_primequip+n_categories_sbos+n_categories_ebos+1,'Subcategory'].tolist()
indirect_subcats = costs_df.loc[n_categories_primequip+n_categories_sbos+n_categories_ebos+3:n_categories_primequip+n_categories_sbos+n_categories_ebos+n_categories_indirect+2,'Subcategory'].tolist()

#costs_df['Category'] = costs_df['Subcategory']
costs_df.loc[costs_df['Subcategory'].isin(primequip_subcats),'Category']='Primary Equipment'
costs_df.loc[costs_df['Subcategory'].isin(sbos_subcats),'Category'] = 'Structural BOS'
costs_df.loc[costs_df['Subcategory'].isin(ebos_subcats),'Category'] = 'Electrical BOS'
costs_df.loc[costs_df['Subcategory'].isin(indirect_subcats),'Category']='Indirect'
costs_df['Total Cost'] = 'Total installed cost: $' + str(total_plant_cost) + '/kW'

fig = px.sunburst(costs_df, path=['Total Cost','Category', 'Subcategory'], values='Total Cost ($/kW)')
fig.show()

fig.write_image(plot_directory +'sunburst.png')
subcategory_list = costs_df.index.tolist()
values_list = costs_df.tolist()

#mask = costs_df['Unnamed: 0']=='Total Primary Equipment Cost'
n_categories_primequip = 3
n_categories_sbos = 10
n_categories_ebos = 5
n_categories_indirect = 9

category_list = ['Primary Equipment']*n_categories_primequip + ['Structural BOS']*n_categories_sbos + ['Electrical BOS']*n_categories_ebos + ['Indirect']*n_categories_indirect

costs_dict = dict(
    subcategory = subcategory_list,
    category = category_list,
    values = values_list
)

fig = px.sunburst(
    costs_dict,
    names = 'subcategory',
    parents = 'category',
    values = 'values',
)

fig.show()

#fig.to_image(format="png", engine="orca")
#fig.write_image(plot_directory +'sunburst.png')

#fig.close(fig = None)



df = px.data.tips()
fig = px.sunburst(df, path=['day', 'time', 'sex'], values='total_bill')
fig.show()
[]

