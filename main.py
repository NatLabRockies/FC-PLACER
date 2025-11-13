# Evan Reznicek, Yijin Li, Andy Berres
# June 3, 2025
# Cost analysis code rewrite for clean up/generalization and integration with geometry generation code.

import json
import math
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pickle
import tomllib
import yaml


import labor_cost_functions as lcf
import financials as fin

import equipment_cost as ec
import electrical_bop_costs as ebop
import structural_bop_costs as sbop
import indirect_costs as ic

import footprint.cables as cables
import footprint.computeMeasurements as computeMeasurements
import footprint.plotting as plotting
import footprint.pipes as pipes
import footprint.primaryInfrastructure as primaryInfra
import footprint.secondaryInfrastructure as secondaryInfra


class PEM_FC_Cost_Analysis:
    def __init__(self, yaml_path, timeframe, project_year, cost_scenario):
        self.yaml_path = yaml_path
        self.timeframe = timeframe
        self.project_year = project_year
        self.cost_scenario = cost_scenario


    def load_inputs(self):
        #Load the YAML file
        with open(self.yaml_path, 'r') as file:
            yaml_file = yaml.safe_load(file)

        self.yaml_file = yaml_file
        self.system_rating_kw_ac = yaml_file['system_rating_kw_ac']
        self.transformer_efficiency = yaml_file['transformer_efficiency']
        self.inverter_efficiency = yaml_file['inverter_efficiency']
        self.stack_voltagedegradation_endoflife = yaml_file['stack_voltagedegradation_endoflife']
        self.fuelcell_stack_efficiency_ratedpower_EOL_LHV = yaml_file['fuelcell_stack_efficiency_ratedpower_EOL_LHV']

        # Load TOML yaml_file
        with open(yaml_file['paths']['config_toml'], 'rb') as toml:
            self.config = tomllib.load(toml)

        self.fuelcellstack_unit_rating_kw_dc = self.config['fuel']['rack']['stack']['power'][self.timeframe]
        self.inverter_unit_rating_kw_dc = self.config['inverter']['unit']['rating']['rating']
        self.cooling_unit_rating_kw_dc = self.config['cooling']['unit']['rating']['rating']
        self.paths = self.yaml_file['paths']
        
        # Load all relevant datasets
        self.df_equipment_costs = pd.read_csv(self.paths['equipment_costs'], index_col=0)
        self.df_pemfc_costs = pd.read_csv(self.paths['pemfc_costs'], index_col=0)
        self.df_invtrans_costs = pd.read_csv(self.paths['invtrans_costs'], index_col=0)
        self.df_inputs = pd.read_excel(self.paths['inputs_excel'], index_col=0)
        self.df_state = pd.read_csv(self.paths['state_data'], header=[0,1], skip_blank_lines=True, index_col=[0])
        self.df_utility = pd.read_csv(self.paths['utility_costs'], index_col=0)
        self.df_hist_cost = pd.read_csv(self.paths['historical_cost_index']).set_index('Year')
        self.df_labor = pd.read_excel(self.paths['labor_info_excel'], sheet_name='Labor', index_col=0)
        self.df_labor_weight = pd.read_excel(self.paths['labor_info_excel'], sheet_name='Labor Weight', index_col=0)
        self.df_epc = pd.read_excel(self.paths['overhead_excel'], sheet_name='EPC Overhead Only', index_col=0)
        self.df_trans = pd.read_excel(self.paths['overhead_excel'], sheet_name='Transmission Line', index_col=0)
        self.df_EPC_perc = pd.read_csv(self.paths['epc_percent'], index_col=0)
        self.df_contingency_perc = pd.read_csv(self.paths['contigency_percent'], index_col=0)
        self.state_list = self.yaml_file['defaults']['states']
        self.labor_data_year = self.yaml_file['defaults']['labor_data_year']
        self.analysis_year = self.yaml_file['defaults']['analysis_year']
        self.coeffs = self.yaml_file['cooling_unit_calc']['coeffs']
        self.cooling_unit_cost = self.yaml_file['cooling_unit_calc']['cost']
        self.pipe_schedules = pd.read_csv(self.paths['pipe_dimensions'],index_col = None,header = 0)


    def inputs_processing(self):
        self.inverter_rating_kw_ac = self.system_rating_kw_ac / self.transformer_efficiency
        self.fuelcell_system_inverter_rating_kw_dc = (
            self.inverter_rating_kw_ac / self.inverter_efficiency *
            (1 + self.stack_voltagedegradation_endoflife)
        )

        self.n_fuelcellstack_units = math.ceil(
            self.fuelcell_system_inverter_rating_kw_dc / self.fuelcellstack_unit_rating_kw_dc)
        self.n_inverter_units = math.ceil(
            self.fuelcell_system_inverter_rating_kw_dc / self.inverter_unit_rating_kw_dc)

        self.n_cooling_units = np.round(
            self.coeffs['a'] * self.fuelcell_stack_efficiency_ratedpower_EOL_LHV ** 3 +
            self.coeffs['b'] * self.fuelcell_stack_efficiency_ratedpower_EOL_LHV ** 2 +
            self.coeffs['c'] * self.fuelcell_stack_efficiency_ratedpower_EOL_LHV +
            self.coeffs['d'], 0)


        self.cooling_unit_rating_kw_dc = (
            self.fuelcell_system_inverter_rating_kw_dc / self.n_cooling_units)

        self.equipment_ratings = pd.DataFrame(
            columns=['Equipment', 'Unit rating (kW/unit)', 'Number of units'],
            data=[
                ['Fuel cell stack', self.fuelcellstack_unit_rating_kw_dc, self.n_fuelcellstack_units],
                ['Inverter/MVT', self.inverter_unit_rating_kw_dc, self.n_inverter_units],
                ['Cooling', self.cooling_unit_rating_kw_dc, self.n_cooling_units]
            ]
        )
        self.equipment_ratings.set_index('Equipment', inplace=True)
        self.equipment_ratings.to_csv(self.paths['equipment_ratings'])

        # make variable names for relevant inputs, do some simple calculations, and save them to local config (parameters_pod)
        podGrid = self.config['fuel']['podrack']['grid_per_pod']
        xPodCount = self.config['general']['layout']['x_pod_count']
        fcb_count = int(self.equipment_ratings.loc['Fuel cell stack', 'Number of units'])
        cool_count = int(self.equipment_ratings.loc['Cooling', 'Number of units'])
        invtrans_count = math.ceil(fcb_count / (podGrid[0] * podGrid[1] * podGrid[2]))

        self.config['fuel']['rack']['stack']['count'] = fcb_count
        self.config['invertertransformer']['unit']['count'] = invtrans_count
        self.config['cooling']['unit']['count'] = cool_count
        self.config['fuel']['podrack']['grid'] = [xPodCount, math.ceil(invtrans_count/xPodCount)]

        spacing_m = self.config['general']['pad']['spacing_mm']/1000
        roadWidth = self.config['general']['road']['lanecount'] * self.config['general']['road']['lane_width_m']
        self.config['general']['pad']['spacing_m'] = spacing_m
        self.config['general']['pad']['roadWidth'] = roadWidth
        self.config['general']['pad']['roadMargin'] = (spacing_m - roadWidth) / 2

        self.pemfc_cost_USDpkW = self.df_pemfc_costs.loc[self.project_year,'PEMFC ' + self.cost_scenario + ' ($/kW)']
        self.inverter_cost_USDpkW = self.df_invtrans_costs.loc[self.project_year,'Inverter ' + self.cost_scenario + ' ($/kW)']
        self.transformer_cost_USDpkW = self.df_invtrans_costs.loc[self.project_year,'Transformer ' + self.cost_scenario + ' ($/kW)']

        self.df_equipment_costs.loc['Fuel cell stack','Cost ($/kWnet)']=self.pemfc_cost_USDpkW
        self.df_equipment_costs.loc['Inverter/MVT','Cost ($/kWnet)']=self.inverter_cost_USDpkW + self.transformer_cost_USDpkW
        self.df_equipment_costs.loc['Cooling','Cost ($/kWnet)'] = self.n_cooling_units*self.cooling_unit_cost/self.fuelcell_system_inverter_rating_kw_dc

        []

    def geometry_generation(self, makeMap=False):
        # create all primary infrastructure (buildings, pads, fuel cells, invertertransformers, cooling units, transformers)
        fuelCellBuilding, self.config = primaryInfra.makeFuelCellBuilding(self.config)
        coolingPad, self.config = primaryInfra.makeCoolingPad(self.config, fuelCellBuilding['dimensions_m'][1])
        transformerPad = primaryInfra.makeSingleTransformerPad(self.config, fuelCellBuilding['dimensions_m'][1])
        controlBuilding = secondaryInfra.makeBuilding(self.config, 'control')
        securityGate = secondaryInfra.makeBuilding(self.config, 'gate')

        # move primary infrastructure
        geometries = primaryInfra.moveStructures(   self.config, coolingPad, fuelCellBuilding, transformerPad, 
                                                    controlBuilding, securityGate)
        
        # make pipes
        warmPipesMGeo, coldPipesMGeo, mixedPipesMGeo = pipes.makeMediumPipes(self.config, geometries)
        h2PipeGeo, mixedPipesLGeo = pipes.makeLargePipes(self.config, geometries)
        geometries = pipes.appendPipes( geometries, warmPipesMGeo, coldPipesMGeo, mixedPipesMGeo, 
                                        h2PipeGeo, mixedPipesLGeo)

        # make pipes
        warmPipesMGeo, coldPipesMGeo, mixedPipesMGeo = pipes.makeMediumPipes(self.config, geometries)
        h2PipeGeo, mixedPipesLGeo = pipes.makeLargePipes(self.config, geometries)
        geometries = pipes.appendPipes( geometries, warmPipesMGeo, coldPipesMGeo, mixedPipesMGeo, 
                                        h2PipeGeo, mixedPipesLGeo)

        # make cables 
        acLCableGeo = cables.makeLargeCables(self.config, geometries)
        acMCableGeo, dcMCableGeo = cables.makeMediumCables(self.config, geometries)
        acSCableGeo = cables.makeSmallCables(self.config, geometries)
        geometries = cables.appendCables(geometries, acLCableGeo, acMCableGeo, dcMCableGeo, acSCableGeo)

        # make structures
        parkingPadGeo, parkingSpotGeo = secondaryInfra.makeParking(self.config, geometries)
        geometries = secondaryInfra.appendParking(geometries, parkingPadGeo, parkingSpotGeo)

        roadsGeo = secondaryInfra.makeRoads(self.config, geometries)
        yellowlinesGeo, stopbarsGeo = secondaryInfra.makeRoadMarkings(self.config, geometries)
        geometries = secondaryInfra.appendRoads(geometries,roadsGeo, yellowlinesGeo, stopbarsGeo)

        pondGeo = secondaryInfra.makePond(geometries, 0.6, 0.3)
        geometries = secondaryInfra.appendPond(geometries, pondGeo)

        df, pipeDict = computeMeasurements.makeMeasurements(self.config, geometries)

        # set local variables
        self.plant_layout_params = geometries
        self.df_plant_measurements = df
        self.pipe_params = pipeDict

        # write out intermediate results
        with open(self.paths['parameters_pod'], 'wb') as picklefile:
            pickle.dump(geometries, picklefile)
        df.to_csv(self.paths['measurements_pod'], index=False)
        with open(self.paths['pipe_params'], 'w') as jsonfile:
            json.dump(pipeDict, jsonfile)

        if makeMap:
            plotting.plotMap(self.config, geometries)

    def cost_model(self):
        self.df_cpi, self.df_spi, self.labor_install_data = lcf.get_national_datasets(paths=self.paths)

        hist_cost_index = fin.calculate_hist_cost_index(self.analysis_year, self.df_hist_cost)
        steel_inflation = self.df_spi.loc[self.analysis_year, 'spi'] / self.df_spi.loc[2012, 'spi']
        inflation = fin.calculate_inflation(self.df_cpi,self.analysis_year)

        df_equipment_costs_total = pd.DataFrame(columns=self.state_list)
        df_final = pd.DataFrame(columns=self.state_list)

        for state in self.state_list:
            sales_tax = self.df_state.loc[state, ('Sales Tax', 'Utility')]
            poi = round(self.system_rating_kw_ac / 1000, 2)
            print('Sales Tax', sales_tax)

            # Equipment cost
            for eq in ['Fuel cell stack', 'Inverter/MVT','Cooling']:
                unit_cost = ec.calculate_equipment_cost_per_kW(self.equipment_ratings, self.df_equipment_costs, self.system_rating_kw_ac, eq)
                df_equipment_costs_total.loc[eq, state] = unit_cost * self.system_rating_kw_ac
                df_final.loc[f'{eq} cost', state] = unit_cost
            # BOS + Labor

            struct_bos, df_struct, df_pipe_design,df_valves_fittings_instr = sbop.get_structural_bos(
                self.df_utility, self.system_rating_kw_ac, self.paths, self.df_state, state,
                hist_cost_index, self.df_plant_measurements,
                self.equipment_ratings, self.plant_layout_params, self.pipe_params, self.config,
                self.fuelcell_stack_efficiency_ratedpower_EOL_LHV,self.pipe_schedules)
            df_final.loc['Structural BOS', state] = struct_bos

            elec_bos, df_elec, df_cable_design, df_ground_cable_design = ebop.get_electrical_bos(self.paths,
                self.df_utility, hist_cost_index, self.df_state, state,
                self.equipment_ratings, self.df_inputs, self.system_rating_kw_ac,
                self.df_plant_measurements, self.plant_layout_params)
            df_final.loc['Electrical BOS', state] = elec_bos

            install_cost, df_install, df_wage = lcf.calculate_install_cost(
                df_elec, df_struct, self.df_utility, self.df_labor, self.df_labor_weight,
                self.df_state, state, self.system_rating_kw_ac)
            df_final.loc['Install Labor & Equipment', state] = install_cost

            # Bare cost
            # Combine all material cost data vertically and rename the column
            #df_equipment_costs_total['Material Cost'] = df_equipment_costs_total[state]
        
            df_equipment_material_costs = df_equipment_costs_total.rename(columns = {state:'Material Cost'})

            df_material_cost = pd.concat([
                df_struct[['Material Cost']],
                df_elec[['Material Cost']],
                df_equipment_material_costs[['Material Cost']]
            ], axis=0)

            df_material_cost.columns = ['Material Cost']  # Ensure uniform column name

            # Combine with labor and equipment costs side by side
            df_bare_cost = pd.concat([df_material_cost, df_install[['Labor Cost', 'Equipment Cost']]], axis=1)
            df_bare_cost_sum = df_bare_cost.sum(axis=1)

            df_bare_cost_sum.to_csv('Results/testing/df_bare_cost_sum.csv')
            # EPC + Misc
            df_epc_cost, epc_kw = ic.calculate_total_EPC_cost(self.df_EPC_perc, df_bare_cost_sum, self.system_rating_kw_ac)
            df_final.loc['EPC Costs', state] = epc_kw

            land_cost = ic.calculate_land_acq_cost(self.df_inputs, self.df_plant_measurements, self.system_rating_kw_ac)
            permit_cost = ic.calculate_permitting_cost(state, self.df_state, self.df_inputs, self.system_rating_kw_ac, inflation)
            trans_cost, other_eng = ic.calculate_transmission_interconnection_cost()

            df_contingency_cost, contingency = ic.calculate_total_contingency_cost(self.df_contingency_perc, df_bare_cost_sum, df_epc_cost, self.system_rating_kw_ac)
            sales_tax_cost = ic.calculate_sales_tax_cost(df_bare_cost, other_eng, land_cost, self.system_rating_kw_ac,sales_tax)


            # Assign costs to df_final
            #df_final.loc['Land Acquisition', state] = land_cost
            #df_final.loc['Permitting Fee (if any)', state] = permit_cost
            df_final.loc['Transmission and Interconnection', state] = trans_cost
            df_final.loc['Contingency', state] = contingency
            df_final.loc['Sale Tax (if any)', state] = sales_tax_cost
            df_final.loc['Total Installed Cost', state] = df_final.loc[:, state].sum()

            total_plant_cost_kW = df_final.loc[['Fuel cell stack cost', 'Inverter/MVT cost','Cooling cost'],state].sum() + df_final.loc['Structural BOS', state] + df_final.loc['Electrical BOS',state]\
                            + df_final.loc['Install Labor & Equipment', state] +  df_final.loc['EPC Costs', state]  + df_final.loc['Contingency', state]                                                                                                        

            total_plant_cost = total_plant_cost_kW*self.system_rating_kw_ac

            # Owner's Cost
            owners_cost_total, owners_cost_kW,df_owners_costs,df_owners_costs_summary = ic.calculate_owners_cost(self.paths,total_plant_cost,self.df_inputs,self.df_plant_measurements,state,self.df_state,inflation,self.system_rating_kw_ac)

            df_final.loc['Owners Costs',state] = float(owners_cost_kW)
            df_final.loc['Total Overnight Cost',state] = float(df_final.loc['Total Installed Cost', state]) + owners_cost_kW

            # Create a table with miscellaneous costs
            df_miscellaneous_costs = pd.DataFrame(columns = [state])
            #df_miscellaneous_costs.loc['Land Aquisition',state]=df_final.loc['Land Acquisition',state]*self.system_rating_kw_ac
            #df_miscellaneous_costs.loc['Permitting Fee (if any)',state]=df_final.loc['Permitting Fee (if any)', state]*self.system_rating_kw_ac
            df_miscellaneous_costs.loc['Transmission and Interconnection',state]=df_final.loc['Transmission and Interconnection',state]*self.system_rating_kw_ac
            df_miscellaneous_costs.loc['Contingency',state] = df_final.loc['Contingency',state]*self.system_rating_kw_ac
            df_miscellaneous_costs.loc['Sale Tax (if any)',state]=df_final.loc['Sale Tax (if any)',state]*self.system_rating_kw_ac
            df_miscellaneous_costs.loc['EPC Costs',state] = df_final.loc['EPC Costs',state]*self.system_rating_kw_ac
            df_miscellaneous_costs.loc['Total',state]=df_miscellaneous_costs[state].sum()

            _,_,df_allcosts_aggregated = ic.cost_table_aggregation(self.system_rating_kw_ac,df_equipment_costs_total,df_struct,df_elec,df_miscellaneous_costs,df_final,df_owners_costs_summary)

            # FOM and VOM
            FOM, FOM_kW = ic.calculate_FOM(self.paths,df_allcosts_aggregated,self.system_rating_kw_ac)
            VOM, VOM_kWh = ic.calculate_VOM(self.paths,self.system_rating_kw_ac)

            # Write out final table for plotting
            #df_final.to_csv('results/Results for plotting/costs_per_kw_'+cost_scenario + 'deployment_'+str(project_year)+'.csv', index=True)
            df_final.to_csv(self.paths['output_directory_csv'] + '/costs_per_kw_'+self.cost_scenario + 'cost_'+str(self.project_year)+'.csv', index=True)

            # Output file name
            #results_file_name = f'Results/testing/cost_table_results_{self.deployment_scenario}deployment_{self.project_year}.xlsx'
            results_file_name = self.paths['output_directory_excel'] + '/cost_table_results_' + self.cost_scenario+ 'cost_' + str(self.project_year) + '.xlsx'

            # Create Excel writer
            writer = pd.ExcelWriter(results_file_name, engine='xlsxwriter')
            workbook = writer.book
            header_format = workbook.add_format({'bold': True, 'underline': True})

            # === Sheet 1: Costs per kW ===
            worksheet = workbook.add_worksheet('Costs per kW')
            writer.sheets['Costs per kW'] = worksheet
            worksheet.write_string(0, 0, 'Cost by category ($USD/kWnet)', header_format)
            df_final.to_excel(writer, sheet_name='Costs per kW', startrow=1, startcol=0, index=True)

            # === Sheet 2: Costs Details===
            worksheet = workbook.add_worksheet('Costs Broken Out')
            writer.sheets['Costs Broken Out'] = worksheet
            startrow = 0
            df_allcosts_aggregated = df_allcosts_aggregated[['Total Cost ($)','Total Cost ($/kW)']]
            df_allcosts_aggregated.to_excel(writer,sheet_name = 'Costs Broken Out',startrow=1,startcol=0,index=True)

            # === Sheet 3: Detailed Cost Results ===
            worksheet = workbook.add_worksheet('Detailed Cost Results')
            writer.sheets['Detailed Cost Results'] = worksheet

            startrow = 0  # initialize starting row

            # Write Equipment Costs
            worksheet.write_string(startrow, 0, 'Equipment costs', header_format)
            startrow += 1
            df_equipment_costs_total.loc['Total'] = df_equipment_costs_total.sum()
            df_equipment_costs_total.to_excel(writer, sheet_name='Detailed Cost Results', startrow=startrow, startcol=0, index=True)

            startrow += df_equipment_costs_total.shape[0] + 2

            # Write Installation Costs
            worksheet.write_string(startrow, 0, 'Total Install Cost', header_format)
            startrow += 1
            df_bare_cost.fillna(0,inplace=True)
            df_bare_cost['Total Bare Cost'] = df_bare_cost['Material Cost'] + df_bare_cost['Labor Cost']+ df_bare_cost['Equipment Cost']
            df_bare_cost['Bare Cost ($/kW)'] = df_bare_cost['Total Bare Cost']/self.system_rating_kw_ac
            df_bare_cost_epc_cont= pd.concat([df_bare_cost,df_epc_cost,df_contingency_cost],axis=1)
            df_bare_cost_epc_cont.columns = ['Material Cost','Labor Cost','Equipment Cost','Total Bare Cost', 'Bare Cost ($/kW)','EPC Cost','Contingency Cost']

            df_bare_cost_epc_cont.to_excel(writer, sheet_name='Detailed Cost Results', startrow=startrow, startcol=0, index=True)
            startrow += df_bare_cost_epc_cont.shape[0] + 2

            # Write Miscellaneous Costs
            worksheet.write_string(startrow, 0, 'Miscellaneous costs', header_format)
            startrow += 1
            df_miscellaneous_costs.to_excel(writer, sheet_name='Detailed Cost Results', startrow=startrow, startcol=0, index=True)
            startrow += df_miscellaneous_costs.shape[0] + 2

            # Write Total Installed Cost, owners costs, and total overnight costs
            misc_costs_clean = df_miscellaneous_costs.drop(index = 'Total', errors='ignore')
            bare_cost_clean = df_bare_cost.drop(columns=['Total Bare Cost','Bare Cost ($/kW)'], errors='ignore')

            # Compute total installed cost
            df_total_installed_cost = pd.DataFrame(index =['Total Installed Cost'])
            df_total_installed_cost['Total Cost ($)'] = misc_costs_clean.sum().sum() + bare_cost_clean.sum().sum()
            df_total_installed_cost['Total Cost ($/kW)'] = (misc_costs_clean.sum().sum() + bare_cost_clean.sum().sum())/self.system_rating_kw_ac

            

            df_total_overnight_cost = pd.DataFrame(index=['Total Overnight Cost'])
            df_total_overnight_cost['Total Cost ($)'] = misc_costs_clean.sum().sum() + bare_cost_clean.sum().sum() + owners_cost_total
            df_total_overnight_cost['Total Cost ($/kW)'] = (misc_costs_clean.sum().sum() + bare_cost_clean.sum().sum() + owners_cost_total)/self.system_rating_kw_ac

            df_owners_costs = df_owners_costs.rename(columns = {'Cost ($)':'Total Cost ($)','Cost ($/kW)':'Total Cost ($/kW)'})

            df_total_installed_owners_overnight_cost = pd.concat([df_total_installed_cost,df_owners_costs,df_total_overnight_cost],axis = 0)

            # dict_total_installed_owners_overnight_cost = {}
            # dict_total_installed_owners_overnight_cost['Total Installed Cost ($)'] = misc_costs_clean.sum().sum() + bare_cost_clean.sum().sum()
            # dict_total_installed_owners_overnight_cost['Owner\'s Costs ($)'] = owners_cost_total
            # dict_total_installed_owners_overnight_cost['Total Overnight Cost ($)'] = dict_total_installed_owners_overnight_cost['Total Installed Cost ($)'] + dict_total_installed_owners_overnight_cost['Owner\'s Costs ($)']

            # df_total_installed_owners_overnight_cost = pd.DataFrame.from_dict(dict_total_installed_owners_overnight_cost,orient = 'index',columns = ['Cost ($)'])
            # df_total_installed_owners_overnight_cost['Cost ($/kW)'] = df_total_installed_owners_overnight_cost['Cost ($)']/self.system_rating_kw_ac
            # Write label
            worksheet.write_string(startrow, 0, 'Total Installed Cost', header_format)
            startrow += 2  # Move down two rows

            # Write the installed, owners, and overnight costs to Excel
            #df_total = pd.DataFrame({0: [total_install_cost]}, index=['Total Installed Cost'])
            df_total_installed_owners_overnight_cost.to_excel(writer, sheet_name='Detailed Cost Results', startrow=startrow, startcol=0, index=True)
            #startrow += pd.DataFrame(df_total_installed_owners_overnight_cost).shape[0] + 2

            # Owner's cost

            # Overnight cost

            # === Sheet 4: Plant design details ===
            worksheet = workbook.add_worksheet('Plant design details')
            writer.sheets['Plant design details'] = worksheet
            startrow = 0

            worksheet.write_string(startrow, 0, 'Plant-wide measurements', header_format)
            startrow += 1
            self.df_plant_measurements.to_excel(writer, sheet_name='Plant design details', startrow=startrow, startcol=0, index=True)
            startrow += self.df_plant_measurements.shape[0] + 2

            worksheet.write_string(startrow, 0, 'Pipe design details', header_format)
            startrow += 1
            df_pipe_design.to_excel(writer, sheet_name='Plant design details', startrow=startrow, startcol=0, index=True)
            startrow += df_pipe_design.shape[0] + 2

            worksheet.write_string(startrow, 0, 'Valve, fitting, and instr design details', header_format)
            startrow += 1
            df_valves_fittings_instr.to_excel(writer, sheet_name='Plant design details', startrow=startrow, startcol=0, index=True)
            startrow += df_valves_fittings_instr.shape[0] + 2

            worksheet.write_string(startrow, 0, 'Electric cable design details', header_format)
            startrow += 1
            df_cable_design.to_excel(writer, sheet_name='Plant design details', startrow=startrow, startcol=0, index=True)
            startrow += df_cable_design.shape[0] + 2

            worksheet.write_string(startrow, 0, 'Electrical grounding design details', header_format)
            startrow += 1
            df_ground_cable_design.to_excel(writer, sheet_name='Plant design details', startrow=startrow, startcol=0, index=True)

            # Save the Excel file
            writer._save()
            print(f"Cost model completed. Results saved to {results_file_name}")


