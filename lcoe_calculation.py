# Evan Reznicek
# October 14, 2025
# Stationary PEMFC fuel cell LCOE analysis

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolorsg
import matplotlib.ticker as ticker
import matplotlib.axes as axes
import sqlite3
from run_profast import run_profast


from matplotlib.colors import LinearSegmentedColormap
import random
import csv
import matplotlib.colors as mcolors
from matplotlib.cm import get_cmap

# Establish plot directory
plot_directory = 'Plots//'

# Read in results
capex_dir = 'results/Results for plotting'
plot_dir = 'Plots/Contours/'
# Read in the summary data from the electrolysis case database
conn = sqlite3.connect(capex_dir+'/Default_summary.db')
capex_sum  = pd.read_sql_query("SELECT * From Summary",conn)

conn.commit()
conn.close()

cost_scenario = 'midcost'

year = 2025

#fuel_cell_efficiency_LHV = 0.447
fuel_cell_efficiency_LHV = 0.476
h2_LHV_kWhpkg = 33.3
fuel_cell_hydrogen_consumption_kgpkWh = 1/(fuel_cell_efficiency_LHV*h2_LHV_kWhpkg)

plant_size_kW_AC = 100000

plant_capacity_kWhpday = plant_size_kW_AC*24

plant_life = 40

stack_durability_hr = 25000

file_name = 'cost_table_results_' + cost_scenario + '_'+str(year)+'.xlsx'

cost_summary_scenario_year = pd.read_excel('Results/Excel sheets/' +file_name,sheet_name='Costs Broken Out',header = 1,index_col = 0)

total_overnight_cost_2022USDpkW_scenario_year = cost_summary_scenario_year.loc['Total Overnight Cost','Total Cost ($/kW)']

land_cost_USD = cost_summary_scenario_year.loc['Land','Total Cost ($)']
stack_cost_USD = cost_summary_scenario_year.loc['Fuel cell stack','Total Cost ($)']

total_overnight_cost_noland_USD = cost_summary_scenario_year.loc['Total Overnight Cost','Total Cost ($)'] -land_cost_USD
#total_overnight_cost_noland_USD = 1029*plant_size_kW_AC
#capex_scenario_year = capex_sum.loc[(capex_sum['Cost Scenario'] ==cost_scenario) & (capex_sum['Year']==str(year))]

#total_overnight_cost_2022USDpkW_scenario_year = capex_sum.loc[(capex_sum['Cost Scenario'] ==cost_scenario) & (capex_sum['Year']==str(year)),'Total Overnight Cost'].tolist()[0]


fixed_om_industrial_frame_USDpkWyr = 7.03 #[$/kW-yr]
fixed_om_industrial_frame_USDpyr = fixed_om_industrial_frame_USDpkWyr*plant_size_kW_AC

#fixed_om_aero_USDpkWyr = 18.35 #[$/kW-yr]
#fixed_om_aero_USDpyr = fixed_om_aero_USDpkWyr*plant_size_kW_AC


var_om_industrial_frame_USDpkWh = 1.27/1000 # [$/kWh]
#var_om_aero_USDpkWh = 5.29/1000 # [$/kWh]

property_tax_insurance = 1.5/100

install_years = 3

analysis_start = year + install_years

gen_inflation = 0

cf_min = 0.02
cf_max = 0.1
cf_step_size = 0.001
n_cf_steps = int((cf_max-cf_min)/cf_step_size)+1

#capacity_factors = [0.02]#,0.05,0.1,0.2]
capacity_factors = list(np.linspace(cf_min,cf_max,n_cf_steps))
h2_price_min = 0.5
h2_price_max = 3
h2_price_step_size = 0.01
n_h2p_steps = int((h2_price_max - h2_price_min)/h2_price_step_size)+1

#h2_prices_USDpkg = [0.54,1.21,3]
h2_prices_USDpkg = list(np.round(np.linspace(h2_price_min,h2_price_max,n_h2p_steps),2))

