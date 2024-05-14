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


            mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Total fuel cell sales (GW)'] = class_fuelcell_sales/1000
            if tempo_year == 2023:
                mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (GW)'] =class_fuelcell_sales/1000
            else:
                mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (GW)'] = \
                    mdhd_FCV_sales.loc[(mdhd_FCV_sales['Year']== tempo_year-1) & (mdhd_FCV_sales['Scenario']==scenario) & (mdhd_FCV_sales['Vehicle Class']==tempo_class),'Cumulative fuel cell capacity (GW)'].tolist()[0] + class_fuelcell_sales/1000

            []

mdhd_FCV_sales_grouped = mdhd_FCV_sales.groupby(['Year','Scenario'],as_index=False).sum().drop(['Vehicle Class'],axis=1)

mdhd_FCV_sales_grouped_mid = mdhd_FCV_sales_grouped.loc[mdhd_FCV_sales_grouped['Scenario']=='Central - with IRA']
mdhd_FCV_sales_grouped_low = mdhd_FCV_sales_grouped.loc[mdhd_FCV_sales_grouped['Scenario']=='Cons. ZEV Technology']
mdhd_FCV_sales_grouped_high = mdhd_FCV_sales_grouped.loc[mdhd_FCV_sales_grouped['Scenario']=='No EV-150']

# Global Plot Settings
font = 'Arial'
title_size = 14
axis_label_size = 14
legend_size = 12
tick_size = 14
tickfontsize = 14
resolution = 150
fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(mdhd_FCV_sales_grouped_mid['Year'],mdhd_FCV_sales_grouped_mid['Total fuel cell sales (GW)'])
ax.plot(mdhd_FCV_sales_grouped_low['Year'],mdhd_FCV_sales_grouped_low['Total fuel cell sales (GW)'])
ax.plot(mdhd_FCV_sales_grouped_high['Year'],mdhd_FCV_sales_grouped_high['Total fuel cell sales (GW)'])
fig.legend(['Mid FC deployment','Low FC deployment','High FC deployment'])
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_MDHD_sales.png',pad_inches = 0.1,bbox_inches='tight')

fig,ax = plt.subplots(1,1,dpi = resolution)
ax.plot(mdhd_FCV_sales_grouped_mid['Year'],mdhd_FCV_sales_grouped_mid['Cumulative fuel cell capacity (GW)'])
ax.plot(mdhd_FCV_sales_grouped_low['Year'],mdhd_FCV_sales_grouped_low['Cumulative fuel cell capacity (GW)'])
ax.plot(mdhd_FCV_sales_grouped_high['Year'],mdhd_FCV_sales_grouped_high['Cumulative fuel cell capacity (GW)'])
fig.legend(['Mid FC deployment','Low FC deployment','High FC deployment'])
fig.tight_layout()
fig.savefig(plot_dir + 'fuelcell_MDHD_cumulativecapacity.png',pad_inches = 0.1,bbox_inches='tight')
[]