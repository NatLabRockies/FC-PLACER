# Evan Reznicek
# June 22, 2023
# Runs scenario for calculating fuel cell system installed costs

import numpy as np
import tomllib
import math
import pandas as pd
import retrieve_datasets as rd
import final_table as ft
import shutil
import openpyxl
import json

import cost_table_aggregation as cta

def batch_generator_kernel(arg_list):

	[
		system_rating_kw_ac,
		timeframe,
		project_year,
		deployment_scenario
	] = arg_list

	# System sizing and scenario definition
	#system_rating_kw_ac = 100000
	#timeframe = 'current'

	# Scenario definitions
	#project_year = 2050
	#deployment_scenario = 'high'

	# System component count
	transformer_efficiency = 0.995 # Guess value for now
	inverter_rating_kw_ac = system_rating_kw_ac/transformer_efficiency
	inverter_efficiency = 0.98 # Guess value for now
	stack_voltagedegradation_endoflife = 0.13
	fuelcell_system_inverter_rating_kw_dc = inverter_rating_kw_ac/inverter_efficiency*(1+stack_voltagedegradation_endoflife)

	# Stack efficiency
	fuelcell_stack_efficiency_ratedpower_EOL_LHV = 0.447



	# Open system configuration file
	with open("config.toml","rb") as toml:
		config = tomllib.load(toml)

	# Get equipment ratings - e.g., how much of system net power is covered by each unit
	fuelcellstack_unit_rating_kw_dc = config['fuel']['rack']['stack']['power'][timeframe]
	inverter_unit_rating_kw_dc = config['inverter']['unit']['rating']['rating']
	cooling_unit_rating_kw_dc = config['cooling']['unit']['rating']['rating'] # This is the amount of DC fuel cell power that one cooling unit covers
	transformer_rating_kw_ac = system_rating_kw_ac

	# Calculate number of each item needed
	n_fuelcellstack_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/fuelcellstack_unit_rating_kw_dc)
	n_inverter_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/inverter_unit_rating_kw_dc)

	n_cooling_units = np.round(-1333.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**3+2714.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**2-1903.8*fuelcell_stack_efficiency_ratedpower_EOL_LHV+469.97,0)
	cooling_unit_rating_kw_dc = fuelcell_system_inverter_rating_kw_dc/n_cooling_units
	#n_cooling_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/cooling_unit_rating_kw_dc)
	n_transformer_units = 1

	# Create dataframe of component unit ratings
	equipment_ratings = pd.DataFrame(columns = ['Equipment','Unit rating (kW/unit)','Number of units'],\
						data = [['Fuel cell stack',fuelcellstack_unit_rating_kw_dc,n_fuelcellstack_units],\
								['Inverter/MVT',inverter_unit_rating_kw_dc,n_inverter_units],\
								['Cooling',cooling_unit_rating_kw_dc,n_cooling_units]])

	equipment_ratings.to_csv('results/equipment_ratings.csv', index=False)

	# Andy, these ^^^ are the variables you will use to establish the number of units for each component (remember the transformer pad will just be one big blob)
	# We can make some of this a function later if necessary but for now I think it is short and concise enough as is

	# (Insert info on control building, refueling station, and security checkpoint, or put that stuff in config.toml)

	# (Insert call to geometry generation code)





	# Financial analysis

	# Read in equipment costs
	df_equipment_costs = pd.read_csv('input_data/equipment_costs.csv', index_col=0)

	# Read in fuel cell, inverter, and transformer costs
	df_pemfc_costs_allscenarios = pd.read_csv('input_data/pemfc_future_cost_estimates.csv',index_col = 0)
	df_invtrans_costs_allscenarios = pd.read_csv('input_data/invtrans_future_cost_estimates.csv',index_col = 0)

	pemfc_cost_USDpkW = df_pemfc_costs_allscenarios.loc[project_year,'Future PEMFC cost ' + deployment_scenario + ' deployment & LR ($/kW)']
	inverter_cost_USDpkW = df_invtrans_costs_allscenarios.loc[project_year,'Future inverter cost ' + deployment_scenario + ' deployment & LR ($/kW)']
	transformer_cost_USDpkW = df_invtrans_costs_allscenarios.loc[project_year,'Future transformer cost ' + deployment_scenario + ' deployment & LR ($/kW)']

	df_equipment_costs.loc['Fuel cell stack','Cost ($/kWnet)']=pemfc_cost_USDpkW
	df_equipment_costs.loc['Inverter/MVT','Cost ($/kWnet)']=inverter_cost_USDpkW + transformer_cost_USDpkW
	df_equipment_costs.loc['Cooling','Cost ($/kWnet)'] = n_cooling_units*185000/fuelcell_system_inverter_rating_kw_dc

	# Read in plant layout parameters
	plant_layout_params= json.load(open('parameters_pod.json'))

	#Get all of the main inputs
	df_inputs = pd.read_excel('input_data/inputs.xlsx', index_col=0)

	#Get individual state data
	df_state = pd.read_csv('input_data/state_data.csv', header=[0,1], skip_blank_lines=True, index_col=[0])

	#Get Utility installation labor, material, and equipment costs
	df_utility = pd.read_csv('input_data/Utility - Material Labor Equipment.csv', index_col=0)

	# Get Historical Cost Index for material & equipment cost
	df_hist_cost = pd.read_csv('input_data/historical_cost_index.csv' )

	#Get labor info to feed labor_database.py
	df_labor = pd.read_excel('input_data/Labor_Info.xlsx', sheet_name='Labor', index_col=0)

	#Get labor info to feed labor_database.py
	df_labor_weight = pd.read_excel('input_data/Labor_Info.xlsx', sheet_name='Labor Weight', index_col=0)

	#Get Developer Overhead data
	df_epc = pd.read_excel('input_data/Overhead.xlsx', sheet_name='EPC Overhead Only', index_col=0)

	df_profit = pd.read_excel('input_data/Overhead.xlsx', sheet_name='Profit', index_col=0)

	df_trans = pd.read_excel('input_data/Overhead.xlsx', sheet_name='Transmission Line', index_col=0)

	#Get updated Labor Database
	# df_labor_table = pd.read_excel('input_data/BLS Labor Database.xlsx', index_col=0)

	#Get Loading info
	df_loading_combo = pd.read_csv('input_data/loading_combo.csv', index_col=[0])

	#call retreive_datset and store all dataframes
	update_dataset = 0

	if update_dataset == 1:
		dataset = rd.get_datasets()
	else:
		dataset = rd.get_local_datasets()

	cpi_data = dataset[0]
	spi_data = dataset[1]
	# utility_installation_data = dataset[2]
	# commercial_installation_data = dataset[3]
	# residential_installation_data = dataset[4]
	labor_installation_data = dataset[2]
	labor_data_year = int(dataset[3])
	labor_installation_data_nat = dataset[4]

	# Add United States to the existing list
	labor_installation_data.loc['United States'] = labor_installation_data_nat.iloc[0]
	# utility_installation_data.loc['United States'] = utility_installation_data.sum()
	# commercial_installation_data.loc['United States'] = commercial_installation_data.sum()
	# residential_installation_data.loc['United States'] = residential_installation_data.sum()

	#assign retrieved datasets to existing dataframes
	df_labor_table = labor_installation_data
	df_cpi = cpi_data

	df_hist_cost = df_hist_cost.set_index('Year', drop=True)
	df_steel_price = spi_data


	#Create variables for column header strings
	A = 'Value A'
	B = 'Value B'
	C = 'Value C'
	D = 'Value D'

	#calculates inflation based on 2021 cost data used
	def get_inflation(df_cpi, year):
		df_c = df_cpi
		df_c['Change'] = df_c['cpi']/df_c.loc[2022,'cpi']
		# compound = (df_c.loc[year,'cpi']/df_c.loc[2000,'cpi'])**(1/(year-2000))
		# if pd.isnull(df_c.loc[year,'Change']):
		# 	inflation = compound**(year-2019)
		# else:
		inflation = df_c.loc[year,'Change']
		print("Inflation", inflation)
		return inflation

	def get_other_inflation(df_cpi, year):
		df_c = df_cpi
		other_inflation = df_c.loc[year,'cpi']/df_c.loc[2020,'cpi']
		print("Other Inflation", other_inflation)
		return other_inflation

	#Based on labor year data pulled from bls appropriate cost adjustment is made
	def get_labor_inflation(year, labor_data_year, df_cpi):
		labor_inflation = df_cpi.loc[year, 'cpi']/df_cpi.loc[labor_data_year, 'cpi']
		print("labor inflation",labor_inflation)
		return labor_inflation

	#Calculates cost index for construction costs - material & equipment based on 2019 RS means data
	def get_hist_cost_index(year, df_hist_cost):
		hist_cost_index = df_hist_cost.loc[year,'cost_index']/df_hist_cost.loc[2020,'cost_index']
		# print(hist_cost_index)
		return hist_cost_index

	#Global Variables
	year = df_inputs.loc['Year', A]
	inflation = get_inflation(df_cpi, year)
	other_inflation = get_other_inflation(df_cpi, year)
	hist_cost_index = get_hist_cost_index(year,df_hist_cost)
	labor_inflation = get_labor_inflation(year, labor_data_year, df_cpi)

	spi_lastyr = df_steel_price.loc[year,'spi']
	steel_inflation = spi_lastyr/df_steel_price.loc[2012,'spi']

	spi_3yravg = (df_steel_price.loc[year,'spi']+df_steel_price.loc[year-1,'spi']+df_steel_price.loc[year-2,'spi'])/3
	# steel_inflation = spi_3yravg/df_steel_price.loc[2012,'spi']
	# steel_inflation_3yravg = spi_3yravg/df_steel_price.loc[2012,'spi']

	print("2012 SPI", df_steel_price.loc[2012,'spi'])
	print("Current Year SPI", spi_lastyr)
	print("Steel inflation - last year", steel_inflation)
	# print("3 Year Avg SPI", spi_3yravg)
	# print("Steel inflation - 3 year avg", steel_inflation_3yravg)

	state_input = df_inputs.loc['Location', A]
	project_size_input = df_inputs.loc['Project Size (MW)', A]
	#tracker_input = df_inputs.loc['Tracker?', A]

	#adjust labor table with inflation before calculations
	df_labor_table = df_labor_table[["Electricians - 10","Electricians - 50","Electricians - 90",
									"Construction Laborers - 10","Construction Laborers - 50","Construction Laborers - 90",
									"Operating Engineers and Other Construction Equipment Operators - 10","Operating Engineers and Other Construction Equipment Operators - 50","Operating Engineers and Other Construction Equipment Operators - 90"]] * labor_inflation


	state_list = ["United States"]

	state = state_list[0]
	project_size = system_rating_kw_ac

	#Function to get sales tax of selected location
	sales_tax = df_state.loc[state, ('Sales Tax', 'Utility')]
	print('Sales Tax', sales_tax)

	# Read in geometric values
	#df_plant_measurements = pd.read_csv('results/plant_100MW_measurements_output.csv' )
	df_plant_measurements = pd.read_csv('results/measurements_pod_100000 kW.csv')
	[]
	dc_ac_ratio = 1
	poi = round(project_size/1000/dc_ac_ratio,2)

	# Create dataframe for key equipment costs
	df_equipment_costs_total = pd.DataFrame(columns=[state])
	df_equipment_costs_total.loc['Fuel cell stacks',state]=ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Fuel cell stack')*project_size
	df_equipment_costs_total.loc['Inverter/MVT',state]=ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Inverter/MVT')*project_size
	df_equipment_costs_total.loc['Cooling',state]=ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Cooling')*project_size
	df_equipment_costs_total = df_equipment_costs_total.rename_axis('Equipment Costs')

	df_equipment_costs_total.loc['Total',state] = df_equipment_costs_total[state].sum()

	#Create empty df for the final values to be graphed
	df_final = pd.DataFrame(columns = [state])


	#Get fuel cell stack cost into final table
	df_final.loc['Fuel cell stack cost',state] = ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Fuel cell stack')

	# Get inverter cost into final table
	df_final.loc['Inverter/MVT cost',state] = ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Inverter/MVT')

	# Get cooling cost into final table
	df_final.loc['Cooling cost',state] = ft.get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,'Cooling')

	# Structural BOS
	df_final.loc['Structural BOS',state], df_structural_bos,df_pipe_design,df_valves_fittings_instr = ft.get_structural_bos(df_utility,project_size, df_inputs, df_state, state, hist_cost_index, year, steel_inflation,df_plant_measurements,equipment_ratings,plant_layout_params,config,fuelcell_stack_efficiency_ratedpower_EOL_LHV)

	#Get Electrical BOS into final table
	df_final.loc['Electrical BOS',state], df_electrical_bos,df_cable_design,df_ground_cable_design = ft.get_electrical_bos(df_structural_bos, df_utility, hist_cost_index, df_state, state, equipment_ratings, df_inputs, project_size,df_plant_measurements,plant_layout_params)

	#Get Install Labor & Equipment into final table
	df_final.loc['Install Labor & Equipment',state], df_install, df_wage = ft.get_install_cost(df_electrical_bos, df_structural_bos, df_utility, df_labor, df_labor_weight, df_state, state, project_size, df_inputs, df_labor_table)

	bare_erected_cost_perkW = df_final.loc['Fuel cell stack cost',state] + df_final.loc['Inverter/MVT cost',state] + df_final.loc['Cooling cost',state] + df_final.loc['Structural BOS',state] + df_final.loc['Electrical BOS',state] + df_final.loc['Install Labor & Equipment',state]

	#Get EPC Overhead Cost into final table
	dummy1, df_total_installed_cost, df_bare_cost, trans_dist_list = ft.get_oh_p_cost(df_inputs, df_install, df_utility, df_state, state, inflation, hist_cost_index, project_size, poi, df_labor_weight, df_wage, df_epc, df_trans)
	df_final.loc['EPC Costs',state] = ft.EPC_costs(bare_erected_cost_perkW)

	#Get land acquisition cost into final table
	df_final.loc['Land Acquisition',state] = ft.get_land_acq_cost(df_inputs,df_plant_measurements,project_size)

	#Get Permitting Cost into final table
	df_final.loc['Permitting Fee (if any)', state] = ft.get_permitting_cost(state, df_state, df_inputs, project_size, inflation) # Changed "other_inflation" to "inflation" - switches from 2020 to 2022 cpi

	#Get Interconnection Fee Cost into final table
	#df_final.loc['Interconnection Fee', state] = ft.get_interconnection_cost(df_utility, df_state, state, inflation, project_size, poi, df_inputs) # Changed "other_inflation" to "inflation" - switches from 2020 to 2022 cpi

	#Get Transmission Line cost into final table
	#df_final.loc['Transmission Line (if any)', state], other_eng = ft.get_transmission_cost(df_bare_cost, trans_dist_list, project_size, poi)

	#Get combined interconnection fee and transmission line
	df_final.loc['Transmission and Interconnection',state], other_eng = ft.get_transmission_interconnection_cost()

	#Get Contingency Cost into final table
	#df_final.loc['Contingency (3%)', state], material_cost, equipment_cost, pre_contigency_developer_oh_total = ft.get_contigency_cost(df_inputs, df_bare_cost, other_eng, df_equipment_costs, df_final.loc['Land Acquisition',state], project_size, sales_tax, df_final.loc['Epc Overhead',state],df_final.loc['Permitting Fee (if any)', state])
	dummy2, material_cost, equipment_cost, pre_contigency_developer_oh_total = ft.get_contigency_cost(df_inputs, df_bare_cost, other_eng, df_equipment_costs, df_final.loc['Land Acquisition',state], project_size, sales_tax, df_final.loc['EPC Costs',state],df_final.loc['Permitting Fee (if any)', state])

	#df_final.loc['Process Contingency',state] = ft.process_contingency(df_final.loc['Fuel cell stack cost',state],df_final.loc['Inverter/MVT cost',state],df_final.loc['Cooling cost',state])
	#df_final.loc['Project Contingency',state] = ft.project_contingency(bare_erected_cost_perkW,df_final.loc['EPC Costs',state],df_final.loc['Process Contingency',state])

	df_final.loc['Contingency',state] = ft.total_contingency(bare_erected_cost_perkW,df_final.loc['EPC Costs',state])


	#Get sales tax per watt into final table
	df_final.loc['Sale Tax (if any)',state] = ft.get_sales_tax_cost(material_cost, equipment_cost, sales_tax, project_size)

	#Get Contingency Cost into final table
	#df_final.loc['Developer Overhead', state] = ft.get_developer_overhead_cost(pre_contigency_developer_oh_total, project_size)

	#Get Net Profit into final table
	#df_final.loc['EPC/Developer Net Profit', state] = ft.get_net_profit(df_final,state,project_size, df_profit)

	#Get Total System Cost final table
	df_final.loc['Total System Cost', state] = ft.get_total_cost(df_final, state)

	# Create table with all installation costs - comment out while using simplifications to EPC and contingency
	# df_total_installed_cost_forreport = df_total_installed_cost[['Labor Cost Incl OH&P','Material Cost Incl OH&P','Equipment Cost Incl OH&P','Total Cost Incl OH&P']]
	# df_total_installed_cost_forreport['Total Cost Incl OH&P ($/kW)']=df_total_installed_cost_forreport['Total Cost Incl OH&P']/project_size
	# #df_total_installed_cost_forreport = df_total_installed_cost_forreport.rename_axis('Installation Costs')

	# total_installation_cost = pd.DataFrame(index=['Total Installation Cost'])
	# total_installation_cost[state] = df_total_installed_cost_forreport['Total Cost Incl OH&P'].sum()

	# Create a table with miscellaneous costs
	df_miscellaneous_costs = pd.DataFrame(columns = [state])
	df_miscellaneous_costs.loc['Land Aquisition',state]=df_final.loc['Land Acquisition',state]*project_size
	df_miscellaneous_costs.loc['Permitting Fee (if any)',state]=df_final.loc['Permitting Fee (if any)', state]*project_size
	df_miscellaneous_costs.loc['Transmission and Interconnection',state]=df_final.loc['Transmission and Interconnection',state]*project_size
	#df_miscellaneous_costs.loc['Contingency (3%)',state] = df_final.loc['Contingency (3%)', state]*project_size
	# df_miscellaneous_costs.loc['Processs Contingency',state] = df_final.loc['Process Contingency',state]*project_size
	# df_miscellaneous_costs.loc['Project Contingency',state] = df_final.loc['Project Contingency',state]*project_size
	df_miscellaneous_costs.loc['Contingency',state] = df_final.loc['Contingency',state]*project_size
	df_miscellaneous_costs.loc['Sale Tax (if any)',state]=df_final.loc['Sale Tax (if any)',state]*project_size
	df_miscellaneous_costs.loc['EPC Costs',state] = df_final.loc['EPC Costs',state]*project_size
	#df_miscellaneous_costs.loc['Developer Overhead',state]=df_final.loc['Developer Overhead', state]*project_size
	#df_miscellaneous_costs.loc['EPC/Developer Net Profit',state]=df_final.loc['EPC/Developer Net Profit', state]*project_size
	df_miscellaneous_costs.loc['Total',state]=df_miscellaneous_costs[state].sum()
	#df_miscellaneous_costs = df_miscellaneous_costs.rename_axis('Miscellaneous Costs')

	# Calculate plant total overnight cost
	# plant_total_overnight_cost= pd.DataFrame(index = ['Plant Total Overnight Cost ($)'])
	# plant_total_overnight_cost[state]=df_equipment_costs_total.loc['Total',state] + total_installation_cost.loc['Total Installation Cost',state] + df_miscellaneous_costs.loc['Total',state]

	# Aggregate costs for report
	#df_structural_bos_aggregated,df_electrical_bos_aggregated,df_allcosts_aggregated = cta.cost_table_aggregation(project_size,df_equipment_costs_total,df_structural_bos,df_electrical_bos,df_total_installed_cost_forreport,df_miscellaneous_costs,plant_total_overnight_cost,df_final)
	df_structural_bos_aggregated,df_electrical_bos_aggregated,df_allcosts_aggregated = cta.cost_table_aggregation(project_size,df_equipment_costs_total,df_structural_bos,df_electrical_bos,df_miscellaneous_costs,df_final)


	# Write outputs to an excel spreadsheet
	results_file_name = 'results/Excel sheets/cost_table_results_'+deployment_scenario + 'deployment_'+str(project_year)+'.xlsx'
	writer = pd.ExcelWriter(results_file_name,engine='xlsxwriter') # Do "pip install XlsxWriter" for your environment if this throws an error
	workbook=writer.book



	# Write high-level costs
	worksheet = workbook.add_worksheet('Costs per kW')
	writer.sheets['Costs per kW'] = worksheet
	startrow=0
	header_format = workbook.add_format()
	header_format.set_bold()
	header_format.set_underline()

	worksheet.write_string(startrow,0,'Cost by category ($USD/kWnet)',header_format)
	startrow += 1
	df_final.to_excel(writer,sheet_name = 'Costs per kW',startrow=startrow,startcol=0,index=True)

	# Write mid-level costs
	worksheet = workbook.add_worksheet('Costs Broken Out')
	writer.sheets['Costs Broken Out'] = worksheet
	startrow = 0

	df_allcosts_aggregated.to_excel(writer,sheet_name = 'Costs Broken Out',startrow=startrow,startcol=0,index=True)

	# # Write detailed costs
	# worksheet=workbook.add_worksheet('Detailed Cost Results')
	# writer.sheets['Detailed Cost Results'] = worksheet
	# startrow = 0


	# worksheet.write_string(startrow, 0, 'Equipment costs',header_format)
	# startrow+=1
	# df_equipment_costs_total.to_excel(writer,sheet_name = 'Detailed Cost Results',startrow=startrow,startcol=0,index=True)
	# startrow += df_equipment_costs_total.shape[0]+2
	# worksheet.write_string(startrow,0,'Installation costs',header_format)
	# startrow+=1
	# df_total_installed_cost_forreport.to_excel(writer,sheet_name='Detailed Cost Results',startrow=startrow,startcol=0,index=True)
	# startrow += df_total_installed_cost_forreport.shape[0]+2
	# worksheet.write_string(startrow,0,'Miscellaneous costs',header_format)
	# startrow+=1
	# df_miscellaneous_costs.to_excel(writer,sheet_name='Detailed Cost Results',startrow=startrow,startcol=0,index=True)
	# startrow += df_miscellaneous_costs.shape[0]+2

	# plant_total_overnight_cost.to_excel(writer,sheet_name='Detailed Cost Results',startrow=startrow,startcol=0,index=True)

	# Write design details
	worksheet = workbook.add_worksheet('Plant design details')
	writer.sheets['Plant design details'] = worksheet
	startrow = 0

	worksheet.write_string(startrow,0,'Plant-wide measurements',header_format)
	startrow+=1
	df_plant_measurements.to_excel(writer,sheet_name = 'Plant design details',startrow=startrow,startcol=0,index=True)
	startrow += df_plant_measurements.shape[0]+2
	worksheet.write_string(startrow,0,'Pipe design details',header_format)
	df_pipe_design.to_excel(writer,sheet_name = 'Plant design details',startrow = startrow,startcol = 0,index=True)
	startrow += df_pipe_design.shape[0]+2
	worksheet.write_string(startrow,0,'Valve, fitting, and instr design details',header_format)
	startrow+=1
	df_valves_fittings_instr.to_excel(writer,sheet_name = 'Plant design details',startrow = startrow,startcol = 0,index=True)
	startrow += df_valves_fittings_instr.shape[0]+2
	worksheet.write_string(startrow,0,'Electric cable design details',header_format)
	startrow+=1
	df_cable_design.to_excel(writer,sheet_name = 'Plant design details',startrow = startrow,startcol = 0,index=True)
	startrow += df_cable_design.shape[0]+2
	worksheet.write_string(startrow,0,'Electrical grounding design details',header_format)
	startrow+=1
	df_ground_cable_design.to_excel(writer,sheet_name = 'Plant design details',startrow = startrow,startcol = 0,index=True)
	


	writer._save()

	

	# Write cost per kW to csv for plotting
	df_final.to_csv('results/Results for plotting/costs_per_kw_'+deployment_scenario + 'deployment_'+str(project_year)+'.csv', index=True)
	[]