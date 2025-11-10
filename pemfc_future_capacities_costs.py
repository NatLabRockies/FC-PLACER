# Evan Reznicek
# May 13, 2024
# Calculates future PEM fuel cell capacities and costs

import numpy as np
import math
import pandas as pd

import matplotlib.pyplot as plt
import matplotlib.colors as mcolorsg
import matplotlib.ticker as ticker
import matplotlib.axes as axes

#cost_method = 'custom'
cost_method = 'ATB'

data_dir = '../Future fuel cell cost data/'
plot_dir = data_dir + 'Capacity plots/'

mdhd_FCV_sales = pd.read_csv(data_dir + 'ledna_muratori_2024_vehiclesales.csv', index_col=None)
mdhd_FCV_sales = mdhd_FCV_sales.loc[mdhd_FCV_sales['Technology'] == 'FCEV']

mdhd_FCV_sales = mdhd_FCV_sales.groupby(["Year","Scenario","Vehicle Class"],as_index=False).sum().drop(['Market Segment','Technology','Unit'],axis=1)


autonomie_mdhd_fuelcellkW = pd.read_csv(data_dir + 'autonomie_MDHDTruck_results.csv',index_col = None,usecols = ['Year','Case','Purpose','RegCode','Class','Powertrain','Motor_Peak_kW','FuelCell_kW'])
autonomie_mdhd_fuelcellkW = autonomie_mdhd_fuelcellkW.loc[autonomie_mdhd_fuelcellkW['Powertrain'] == 'FCHEV']

tempo_autonomie_repvehicles = pd.read_csv(data_dir + 'ledna_muratori_autonomie_repvehicles.csv',index_col = 0)
tempo_classes = tempo_autonomie_repvehicles['TEMPO Class'].unique().tolist()

# Mid scenario
tempo_scenarios = ['Central - with IRA','Cons. ZEV Technology','No EV-150']
mdhd_FCV_sales = mdhd_FCV_sales.loc[mdhd_FCV_sales['Scenario'].isin(tempo_scenarios)]

tempo_years = mdhd_FCV_sales['Year'].unique().tolist()
tempo_years.sort()
autonomie_years = autonomie_mdhd_fuelcellkW['Year'].unique().tolist()
autonomie_years.sort()

LM_sales = {}
M_sales = {}
H_sales = {}
for tempo_year in tempo_years:
    for j in range(len(autonomie_years)):
        if j < len(autonomie_years)-1:
            if autonomie_years[j+1] > tempo_year:
                autonomie_year = autonomie_years[j]
                break  
            else:
                autonomie_year = autonomie_years[j]

    for scenario in tempo_scenarios:
        if scenario == 'Cons. ZEV Technology':
            autonomie_case = 'High'
        else:
            autonomie_case = 'Low'

        mdhd_FCV_sales_year_scenario = mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']==tempo_year) & (mdhd_FCV_sales['Scenario']==scenario)]
        autonomie_mdhd_fuelcellkW_year_scenario = autonomie_mdhd_fuelcellkW.loc[(autonomie_mdhd_fuelcellkW['Year']==autonomie_year) & (autonomie_mdhd_fuelcellkW['Case']==autonomie_case) & (autonomie_mdhd_fuelcellkW['Purpose'].isin(tempo_autonomie_repvehicles['Purpose'].tolist()))]

        for tempo_class in tempo_classes:
            autonomie_vehicles = tempo_autonomie_repvehicles.loc[tempo_autonomie_repvehicles['TEMPO Class']==tempo_class,'Purpose'].tolist()
            tempo_class_sales = mdhd_FCV_sales_year_scenario.loc[mdhd_FCV_sales_year_scenario['Vehicle Class']==tempo_class,'Vehicle Sales'].tolist()[0]
            autonomie_fuelcell_capacities = {}
            tempo_vehicle_salesportion = {}
            class_fuelcell_sales = 0
            for vehicle in autonomie_vehicles:
                autonomie_fuelcell_capacities[vehicle] = autonomie_mdhd_fuelcellkW_year_scenario.loc[autonomie_mdhd_fuelcellkW_year_scenario['Purpose']==vehicle,'FuelCell_kW'].tolist()[0]
                tempo_vehicle_salesportion[vehicle] = tempo_autonomie_repvehicles.loc[tempo_autonomie_repvehicles['Purpose']==vehicle,'Portion of TEMPO Class'].tolist()[0]
                class_fuelcell_sales = class_fuelcell_sales + autonomie_fuelcell_capacities[vehicle]*tempo_vehicle_salesportion[vehicle]*tempo_class_sales


            mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Total fuel cell sales (MW)'] = class_fuelcell_sales
            if tempo_year == 2023:
                mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (MW)'] =class_fuelcell_sales
            else:
                mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (MW)'] = \
                    mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year-1) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (MW)'].tolist()[0] + class_fuelcell_sales

            []