#capacity_factors =[0.6]

#h2_prices_USDpkg = [0.5,1.2,3]

# H-frame NGCT with EIA capex
natural_gas_cost = 4.52 # $/MMBTU
heat_rate_industrial = 9142/1000000 #MMBTU/kWh


NGCT_plant_life = 40 # years
land_cost_NGCT = 0
total_overnight_cost_NGCT_H_frame_eia_USD = 1500*plant_size_kW_AC

lcoe_dict = {}

lcoe_NGCT_dict = {}

lcoe_difference_dict = {}

for capacity_factor in capacity_factors:
    
    lcoe_NGCT_dict[capacity_factor] = run_profast(plant_capacity_kWhpday,analysis_start,NGCT_plant_life,install_years,gen_inflation,
                                                    land_cost_NGCT,capacity_factor,property_tax_insurance,total_overnight_cost_NGCT_H_frame_eia_USD,
                                                    fixed_om_industrial_frame_USDpyr,'NGCT',heat_rate_industrial,natural_gas_cost,var_om_industrial_frame_USDpkWh,[0])

    stack_replacement_period = int(np.floor(stack_durability_hr/(8760*capacity_factor)))

    stack_replacement_schedule = np.zeros(plant_life)

    stack_replacement_schedule[stack_replacement_period:plant_life:stack_replacement_period] = 0.63*stack_cost_USD/total_overnight_cost_noland_USD

    lcoe_dict_cf = {}
    lcoe_difference_dict_cf = {}
    for h2_price_USDpkg in h2_prices_USDpkg:

        lcoe_dict_cf[h2_price_USDpkg] = run_profast(plant_capacity_kWhpday,analysis_start,plant_life,install_years,gen_inflation,
                                                    land_cost_USD,capacity_factor,property_tax_insurance,total_overnight_cost_noland_USD,
                                                    fixed_om_industrial_frame_USDpyr,'Fuel cell',fuel_cell_hydrogen_consumption_kgpkWh,h2_price_USDpkg,var_om_industrial_frame_USDpkWh,stack_replacement_schedule)
  
        lcoe_difference_dict_cf[h2_price_USDpkg] =  (lcoe_dict_cf[h2_price_USDpkg] - lcoe_NGCT_dict[capacity_factor])/lcoe_NGCT_dict[capacity_factor]*100
    lcoe_dict[capacity_factor] = lcoe_dict_cf
    lcoe_difference_dict[capacity_factor] = lcoe_difference_dict_cf

lcoe_df = pd.DataFrame.from_dict(lcoe_dict,orient='index').reset_index().rename(columns={'index':'Capacity factor'})
lcoe_df = pd.melt(lcoe_df,id_vars = ['Capacity factor'],value_vars = h2_prices_USDpkg,var_name = 'H2 Price ($/kg)',value_name = 'LCOE ($/kWh)')
lcoe_df['H2 Price ($/kg)'] = lcoe_df['H2 Price ($/kg)'].astype(float)

lcoe_NGCT_df = pd.DataFrame.from_dict(lcoe_NGCT_dict,orient='index').reset_index().rename(columns={'index':'Capacity factor',0:'LCOE ($/kWh)'})

lcoe_difference_df = pd.DataFrame.from_dict(lcoe_difference_dict,orient = 'index').reset_index().rename(columns = {'index':'Capacity factor'})
lcoe_difference_df = pd.melt(lcoe_difference_df,id_vars = ['Capacity factor'],value_vars = h2_prices_USDpkg,var_name = 'H2 Price ($/kg)',value_name = 'LCOE difference (%)')
lcoe_difference_df['H2 Price ($/kg)'] = lcoe_difference_df['H2 Price ($/kg)'].astype(float)
# H-frame NGCT with EIA capex
# natural_gas_cost = 4.52 # $/MMBTU
# heat_rate_industrial = 9905/1000000 #MMBTU/kWh
# #heat_rate_aero = 9124/1000000

