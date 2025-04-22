# Evan Reznicek
# July 3, 2023
# Bar charts of plant costs ($/kW)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Establish plot directory
plot_directory = 'Plots//'

# Read in results
costs_per_kw = pd.read_csv('results//costs_per_kw.csv', index_col=0)

costs_per_kw = costs_per_kw.transpose()
#costs_per_kw = costs_per_kw.rename(columns={'index':'Location'})
#costs_per_kw = costs_per_kw.index.rename('Location',inplace = True)

labels = costs_per_kw.index.values.tolist()

#['Location'].values.tolist()

fuelcellstack = np.array(costs_per_kw['Fuel cell stack cost'].values.tolist())
inverter = np.array(costs_per_kw['Inverter cost'].values.tolist())
cooling = np.array(costs_per_kw['Cooling cost'].values.tolist())
struct_bos = np.array(costs_per_kw['Structural BOS'].values.tolist())
elec_bos = np.array(costs_per_kw['Electrical BOS'].values.tolist())
install = np.array(costs_per_kw['Install Labor & Equipment'].values.tolist())
epc_overhead = np.array(costs_per_kw['Epc Overhead'].values.tolist())
land = np.array(costs_per_kw['Land Acquisition'].values.tolist())
permitting = np.array(costs_per_kw['Permitting Fee (if any)'].values.tolist())
interconnection = np.array(costs_per_kw['Interconnection Fee'].values.tolist())
transmission = np.array(costs_per_kw['Transmission Line (if any)'].values.tolist())
contingency = np.array(costs_per_kw['Contingency (3%)'].values.tolist())
salestax = np.array(costs_per_kw['Sale Tax (if any)'].values.tolist())
dev_overhead = np.array(costs_per_kw['Developer Overhead'].values.tolist())
epc_profit = np.array(costs_per_kw['EPC/Developer Net Profit'].values.tolist())
total = np.array(costs_per_kw['Total System Cost'].values.tolist())

total_overhead_profit = epc_overhead+dev_overhead+epc_profit
intercon_trans = interconnection+transmission

# Global Plot Settings
font = 'Arial'
title_size = 20
axis_label_size = 16
legend_size = 12
tick_size = 10
tickfontsize = 16
resolution = 150

width = 0.5

fig, ax = plt.subplots(1,1,figsize=(3,6), dpi= resolution)

ax.bar(labels,fuelcellstack,width,label='Fuel cell stacks',edgecolor='dimgray',color='dimgrey')
barbottom=fuelcellstack
ax.bar(labels,inverter,width,bottom=barbottom,label = 'Inverters',edgecolor='steelblue',color='deepskyblue')
barbottom=barbottom+inverter
ax.bar(labels,cooling,width,bottom=barbottom,label='Cooling',edgecolor='black',color='navy')
barbottom=barbottom+cooling
ax.bar(labels,struct_bos,width,bottom=barbottom,label='Structural BOS',edgecolor='cadetblue',color='lightseagreen')
barbottom=barbottom+struct_bos
ax.bar(labels,elec_bos,width,bottom=barbottom,label='Electrical BOS',edgecolor='goldenrod',color='gold')
barbottom=barbottom+elec_bos
ax.bar(labels,install,width,bottom=barbottom,label='Installation',edgecolor='peru',color='darkorange')
barbottom=barbottom+install
ax.bar(labels,total_overhead_profit,width,bottom=barbottom,label='EPC/Developer Overhead and Profit',edgecolor = 'palevioletred', color='palevioletred')
barbottom=barbottom+total_overhead_profit
ax.bar(labels,permitting,width,bottom=barbottom,label='Permitting',edgecolor='crimson',color='crimson')
barbottom=barbottom+permitting
ax.bar(labels,intercon_trans,width,bottom=barbottom,label='Interconnection Fee and Transmission',edgecolor='darkturquoise',color='darkturquoise')
barbottom=barbottom+intercon_trans
ax.bar(labels,contingency,width,bottom=barbottom,label='Contingency',edgecolor='darkslategray',color='darkslategray')
barbottom=barbottom+contingency
ax.bar(labels,salestax,width,bottom=barbottom,label='Sales Tax',edgecolor='teal',color='teal')
barbottom=barbottom+salestax

filename = '100MW_current'
ax.set_ylabel('Total Overnight Cost ($/kWnet)', fontname = font, fontsize = axis_label_size)
ax.set_xlabel('Location', fontname = font, fontsize = axis_label_size)
ax.legend(fontsize = legend_size, ncol = 2, prop = {'family':'Arial','size':7},loc='upper right')
#max_y = np.max(barbottom)
#ax.set_ylim([-2,16])
ax.tick_params(axis = 'y',labelsize = 10,direction = 'in')
ax.tick_params(axis = 'x',labelsize = 10,direction = 'in',rotation = 45)
plt.tight_layout()
plt.savefig(plot_directory +filename+'.png',pad_inches = 0.1)
plt.close(fig = None)

[]