mdhd_FCV_sales_grouped = mdhd_FCV_sales.groupby(['Year','Scenario'],as_index=False).sum().drop(['Vehicle Class'],axis=1)

mdhd_FCV_sales_grouped_mid = mdhd_FCV_sales_grouped.loc[(mdhd_FCV_sales_grouped['Scenario']=='Central - with IRA') & (mdhd_FCV_sales_grouped['Year']>=2025)].set_index('Year')
mdhd_FCV_sales_grouped_low = mdhd_FCV_sales_grouped.loc[(mdhd_FCV_sales_grouped['Scenario']=='Cons. ZEV Technology') & (mdhd_FCV_sales_grouped['Year']>=2025)].set_index('Year')
mdhd_FCV_sales_grouped_high = mdhd_FCV_sales_grouped.loc[(mdhd_FCV_sales_grouped['Scenario']=='No EV-150') & (mdhd_FCV_sales_grouped['Year']>=2025)].set_index('Year')

# Correct mid case sales to high case sales
#mdhd_FCV_sales_grouped_high.loc[2025:2033,'Cumulative fuel cell capacity (MW)'] = mdhd_FCV_sales_grouped_mid.loc[2025:2033,'Cumulative fuel cell capacity (MW)']
mdhd_FCV_sales_grouped_mid.loc[2025:2033,'Cumulative fuel cell capacity (MW)'] = mdhd_FCV_sales_grouped_high.loc[2025:2033,'Cumulative fuel cell capacity (MW)']

atb_2024_fuelcellcosts = pd.read_csv(data_dir + 'transportation_ATB_2024_fuelcellcosts_updated.csv', index_col='Year')
atb_2024_invertercosts = pd.read_csv(data_dir + 'electricity_atb_2024_invertercosts.csv', index_col='Year')

#current_inverter_cost_USDpkW = 64.92
current_inverter_cost_USDpkW = 65
current_transformer_cost_USDpkW = 38.84
current_invtrans_global_capacity_GW = 1500

[]
start_year = 2025
end_year = 2050
atb_2024_fuelcellcost_high_interpolated = {}
atb_2024_fuelcellcost_mid_interpolated = {}
atb_2024_fuelcellcost_low_interpolated = {}
atb_2024_invertercost_high_interpolated = {}
atb_2024_invertercost_mid_interpolated = {}
atb_2024_invertercost_low_interpolated = {}
atb_2024_transformercost_high_interpolated = {}
atb_2024_transformercost_mid_interpolated = {}
atb_2024_transformercost_low_interpolated = {}