# NGCT_capacity_factor = 0.035
# NGCT_plant_life = 30 # years
# land_cost_NGCT = 0
# total_overnight_cost_NGCT_H_frame_eia_USD = 867*plant_size_kW_AC
# #total_overnight_cost_NGCT_aero_eia_USD = 1428*plant_size_kW_AC
# #total_overnight_cost_NGCT_2400_USD = 1500*plant_size_kW_AC

# lcoe_NGCT_H_frame_10percent_CF_EIA_capex = run_profast(plant_capacity_kWhpday,analysis_start,NGCT_plant_life,install_years,gen_inflation,
#                                                     land_cost_NGCT,NGCT_capacity_factor,property_tax_insurance,total_overnight_cost_NGCT_H_frame_eia_USD,
#                                                     fixed_om_industrial_frame_USDpyr,'NGCT',heat_rate_H_frame,natural_gas_cost,var_om_industrial_frame_USDpkWh,stack_replacement_schedule)

# lcoe_NGCT_aero_10percent_CF_EIA_capex = run_profast(plant_capacity_kWhpday,analysis_start,NGCT_plant_life,install_years,gen_inflation,
#                                                     land_cost_NGCT,NGCT_capacity_factor,property_tax_insurance,total_overnight_cost_NGCT_aero_eia_USD,
#                                                     fixed_om_aero_USDpyr,'NGCT',heat_rate_aero,natural_gas_cost,var_om_aero_USDpkWh,stack_replacement_schedule)

# lcoe_NGCT_2400_10percent_CF_EIA_capex = run_profast(plant_capacity_kWhpday,analysis_start,NGCT_plant_life,install_years,gen_inflation,
#                                                     land_cost_NGCT,NGCT_capacity_factor,property_tax_insurance,total_overnight_cost_NGCT_2400_USD,
#                                                     fixed_om_aero_USDpyr,'NGCT',heat_rate_aero,natural_gas_cost,var_om_aero_USDpkWh,stack_replacement_schedule)


# Global Plot Settings
font = 'Arial'
title_size = 14
axis_label_size = 14
legend_size = 12
tick_size = 14
tickfontsize = 14
resolution = 150

fig,ax=plt.subplots(1,1,sharex=True,sharey=True,dpi= resolution)
fig.tight_layout()
ax.plot(pd.DataFrame(capacity_factors)*100,lcoe_df.loc[lcoe_df['H2 Price ($/kg)'] == 1.21,'LCOE ($/kWh)'].tolist(),label = 'PEMFC, Hydrogen Price = $1.21/kg',linestyle = '--',color='darkblue')
#ax.plot(capacity_factors,lcoe_df.loc[lcoe_df['H2 Price ($/kg)'] == 0.54,'LCOE ($/kWh)'].tolist(),label = 'H2 Price = $0.54/kg',linestyle = '-', color='orange')
#ax.plot(capacity_factors,lcoe_df.loc[lcoe_df['H2 Price ($/kg)'] == 3,'LCOE ($/kWh)'].tolist(),label = 'H2 Price = $3.00/kg',linestyle = '-', color='darkslategrey')
ax.plot(pd.DataFrame(capacity_factors)*100,lcoe_NGCT_df['LCOE ($/kWh)'],label = 'NGCT',linestyle = '-', color='black')

ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
#ax.set_xticks(np.arange(0 , 26, 5))
ax.set_xlabel('Capacity factor (%)',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('LCOE ($/kWh)',fontname = font,fontsize = axis_label_size)
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:,.1f}')) 
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':legend_size},loc='upper right')
ax.grid(color='lightgray')
ax.set_ylim([0.2,1.2])
ax.margins(x=0)
ax.tick_params(axis = 'x',which='major',pad=10)
plt.tight_layout()
plt.savefig(plot_directory +'lcoe_vs_cf.png',pad_inches = 0.1)
plt.close(fig = None)
[]


