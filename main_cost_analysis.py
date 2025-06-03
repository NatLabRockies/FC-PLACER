# Yijin Li, Evan Reznicek
# April 28, 2025
# Cost analysis code rewrite for clean up/generalization

import json
import numpy as np
import tomllib
import math
import numpy as np
import pandas as pd

import primary_equipment as pec
import bop_costs as bop
import indirect_costs as ic
import financials as fin
import labor_cost_functions as lcf

def batch_generator_kernel(arg_list):
    [timeframe,
     project_year,
     deployment_scenario] = arg_list

    with open("input_data/_system_params.json") as f:
        cost_params = json.load(f)
        
        # System component count
        system_rating_kw_ac = cost_params["system_rating_kw_ac"]["value"]
        transformer_efficiency = cost_params["transformer_efficiency"]["value"]  # Guess value for now
        inverter_rating_kw_ac = system_rating_kw_ac / transformer_efficiency
        inverter_efficiency = cost_params["inverter_efficiency"]["value"]  # Guess value for now
        stack_voltagedegradation_endoflife = cost_params["stack_voltagedegradation_endoflife"]["value"]  # Guess value for now
        fuelcell_system_inverter_rating_kw_dc = (
            inverter_rating_kw_ac / inverter_efficiency *
            (1 + stack_voltagedegradation_endoflife)
        )

        # Stack efficiency
        fuelcell_stack_efficiency_ratedpower_EOL_LHV = cost_params["fuelcell_stack_efficiency_ratedpower_EOL_LHV"]["value"]  # Guess value for now

	# Open system configuration file
    with open("System_geometry/config.toml", "rb") as toml:
        config = tomllib.load(toml)
        print(config)

        # Get equipment ratings - e.g., how much of system net power is covered by each unit
        fuelcellstack_unit_rating_kw_dc = config['fuel']['rack']['stack']['power'][timeframe]
        inverter_unit_rating_kw_dc = config['inverter']['unit']['rating']['rating']
        cooling_unit_rating_kw_dc = config['cooling']['unit']['rating']['rating']  # Amount of DC fuel cell power one cooling unit covers

	    # Calculate number of each item needed
        n_fuelcellstack_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/fuelcellstack_unit_rating_kw_dc)
        n_inverter_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/inverter_unit_rating_kw_dc)

        n_cooling_units = np.round(-1333.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**3+2714.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**2-1903.8*fuelcell_stack_efficiency_ratedpower_EOL_LHV+469.97,0)
        cooling_unit_rating_kw_dc = fuelcell_system_inverter_rating_kw_dc/n_cooling_units
        
        # Create dataframe of component unit ratings
        equipment_ratings = pd.DataFrame(columns = ['Equipment','Unit rating (kW/unit)','Number of units'],\
                            data = [['Fuel cell stack',fuelcellstack_unit_rating_kw_dc,n_fuelcellstack_units],\
                                    ['Inverter/MVT',inverter_unit_rating_kw_dc,n_inverter_units],\
                                    ['Cooling',cooling_unit_rating_kw_dc,n_cooling_units]])

        equipment_ratings.to_csv('Results/equipment_ratings.csv', index=False)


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
        plant_layout_params= json.load(open('System_geometry/parameters_pod.json'))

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

        df_trans = pd.read_excel('input_data/Overhead.xlsx', sheet_name='Transmission Line', index_col=0)

        df_EPC_perc = pd.read_csv('input_data/EPC_percent.csv', index_col=0)
        df_contigency_perc = pd.read_csv('input_data/contigency_percent.csv', index_col=0)
        #call retreive_datset and store all dataframes

        
        dataset =lcf.get_local_datasets(labor_data_year = 2021)

        cpi_data = dataset[0]
        spi_data = dataset[1]
 
        labor_installation_data = dataset[2]
        labor_data_year = int(dataset[3])
        labor_installation_data_nat = dataset[4]

        # Add United States to the existing list
        labor_installation_data.loc['United States'] = labor_installation_data_nat.iloc[0]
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

        #Global Variables
        year = df_inputs.loc['Year', A]
        inflation = fin.calculate_inflation(df_cpi, year)
        hist_cost_index = fin.calculate_hist_cost_index(year,df_hist_cost)
        labor_inflation = fin.calculate_labor_inflation(year, labor_data_year, df_cpi)

        spi_lastyr = df_steel_price.loc[year,'spi']
        steel_inflation = spi_lastyr/df_steel_price.loc[2012,'spi']

        df_labor_table = df_labor_table[["Electricians - 10","Electricians - 50","Electricians - 90",
                                        "Construction Laborers - 10","Construction Laborers - 50","Construction Laborers - 90",
                                        "Operating Engineers and Other Construction Equipment Operators - 10","Operating Engineers and Other Construction Equipment Operators - 50","Operating Engineers and Other Construction Equipment Operators - 90"]] * labor_inflation

        #TODO: potentially do state wide analysis 
        state_list = ["United States"]

        state = state_list[0]
        project_size = system_rating_kw_ac

        #Function to get sales tax of selected location
        sales_tax = df_state.loc[state, ('Sales Tax', 'Utility')]
        print('Sales Tax', sales_tax)

       
        df_plant_measurements = pd.read_csv('Results/measurements_pod_100000 kW.csv')
        dc_ac_ratio = 1
        poi = round(project_size/1000/dc_ac_ratio,2)

        # Create dataframe for key equipment costs
        df_equipment_costs_total = pd.DataFrame(columns=[state])
        df_equipment_costs_total.loc['Fuel cell stacks',state]=pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Fuel cell stack')*project_size
        df_equipment_costs_total.loc['Inverter/MVT',state]=pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Inverter/MVT')*project_size
        df_equipment_costs_total.loc['Cooling',state]=pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Cooling')*project_size
        df_equipment_costs_total = df_equipment_costs_total.rename_axis('Equipment Costs')
        df_equipment_costs_total.loc['Total',state] = df_equipment_costs_total[state].sum()

        #Create empty df for the final values to be graphed
        df_final = pd.DataFrame(columns = [state])


        #Get fuel cell stack cost into final table
        df_final.loc['Fuel cell stack cost',state] =pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Fuel cell stack')

        # Get inverter cost into final table
        df_final.loc['Inverter/MVT cost',state] = pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Inverter/MVT')

        # Get cooling cost into final table
        df_final.loc['Cooling cost',state] = pec.calculate_equipment_cost_per_kW(equipment_ratings,df_equipment_costs,project_size,'Cooling')

        # Structural BOS
        df_final.loc['Structural BOS',state], df_structural_bos,df_pipe_design,df_valves_fittings_instr =bop.get_structural_bos(df_utility,project_size, df_inputs, df_state, state, hist_cost_index, year, steel_inflation,df_plant_measurements,equipment_ratings,plant_layout_params,config,fuelcell_stack_efficiency_ratedpower_EOL_LHV)

        #Get Electrical BOS into final table
        df_final.loc['Electrical BOS',state], df_electrical_bos,df_cable_design,df_ground_cable_design = bop.get_electrical_bos(df_structural_bos, df_utility, hist_cost_index, df_state, state, equipment_ratings, df_inputs, project_size,df_plant_measurements,plant_layout_params)

        #Get Install Labor & Equipment into final table
        df_final.loc['Install Labor & Equipment',state], df_install, df_wage = lcf.calculate_install_cost(df_electrical_bos, df_structural_bos, df_utility, df_labor, df_labor_weight, df_state, state, project_size, df_inputs, df_labor_table)

        bare_erected_cost_perkW = df_final.loc['Fuel cell stack cost',state] + df_final.loc['Inverter/MVT cost',state] + df_final.loc['Cooling cost',state] + df_final.loc['Structural BOS',state] + df_final.loc['Electrical BOS',state] + df_final.loc['Install Labor & Equipment',state]

        #Get EPC Overhead Cost into final table
        dummy1, df_total_installed_cost, df_bare_cost, trans_dist_list =lcf.calculate_oh_p_cost(df_inputs, df_install, df_utility, df_state, state, inflation, hist_cost_index, project_size, poi, df_labor_weight, df_wage, df_epc, df_trans)
        df_EPC_cost, EPC_cost_per_kW = ic.get_total_EPC_cost(df_EPC_perc, df_bare_cost, project_size)
        df_final.loc['EPC Costs',state] = EPC_cost_per_kW
    

        #Get land acquisition cost into final table
        df_final.loc['Land Acquisition',state] = ic.get_land_acq_cost(df_inputs,df_plant_measurements,project_size)

        #Get Permitting Cost into final table
        df_final.loc['Permitting Fee (if any)', state] = ic.get_permitting_cost(state, df_state, df_inputs, project_size, inflation) # Changed "other_inflation" to "inflation" - switches from 2020 to 2022 cpi

           #Get combined interconnection fee and transmission line
        df_final.loc['Transmission and Interconnection',state], other_eng = ic.get_transmission_interconnection_cost()

        #Get Contingency Cost into final table
        dummy2, material_cost, equipment_cost, pre_contigency_developer_oh_total =ic.get_contigency_cost(df_inputs, df_bare_cost, other_eng, df_equipment_costs, df_final.loc['Land Acquisition',state], project_size, sales_tax, df_final.loc['EPC Costs',state],df_final.loc['Permitting Fee (if any)', state])

        #df_final.loc['Contingency',state] = caf.total_contingency(bare_erected_cost_perkW,df_final.loc['EPC Costs',state])
        df_contingency_cost, df_final.loc['Contingency',state] = ic.get_total_Contingency_cost(df_contigency_perc, df_bare_cost, df_EPC_cost, project_size) 

        #Get sales tax per watt into final table
        df_final.loc['Sale Tax (if any)',state] = ic.get_sales_tax_cost(material_cost, equipment_cost, sales_tax, project_size)

               #Get Total System Cost final table
        df_final.loc['Total System Cost', state] =ic.get_total_cost(df_final, state)

               # Create a table with miscellaneous costs
        df_miscellaneous_costs = pd.DataFrame(columns = [state])
        df_miscellaneous_costs.loc['Land Aquisition',state]=df_final.loc['Land Acquisition',state]*project_size
        df_miscellaneous_costs.loc['Permitting Fee (if any)',state]=df_final.loc['Permitting Fee (if any)', state]*project_size
        df_miscellaneous_costs.loc['Transmission and Interconnection',state]=df_final.loc['Transmission and Interconnection',state]*project_size
        df_miscellaneous_costs.loc['Contingency',state] = df_final.loc['Contingency',state]*project_size
        df_miscellaneous_costs.loc['Sale Tax (if any)',state]=df_final.loc['Sale Tax (if any)',state]*project_size
        df_miscellaneous_costs.loc['EPC Costs',state] = df_final.loc['EPC Costs',state]*project_size
        df_miscellaneous_costs.loc['Total',state]=df_miscellaneous_costs[state].sum()
     
        # Aggregate costs for report
        df_structural_bos_aggregated,df_electrical_bos_aggregated,df_allcosts_aggregated =ic.cost_table_aggregation(project_size,df_equipment_costs_total,df_structural_bos,df_electrical_bos,df_miscellaneous_costs,df_final)


        # Write outputs to an excel spreadsheet
        results_file_name = 'Results/testing/cost_table_results_'+deployment_scenario + 'deployment_'+str(project_year)+'.xlsx'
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
        df_final.to_csv('Results/testing/costs_per_kw_'+deployment_scenario + 'deployment_'+str(project_year)+'.csv', index=True)