atb_2024_fuelcellcost_interpolated = pd.DataFrame()
for year in range(start_year,end_year+1):
    if year <= max(atb_2024_fuelcellcosts.index):
        atb_2024_fuelcellcost_high_interpolated[year] = np.interp(year,atb_2024_fuelcellcosts.index,atb_2024_fuelcellcosts['High'])
        atb_2024_fuelcellcost_mid_interpolated[year] = np.interp(year,atb_2024_fuelcellcosts.index,atb_2024_fuelcellcosts['Mid'])
        atb_2024_fuelcellcost_low_interpolated[year] = np.interp(year,atb_2024_fuelcellcosts.index,atb_2024_fuelcellcosts['Low'])
        atb_2024_invertercost_high_interpolated[year] = np.interp(year,atb_2024_invertercosts.index,atb_2024_invertercosts['High'])
        atb_2024_invertercost_mid_interpolated[year] = np.interp(year,atb_2024_invertercosts.index,atb_2024_invertercosts['Mid'])
        atb_2024_invertercost_low_interpolated[year] = np.interp(year,atb_2024_invertercosts.index,atb_2024_invertercosts['Low'])
        atb_2024_transformercost_high_interpolated[year] = current_transformer_cost_USDpkW
        atb_2024_transformercost_mid_interpolated[year] = current_transformer_cost_USDpkW
        atb_2024_transformercost_low_interpolated[year] = current_transformer_cost_USDpkW
    else:
        atb_2024_fuelcellcost_high_interpolated[year] = atb_2024_fuelcellcosts.loc[year,'High']
        atb_2024_fuelcellcost_mid_interpolated[year] =atb_2024_fuelcellcosts.loc[year,'Mid']
        atb_2024_fuelcellcost_low_interpolated[year] =atb_2024_fuelcellcosts.loc[year,'Low']
        atb_2024_invertercost_high_interpolated[year] = atb_2024_invertercosts.loc[year,'High']
        atb_2024_invertercost_mid_interpolated[year] = atb_2024_invertercosts.loc[year,'Mid']
        atb_2024_invertercost_low_interpolated[year] = atb_2024_invertercosts.loc[year,'Low']
        atb_2024_transformercost_high_interpolated[year] = current_transformer_cost_USDpkW
        atb_2024_transformercost_mid_interpolated[year] = current_transformer_cost_USDpkW
        atb_2024_transformercost_low_interpolated[year] = current_transformer_cost_USDpkW
        []

atb_2024_fuelcellcost_interpolated = pd.DataFrame.from_dict([atb_2024_fuelcellcost_high_interpolated,atb_2024_fuelcellcost_mid_interpolated,atb_2024_fuelcellcost_low_interpolated]).T.rename(columns = {0:'PEMFC high ($/kW)',1:'PEMFC mid ($/kW)',2:'PEMFC low ($/kW)'})
atb_2024_invertercost_interpolated = pd.DataFrame.from_dict([atb_2024_invertercost_high_interpolated,atb_2024_invertercost_mid_interpolated,atb_2024_invertercost_low_interpolated]).T.rename(columns = {0:'Inverter high ($/kW)',1:'Inverter mid ($/kW)',2:'Inverter low ($/kW)'})
atb_2024_transformercost_interpolated = pd.DataFrame.from_dict([atb_2024_transformercost_high_interpolated,atb_2024_transformercost_mid_interpolated,atb_2024_transformercost_low_interpolated]).T.rename(columns = {0:'Transformer high ($/kW)',1:'Transformer mid ($/kW)',2:'Transformer low ($/kW)'})
atb_2024_invertertransformercost_interpolated = pd.concat([atb_2024_invertercost_interpolated,atb_2024_transformercost_interpolated],axis=1)

# Global Plot Settings
font = 'Arial'
title_size = 14
axis_label_size = 14
legend_size = 12
tick_size = 14
tickfontsize = 14
resolution = 150
fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(mdhd_FCV_sales_grouped_mid['Total fuel cell sales (MW)'])
ax.plot(mdhd_FCV_sales_grouped_low['Total fuel cell sales (MW)'])
ax.plot(mdhd_FCV_sales_grouped_high['Total fuel cell sales (MW)'])
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM Fuel cell MDHD sales (MW)',fontname = font,fontsize = axis_label_size)
fig.legend(['Mid FC deployment','Low FC deployment','High FC deployment'])
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_MDHD_sales.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(mdhd_FCV_sales_grouped_mid['Cumulative fuel cell capacity (MW)'])
ax.plot(mdhd_FCV_sales_grouped_low['Cumulative fuel cell capacity (MW)'])
ax.plot(mdhd_FCV_sales_grouped_high['Cumulative fuel cell capacity (MW)'])
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM fuel cell MDHD cumulative capacity (MW)',fontname = font,fontsize = axis_label_size)
fig.legend(['Mid FC deployment','Low FC deployment','High FC deployment'])
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_MDHD_cumulativecapacity.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

