# Evan Reznicek
# July 3, 2023
# Bar charts of plant costs ($/kW)

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolorsg
import matplotlib.ticker as ticker
import matplotlib.axes as axes
import sqlite3

# Establish plot directory
plot_directory = 'Plots//'

# Read in results
results_dir = 'results/Results for plotting'
# Read in the summary data from the electrolysis case database
conn = sqlite3.connect(results_dir+'/Default_summary.db')
results_sum  = pd.read_sql_query("SELECT * From Summary",conn)

conn.commit()
conn.close()

# Separate results into individual scenarios
results_sum_middeployment = results_sum.loc[results_sum['Deployment case']=='middeployment'].set_index('Year')
results_sum_lowdeployment = results_sum.loc[results_sum['Deployment case']=='lowdeployment'].set_index('Year')
results_sum_highdeployment = results_sum.loc[results_sum['Deployment case']=='highdeployment'].set_index('Year')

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

ax.plot(results_sum_lowdeployment['Total System Cost'],label = 'Low deployment',marker = 'd',markersize = 4,linestyle = '-',color='darkblue')
ax.plot(results_sum_middeployment['Total System Cost'],label = 'Mid deployment',marker = '.',markersize = 4,linestyle = '-', color='orange')
ax.plot(results_sum_highdeployment['Total System Cost'],label = 'High deployment',marker = 's',markersize = 4,linestyle = '-',color='darkslategrey')

ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xticks(np.arange(0 , 26, 5))
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('System total installed cost ($2022/kW-AC)',fontname = font,fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
ax.set_ylim([700,1400])
ax.margins(x=0)
ax.tick_params(axis = 'x',which='major',pad=10)
plt.tight_layout()
plt.savefig(plot_directory +'total_cost_vs_time_allscenarios.png',pad_inches = 0.1)
plt.close(fig = None)
[]
# costs_per_kw = pd.read_csv('results//costs_per_kw.csv', index_col=0)

# costs_per_kw = costs_per_kw.transpose()
# #costs_per_kw = costs_per_kw.rename(columns={'index':'Location'})
# #costs_per_kw = costs_per_kw.index.rename('Location',inplace = True)

years = results_sum_middeployment.index.values.tolist()

fuelcellstack = np.array(results_sum_middeployment['Fuel cell stack cost'].values.tolist())
inverter_mvt = np.array(results_sum_middeployment['Inverter/MVT cost'].values.tolist())
cooling = np.array(results_sum_middeployment['Cooling cost'].values.tolist())
struct_bos = np.array(results_sum_middeployment['Structural BOS'].values.tolist())
elec_bos = np.array(results_sum_middeployment['Electrical BOS'].values.tolist())
install = np.array(results_sum_middeployment['Install Labor & Equipment'].values.tolist())
epc_costs = np.array(results_sum_middeployment['EPC Costs'].values.tolist())
land = np.array(results_sum_middeployment['Land Acquisition'].values.tolist())
permitting = np.array(results_sum_middeployment['Permitting Fee (if any)'].values.tolist())
intercon_trans = np.array(results_sum_middeployment['Transmission and Interconnection'].values.tolist())
#interconnection = np.array(results_sum_middeployment['Interconnection Fee'].values.tolist())
#transmission = np.array(results_sum_middeployment['Transmission Line (if any)'].values.tolist())
contingency = np.array(results_sum_middeployment['Contingency'].values.tolist())
salestax = np.array(results_sum_middeployment['Sale Tax (if any)'].values.tolist())
# dev_overhead = np.array(results_sum_middeployment['Developer Overhead'].values.tolist())
# epc_profit = np.array(results_sum_middeployment['EPC/Developer Net Profit'].values.tolist())
total = np.array(results_sum_middeployment['Total System Cost'].values.tolist())

[]
#total_overhead_profit = epc_overhead+dev_overhead+epc_profit
#intercon_trans = interconnection+transmission

categories = np.vstack([intercon_trans,epc_costs,salestax,contingency,permitting,land,install,elec_bos,struct_bos,cooling,inverter_mvt,fuelcellstack])
plot_labels = ['Interconnect & transmission','EPC costs','Sales tax','Contingency','Permitting','Land','Install Labor & Equipment','Electrical BOS','Structural BOS','Cooling','Inverter & MVT','Fuel cell module']

colors = ['midnightblue','darkslategray','darkgreen','teal','indigo','palevioletred','sienna','darkgoldenrod','steelblue','deepskyblue','gold','darkturquoise']

fig, ax = plt.subplots(1,1,dpi = resolution)
fig.tight_layout()

ax = plt.gca()
ax.stackplot(years, categories, labels=plot_labels,colors = colors)
ax.plot(years,total,color='black')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xticks(np.arange(0 , 26, 5))
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('System total installed ($2022/kW-AC)',fontname = font,fontsize = axis_label_size)
handles, labels = ax.get_legend_handles_labels()
#ax.legend(reversed(handles), reversed(labels), ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
ax.legend(handles[::-1], labels[::-1], ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
#ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
ax.set_ylim([0,1400])
ax.margins(x=0)
ax.tick_params(axis = 'x',which='major',pad=10)
plt.tight_layout()
plt.savefig(plot_directory +'cost_breakdown_vs_time.png',pad_inches = 0.1)
plt.close(fig = None)
[]
# # Global Plot Settings
# font = 'Arial'
# title_size = 20
# axis_label_size = 16
# legend_size = 12
# tick_size = 10
# tickfontsize = 16
# resolution = 150

# width = 0.5

# fig, ax = plt.subplots(1,1,figsize=(3,6), dpi= resolution)

# ax.bar(labels,fuelcellstack,width,label='Fuel cell stacks',edgecolor='dimgray',color='dimgrey')
# barbottom=fuelcellstack
# ax.bar(labels,inverter,width,bottom=barbottom,label = 'Inverters',edgecolor='steelblue',color='deepskyblue')
# barbottom=barbottom+inverter
# ax.bar(labels,cooling,width,bottom=barbottom,label='Cooling',edgecolor='black',color='navy')
# barbottom=barbottom+cooling
# ax.bar(labels,struct_bos,width,bottom=barbottom,label='Structural BOS',edgecolor='cadetblue',color='lightseagreen')
# barbottom=barbottom+struct_bos
# ax.bar(labels,elec_bos,width,bottom=barbottom,label='Electrical BOS',edgecolor='goldenrod',color='gold')
# barbottom=barbottom+elec_bos
# ax.bar(labels,install,width,bottom=barbottom,label='Installation',edgecolor='peru',color='darkorange')
# barbottom=barbottom+install
# ax.bar(labels,total_overhead_profit,width,bottom=barbottom,label='EPC/Developer Overhead and Profit',edgecolor = 'palevioletred', color='palevioletred')
# barbottom=barbottom+total_overhead_profit
# ax.bar(labels,permitting,width,bottom=barbottom,label='Permitting',edgecolor='crimson',color='crimson')
# barbottom=barbottom+permitting
# ax.bar(labels,intercon_trans,width,bottom=barbottom,label='Interconnection Fee and Transmission',edgecolor='darkturquoise',color='darkturquoise')
# barbottom=barbottom+intercon_trans
# ax.bar(labels,contingency,width,bottom=barbottom,label='Contingency',edgecolor='darkslategray',color='darkslategray')
# barbottom=barbottom+contingency
# ax.bar(labels,salestax,width,bottom=barbottom,label='Sales Tax',edgecolor='teal',color='teal')
# barbottom=barbottom+salestax

# filename = '100MW_current'
# ax.set_ylabel('Total Overnight Cost ($/kWnet)', fontname = font, fontsize = axis_label_size)
# ax.set_xlabel('Location', fontname = font, fontsize = axis_label_size)
# ax.legend(fontsize = legend_size, ncol = 2, prop = {'family':'Arial','size':7},loc='upper right')
# #max_y = np.max(barbottom)
# #ax.set_ylim([-2,16])
# ax.tick_params(axis = 'y',labelsize = 10,direction = 'in')
# ax.tick_params(axis = 'x',labelsize = 10,direction = 'in',rotation = 45)
# plt.tight_layout()
# plt.savefig(plot_directory +filename+'.png',pad_inches = 0.1)
# plt.close(fig = None)

[]


fuelcellstack_high = np.array(results_sum_highdeployment['Fuel cell stack cost'].values.tolist())
inverter_mvt_high = np.array(results_sum_highdeployment['Inverter/MVT cost'].values.tolist())
cooling_high = np.array(results_sum_highdeployment['Cooling cost'].values.tolist())
struct_bos_high = np.array(results_sum_highdeployment['Structural BOS'].values.tolist())
elec_bos_high = np.array(results_sum_highdeployment['Electrical BOS'].values.tolist())
install_high = np.array(results_sum_highdeployment['Install Labor & Equipment'].values.tolist())
epc_high = np.array(results_sum_highdeployment['EPC Costs'].values.tolist())
land_high = np.array(results_sum_highdeployment['Land Acquisition'].values.tolist())
permitting_high = np.array(results_sum_highdeployment['Permitting Fee (if any)'].values.tolist())
intercon_trans_high = np.array(results_sum_highdeployment['Transmission and Interconnection'].values.tolist())
#interconnection = np.array(results_sum_middeployment['Interconnection Fee'].values.tolist())
#transmission = np.array(results_sum_middeployment['Transmission Line (if any)'].values.tolist())
contingency_high = np.array(results_sum_highdeployment['Contingency'].values.tolist())
salestax_high = np.array(results_sum_highdeployment['Sale Tax (if any)'].values.tolist())
# dev_overhead_high = np.array(results_sum_highdeployment['Developer Overhead'].values.tolist())
# epc_profit_high = np.array(results_sum_highdeployment['EPC/Developer Net Profit'].values.tolist())
total_high = np.array(results_sum_highdeployment['Total System Cost'].values.tolist())

[]
#total_overhead_profit_high = epc_overhead_high+dev_overhead_high+epc_profit_high

categories_high = np.vstack([intercon_trans_high,epc_high,salestax_high,contingency_high,permitting_high,land_high,install_high,elec_bos_high,struct_bos_high,cooling_high,inverter_mvt_high,fuelcellstack_high])

fig, ax = plt.subplots(1,1,dpi = resolution)
fig.tight_layout()

ax = plt.gca()
ax.stackplot(years, categories_high, labels=plot_labels,colors = colors)
ax.plot(years,total_high,color='black')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xticks(np.arange(0 , 26, 5))
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('System total installed cost ($2022/kW-AC)',fontname = font,fontsize = axis_label_size)
handles, labels = ax.get_legend_handles_labels()
#ax.legend(reversed(handles), reversed(labels), ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
ax.legend(handles[::-1], labels[::-1], ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
#ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
ax.set_ylim([0,1400])
ax.margins(x=0)
ax.tick_params(axis = 'x',which='major',pad=10)
plt.tight_layout()
plt.savefig(plot_directory +'cost_breakdown_vs_time_highdeployment.png',pad_inches = 0.1)
plt.close(fig = None)

fuelcellstack_low = np.array(results_sum_lowdeployment['Fuel cell stack cost'].values.tolist())
inverter_mvt_low = np.array(results_sum_lowdeployment['Inverter/MVT cost'].values.tolist())
cooling_low = np.array(results_sum_lowdeployment['Cooling cost'].values.tolist())
struct_bos_low = np.array(results_sum_lowdeployment['Structural BOS'].values.tolist())
elec_bos_low = np.array(results_sum_lowdeployment['Electrical BOS'].values.tolist())
install_low = np.array(results_sum_lowdeployment['Install Labor & Equipment'].values.tolist())
epc_costs_low = np.array(results_sum_lowdeployment['EPC Costs'].values.tolist())
land_low = np.array(results_sum_lowdeployment['Land Acquisition'].values.tolist())
permitting_low = np.array(results_sum_lowdeployment['Permitting Fee (if any)'].values.tolist())
intercon_trans_low = np.array(results_sum_lowdeployment['Transmission and Interconnection'].values.tolist())
#interconnection = np.array(results_sum_middeployment['Interconnection Fee'].values.tolist())
#transmission = np.array(results_sum_middeployment['Transmission Line (if any)'].values.tolist())
contingency_low = np.array(results_sum_lowdeployment['Contingency'].values.tolist())
salestax_low = np.array(results_sum_lowdeployment['Sale Tax (if any)'].values.tolist())
# dev_overhead_low = np.array(results_sum_lowdeployment['Developer Overhead'].values.tolist())
# epc_profit_low = np.array(results_sum_lowdeployment['EPC/Developer Net Profit'].values.tolist())
total_low = np.array(results_sum_lowdeployment['Total System Cost'].values.tolist())

[]
#total_overhead_profit_low = epc_overhead_low+dev_overhead_low+epc_profit_low

categories_low = np.vstack([intercon_trans_low,epc_costs_low,salestax_low,contingency_low,permitting_low,land_low,install_low,elec_bos_low,struct_bos_low,cooling_low,inverter_mvt_low,fuelcellstack_low])

fig, ax = plt.subplots(1,1,dpi = resolution)
fig.tight_layout()

ax = plt.gca()
ax.stackplot(years, categories_low, labels=plot_labels,colors = colors)
ax.plot(years,total_low,color='black')
ax.spines[['left','top','right','bottom']].set_linewidth(1.5)
ax.tick_params(axis = 'x',labelsize = tickfontsize,direction = 'in',width=1.5)
ax.tick_params(axis = 'y',labelsize = tickfontsize,direction = 'in',width = 1.5)
ax.set_xticks(np.arange(0 , 26, 5))
ax.set_xlabel('Year',fontname = font,fontsize = axis_label_size)
ax.set_ylabel('System total installed cost ($2022/kW-AC)',fontname = font,fontsize = axis_label_size)
handles, labels = ax.get_legend_handles_labels()
#ax.legend(reversed(handles), reversed(labels), ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
ax.legend(handles[::-1], labels[::-1], ncol = 1,prop = {'family':'Arial','size':7}, loc='upper right')
#ax.legend(fontsize = legend_size, ncol = 1, prop = {'family':'Arial','size':7},loc='upper right')
ax.set_ylim([0,1400])
ax.margins(x=0)
ax.tick_params(axis = 'x',which='major',pad=10)
plt.tight_layout()
plt.savefig(plot_directory +'cost_breakdown_vs_time_lowdeployment.png',pad_inches = 0.1)
plt.close(fig = None)