# Pull out unique values and sort them
x = np.sort(lcoe_df['Capacity factor'].unique())
y = np.sort(lcoe_df['H2 Price ($/kg)'].unique())
z = np.zeros((len(y), len(x)))

cols = lcoe_df.columns
# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        #z[y_i, x_i] = lcoe_df.loc[(lcoe_df['Capacity factor'] == x_val) & (lcoe_df['H2 Price ($/kg)'] == y_val), lcoe_df['LCOE ($/kWh)']].iat[0]
        
        #z[y_i, x_i] = lcoe_df.loc[(lcoe_df[cols[0]] == x_val) & (lcoe_df[cols[1]]== y_val), lcoe_df[cols[2]]].iat[0]
        #df_temp = lcoe_df.loc[(lcoe_df[cols[0]] == x_val) & (lcoe_df[cols[1]]== y_val)]
       #z[y_i,x_i] = df_temp[cols[2]].iat[0]
        df_temp = lcoe_difference_df.loc[(lcoe_df[cols[0]] == x_val) & (lcoe_difference_df[cols[1]]== y_val)]
        z[y_i,x_i] = df_temp['LCOE difference (%)'].iat[0]

fig, ax = plt.subplots(1, 1, dpi=300)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)

z_levels=13 

cs = ax.contourf(x*100, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x*100, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel('Hydrogen price ($/kg)')
ax.set_xlabel('Capacity Factor (%)')
#ax.set_xlim([0.02,0.2])

custom_xticks = list(np.arange(2,22,step=2))

ax.set_xticks(custom_xticks)
ax.tick_params(axis='both',direction='in')
#ax.set_ylim([0.5,3])
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label('LCOE difference (%)', fontsize=12)
ax.grid(color='lightgray')
# Highlights levels
#NGCT_text = ['TOC = $2400/kW @5% CF, LCOE = ','Aeroderivative @5% CF, LCOE = ','H-frame @5% CF, LCOE = ']

highlight_levels = [0] 
#highlight_levels = [round(lcoe_NGCT_H_frame_10percent_CF_EIA_capex,2), round(lcoe_NGCT_aero_10percent_CF_EIA_capex,2), round(lcoe_NGCT_2400_10percent_CF_EIA_capex,2)]                   # %%%%%%%%%%
#highlight_levels = [0] 
#highlight_levels = [round(lcoe_NGCT_2400_10percent_CF_EIA_capex,2)]  

#highlight = ax.contour(x*100, y, z, levels=highlight_levels, colors = [ 'black', 'black', 'black'], linestyles=[ 'dashed', 'dashdot', 'solid'], linewidths = [1, 1, 1])
highlight = ax.contour(x*100, y, z, levels=highlight_levels, colors = ['black'], linestyles=[ 'solid'], linewidths = [1])
#highlight_labels = ["Industrial CT @10%CF = 0.34", "Aeroderivative CT @10%CF = 0.59", "Industrial CT @5%CF = 0.64"]
#highlight_labels = ['Industrial-frame @3.5% CF, LCOE = ' + str(highlight_levels[0]),'Aeroderivative @3.5% CF, LCOE = ' + str(highlight_levels[1]),'TOC = $2,400/kW @3.5% CF, LCOE = ' + str(highlight_levels[2])]
#highlight_labels = ['NGCT, TOC = $1,500/kW @3.5% CF']
#highlight_labels = [f"LCOE = {z}" for z in highlight_levels]
# handles, labels = highlight.legend_elements()

# if highlight_levels:
#     ax.legend(handles, highlight_labels, loc='upper right',reverse = True)

#plt.title('Separate stacks LCOE')

plt.savefig(plot_dir + 'contour_'+cost_scenario + '_' + str(year) + '_NGCTdifference.png')
plt.close()


[]