# Read in grid data
grid_H2CT_mid = pd.read_csv(data_dir + 'Cambium23_Decarb100by2035_annual_gea.csv',header = 5,index_col = None,usecols = ['gea','t','h2-ct_MW'])
grid_H2CT_mid = grid_H2CT_mid.groupby(['t'],as_index=False).sum().drop(['gea'],axis=1)

grid_H2CT_mid_interpolated = {}
grid_mid_years = grid_H2CT_mid['t'].tolist()
grid_mid_cap = grid_H2CT_mid['h2-ct_MW'].tolist()
for year in range(grid_mid_years[0],grid_mid_years[-1]+1):
    grid_H2CT_mid_interpolated[year] = np.interp(year,grid_mid_years,grid_mid_cap)
    []

grid_H2CT_mid_interpolated = pd.DataFrame.from_dict(grid_H2CT_mid_interpolated,orient='index',columns = ['H2 CT capacity (MW)'])

grid_H2CT_high = pd.read_csv(data_dir + '2035study_NoCDR_annual_state.csv',index_col = None,usecols = ['state','t','h2_new_cap_MW'])
grid_H2CT_high = grid_H2CT_high.groupby(['t'],as_index = False).sum().drop(['state'],axis=1)

#mdhd_FCV_sales_grouped_mid.loc[2025:2033,'Cumulative fuel cell capacity (MW)'] = mdhd_FCV_sales_grouped_high.loc[2025:2033,'Cumulative fuel cell capacity (MW)']

grid_H2CT_high = grid_H2CT_high.loc[grid_H2CT_high['t'] >= 2025]
grid_H2CT_high = grid_H2CT_high.set_index('t')
#grid_H2CT_high.loc[2025:2033,'h2_new_cap_MW'] = grid_H2CT_mid_interpolated.loc[2025:2033,'H2 CT capacity (MW)']



# Combined PEMFC capacity projections
current_PEMFC_cumulative_capacity_MW = 13500
current_PEMFC_capital_cost_USDpkW = 247.6

years = grid_H2CT_high.index.tolist()

cumulative_capacity_MW_low = {}
cumulative_capacity_MW_mid = {}
cumulative_capacity_MW_high = {}

pem_LR = {}
pem_LR['low']=0.14
pem_LR['mid']=0.17
pem_LR['high'] = 0.2

pem_future_costs_low = {}
pem_future_costs_mid = {}
pem_future_costs_high = {}


for year in years:
    if year == 2025:
        cumulative_capacity_MW_low[year] = current_PEMFC_cumulative_capacity_MW
        cumulative_capacity_MW_mid[year] = current_PEMFC_cumulative_capacity_MW
        cumulative_capacity_MW_high[year] = current_PEMFC_cumulative_capacity_MW
        pem_future_costs_low[year] = current_PEMFC_capital_cost_USDpkW
        pem_future_costs_mid[year] = current_PEMFC_capital_cost_USDpkW
        pem_future_costs_high[year] = current_PEMFC_capital_cost_USDpkW
    else:
        # Future cumulative capacity
        cumulative_capacity_MW_low[year] = current_PEMFC_cumulative_capacity_MW + mdhd_FCV_sales_grouped_low.loc[year, 'Cumulative fuel cell capacity (MW)']
        cumulative_capacity_MW_mid[year] = current_PEMFC_cumulative_capacity_MW + mdhd_FCV_sales_grouped_mid.loc[year, 'Cumulative fuel cell capacity (MW)']\
                                     + grid_H2CT_mid_interpolated.loc[year,'H2 CT capacity (MW)']
        cumulative_capacity_MW_high[year] = current_PEMFC_cumulative_capacity_MW + mdhd_FCV_sales_grouped_high.loc[year, 'Cumulative fuel cell capacity (MW)']\
                                     + grid_H2CT_high.loc[year,'h2_new_cap_MW']
        # Future cost ($/kW)
        pem_future_costs_low[year] = current_PEMFC_capital_cost_USDpkW*(1-pem_LR['low'])**(math.log(cumulative_capacity_MW_low[year]/current_PEMFC_cumulative_capacity_MW)/math.log(2))
        pem_future_costs_mid[year] = current_PEMFC_capital_cost_USDpkW*(1-pem_LR['mid'])**(math.log(cumulative_capacity_MW_mid[year]/current_PEMFC_cumulative_capacity_MW)/math.log(2))
        pem_future_costs_high[year] = current_PEMFC_capital_cost_USDpkW*(1-pem_LR['high'])**(math.log(cumulative_capacity_MW_high[year]/current_PEMFC_cumulative_capacity_MW)/math.log(2))


cumulative_capacity_MW_low = pd.DataFrame.from_dict(cumulative_capacity_MW_low,orient='index',columns = ['Cumulative capacity low deployment (MW)'])
cumulative_capacity_MW_mid = pd.DataFrame.from_dict(cumulative_capacity_MW_mid,orient='index',columns = ['Cumulative capacity mid deployment (MW)'])
cumulative_capacity_MW_high = pd.DataFrame.from_dict(cumulative_capacity_MW_high,orient='index',columns = ['Cumulative capacity high deployment (MW)'])

pem_future_costs_low = pd.DataFrame.from_dict(pem_future_costs_low,orient = 'index',columns = ['PEMFC high ($/kW)']) #Low deployment yields high cost
pem_future_costs_mid = pd.DataFrame.from_dict(pem_future_costs_mid,orient = 'index',columns = ['PEMFC mid ($/kW)'])
pem_future_costs_high = pd.DataFrame.from_dict(pem_future_costs_high,orient = 'index',columns = ['PEMFC low ($/kW)']) #High deployment yields low cost

cumulative_capacity_MW = pd.concat([cumulative_capacity_MW_low,cumulative_capacity_MW_mid,cumulative_capacity_MW_high],axis = 1)
pem_future_costs_USDpkW = pd.concat([pem_future_costs_low,pem_future_costs_mid,pem_future_costs_high],axis=1)
[]



if cost_method == 'custom':
    pem_future_costs_USDpkW.to_csv('input_data/raw/pemfc_future_cost_estimates.csv')
else:
    atb_2024_fuelcellcost_interpolated.to_csv('input_data/raw/pemfc_future_cost_estimates.csv')

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(cumulative_capacity_MW['Cumulative capacity low deployment (MW)']*0.001,label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(cumulative_capacity_MW['Cumulative capacity mid deployment (MW)']*0.001,label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(cumulative_capacity_MW['Cumulative capacity high deployment (MW)']*0.001,label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM fuel cell cumulative capacity (GW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper left')
#fig.legend(['Low FC deployment','Mid FC deployment','High FC deployment'],ncol = 1,prop = {'family':'Arial','size':7}, loc='upper left')
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_total_cumulativecapacity.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(pem_future_costs_USDpkW['PEMFC high ($/kW)'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(pem_future_costs_USDpkW['PEMFC mid ($/kW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(pem_future_costs_USDpkW['PEMFC low ($/kW)'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM Fuel cell system cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_future_costs.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]



fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(pem_future_costs_USDpkW['PEMFC high ($/kW)'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(pem_future_costs_USDpkW['PEMFC mid ($/kW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(pem_future_costs_USDpkW['PEMFC low ($/kW)'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.plot(atb_2024_fuelcellcosts['Low'],label = 'Transportation ATB low cost',marker = '^',markersize = 6,linestyle = 'none',color = 'darkslategrey')
ax.plot(atb_2024_fuelcellcosts['Mid'],label = 'Transportation ATB mid cost',marker = 'p',markersize = 6,linestyle = 'none',color = 'orange')
ax.plot(atb_2024_fuelcellcosts['High'],label = 'Transportation ATB high cost',marker = 'P',markersize = 6,linestyle = 'none',color = 'darkblue')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM Fuel cell module cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_future_costs_vsATB.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(atb_2024_fuelcellcost_interpolated['PEMFC high ($/kW)'],label = 'Conservative',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.plot(atb_2024_fuelcellcost_interpolated['PEMFC mid ($/kW)'],label = 'Mid',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(atb_2024_fuelcellcost_interpolated['PEMFC low ($/kW)'],label = 'Advanced',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('PEM fuel cell module cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_future_costs_ATB.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

[]

# Inverter and transformer costs

invtrans_future_capacity = pd.read_csv(data_dir + 'EIA_IEO_2023_Installed_generating_capacity_Renewables_Solar.csv', header = 4,index_col=None)
invtrans_future_capacity = invtrans_future_capacity.loc[invtrans_future_capacity['Year']>= 2025].set_index('Year').sort_index()
invtrans_future_capacity = invtrans_future_capacity.rename(columns = {'Total World: Reference gigawatts':'Inverter/transformer capacity mid (GW)','Total World: High zero-carbon technology cost gigawatts':'Inverter/transformer capacity low (GW)','Total World: Low zero-carbon technology cost gigawatts':'Inverter/transformer capacity high (GW)'})

# Add PEMFC plant capacity
for year in years:
    if year >= 2025:
        invtrans_future_capacity.loc[year,'Inverter/transformer capacity mid (GW)'] = invtrans_future_capacity.loc[year,'Inverter/transformer capacity mid (GW)'] + grid_H2CT_mid_interpolated.loc[year,'H2 CT capacity (MW)']*0.001
        invtrans_future_capacity.loc[year,'Inverter/transformer capacity high (GW)'] = invtrans_future_capacity.loc[year,'Inverter/transformer capacity high (GW)'] + grid_H2CT_high.loc[year,'h2_new_cap_MW']*0.001

        []

imvt_LR = {}
imvt_LR['low']=0.18
imvt_LR['mid']=0.19
imvt_LR['high'] = 0.2

inverter_future_costs_low = {}
inverter_future_costs_mid = {}
inverter_future_costs_high = {}
transformer_future_costs_low = {}
transformer_future_costs_mid = {}
transformer_future_costs_high = {}

for year in years:
    if year == 2025:
        inverter_future_costs_low[year] = current_inverter_cost_USDpkW
        inverter_future_costs_mid[year] = current_inverter_cost_USDpkW
        inverter_future_costs_high[year] = current_inverter_cost_USDpkW
        transformer_future_costs_low[year] = current_transformer_cost_USDpkW
        transformer_future_costs_mid[year] = current_transformer_cost_USDpkW
        transformer_future_costs_high[year] = current_transformer_cost_USDpkW

    else:
        # Future cost ($/kW)
        inverter_future_costs_low[year] = current_inverter_cost_USDpkW*(1-imvt_LR['low'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity low (GW)']/current_invtrans_global_capacity_GW)/math.log(2))
        inverter_future_costs_mid[year] = current_inverter_cost_USDpkW*(1-imvt_LR['mid'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity mid (GW)']/current_invtrans_global_capacity_GW)/math.log(2))
        inverter_future_costs_high[year] = current_inverter_cost_USDpkW*(1-imvt_LR['high'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity high (GW)']/current_invtrans_global_capacity_GW)/math.log(2))

        transformer_future_costs_low[year] = current_transformer_cost_USDpkW*(1-imvt_LR['low'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity low (GW)']/current_invtrans_global_capacity_GW)/math.log(2))
        transformer_future_costs_mid[year] = current_transformer_cost_USDpkW*(1-imvt_LR['mid'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity mid (GW)']/current_invtrans_global_capacity_GW)/math.log(2))
        transformer_future_costs_high[year] = current_transformer_cost_USDpkW*(1-imvt_LR['high'])**(math.log(invtrans_future_capacity.loc[year,'Inverter/transformer capacity high (GW)']/current_invtrans_global_capacity_GW)/math.log(2))

inverter_future_costs_low = pd.DataFrame.from_dict(inverter_future_costs_low,orient = 'index',columns = ['Inverter high ($/kW)'])
inverter_future_costs_mid = pd.DataFrame.from_dict(inverter_future_costs_mid,orient = 'index',columns = ['Inverter mid ($/kW)'])
inverter_future_costs_high = pd.DataFrame.from_dict(inverter_future_costs_high,orient = 'index',columns = ['Inverter low ($/kW)'])

transformer_future_costs_low = pd.DataFrame.from_dict(transformer_future_costs_low,orient = 'index',columns = ['Transformer high ($/kW)'])
transformer_future_costs_mid = pd.DataFrame.from_dict(transformer_future_costs_mid,orient = 'index',columns = ['Transformer mid ($/kW)'])
transformer_future_costs_high = pd.DataFrame.from_dict(transformer_future_costs_high,orient = 'index',columns = ['Transformer low ($/kW)'])

inv_trans_future_costs = pd.concat([inverter_future_costs_low,inverter_future_costs_mid,inverter_future_costs_high,transformer_future_costs_low,transformer_future_costs_mid,transformer_future_costs_high],axis = 1)

if cost_method == 'custom':
    inv_trans_future_costs.to_csv('input_data/raw/invtrans_future_cost_estimates.csv')
else: 
    atb_2024_invertertransformercost_interpolated.to_csv('input_data/raw/invtrans_future_cost_estimates.csv')

[]

invtrans_future_capacity.loc[year,'Inverter/transformer capacity mid (GW)']

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(invtrans_future_capacity['Inverter/transformer capacity low (GW)'],label = 'Low deployment',marker = 's',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(invtrans_future_capacity['Inverter/transformer capacity mid (GW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(invtrans_future_capacity['Inverter/transformer capacity high (GW)'],label = 'High deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkslategrey')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Inverter/MVT cumulative capacity (GW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper left')
#fig.legend(['Low FC deployment','Mid FC deployment','High FC deployment'],ncol = 1,prop = {'family':'Arial','size':7}, loc='upper left')
fig.tight_layout()
fig.savefig(plot_dir + 'invertermvt_total_cumulativecapacity.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(inv_trans_future_costs['Inverter high ($/kW)'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(inv_trans_future_costs['Inverter mid ($/kW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(inv_trans_future_costs['Inverter low ($/kW)'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Inverter cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'inverter_future_costs.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]



fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(inv_trans_future_costs['Inverter high ($/kW)'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(inv_trans_future_costs['Inverter mid ($/kW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(inv_trans_future_costs['Inverter low ($/kW)'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.plot(atb_2024_invertercosts['Low'],label = 'Electricity ATB low cost',marker = '^',markersize = 6,linestyle = 'none',color = 'darkslategrey')
ax.plot(atb_2024_invertercosts['Mid'],label = 'Electricity ATB mid cost',marker = 'p',markersize = 6,linestyle = 'none',color = 'orange')
ax.plot(atb_2024_invertercosts['High'],label = 'Electricity ATB high cost',marker = 'P',markersize = 6,linestyle = 'none',color = 'darkblue')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Inverter cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'inverter_future_costs_vsatb.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(atb_2024_invertertransformercost_interpolated['Inverter high ($/kW)'],label = 'Conservative',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.plot(atb_2024_invertertransformercost_interpolated['Inverter mid ($/kW)'],label = 'Mid',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(atb_2024_invertertransformercost_interpolated['Inverter low ($/kW)'],label = 'Advanced',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Inverter cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='lower left')
fig.tight_layout()
fig.savefig(plot_dir + 'inverter_future_costs_ATB.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(inv_trans_future_costs['Transformer low ($/kW)'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(inv_trans_future_costs['Transformer mid ($/kW)'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(inv_trans_future_costs['Transformer high ($/kW)'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Transformer cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'transformer_future_costs.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)
[]

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(atb_2024_invertertransformercost_interpolated['Transformer low ($/kW)'],label = 'Advance',marker = 'd',markersize = 4,linestyle = '-',color='darkslategrey')
ax.plot(atb_2024_invertertransformercost_interpolated['Transformer mid ($/kW)'],label = 'Mid',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(atb_2024_invertertransformercost_interpolated['Transformer high ($/kW)'],label = 'Conservative',marker = 's',markersize = 4,linestyle = '-',color='darkblue')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('Transformer cost ($/kW)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
fig.tight_layout()
fig.savefig(plot_dir + 'transformer_future_costs_ATB.png',pad_inches = 0.1,bbox_inches='tight')
plt.close(fig = None)

[]