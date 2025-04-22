import pandas as pd
import numpy as np
import matplotlib as plt
import inverter as inv
import labor_cost_functions as lcf
#import bill_of_material as bom
import statistics as stat
import labor_database as ld


#Create variables for column header strings
A = 'Value A'
B = 'Value B'
C = 'Value C'
D = 'Value D'

#Function to get stack costs
def get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,equipment_string):
    
    equipment_cost_per_kW = df_equipment_costs.loc[equipment_string,'Cost ($/kWnet)']*equipment_ratings.loc[equipment_ratings['Equipment']==equipment_string,'Unit rating (kW/unit)'].values.tolist()[0]*equipment_ratings.loc[equipment_ratings['Equipment']==equipment_string,'Number of units'].values.tolist()[0]/project_size
    
    return equipment_cost_per_kW

# #Function to get final inverter cost
# def get_inverter_cost(df_inputs):
#     x= df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B]
#     if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', A]:
#         inv_price_factor= x
#     else:
#         inv_price_factor = 1
#     if df_inputs.loc['Tracker?', A]:
#         inv_cost= df_inputs.loc['Inverter Price ($/Wac)', A]/df_inputs.loc['DC to AC Ratio', A]
#     else:
#         inv_cost= df_inputs.loc['Inverter Price ($/Wac)', A]/df_inputs.loc['DC to AC Ratio', B]
    
#     return inv_cost

#Function to get final land acquisition cost
def get_land_acq_cost(df_inputs,df_plant_measurements,project_size):
    # Should change this to dollars per acre
    m2_per_acre = 4046.86
    total_land_acres = df_plant_measurements.loc[df_plant_measurements['Property']=='Total plant area (m2)','Value'].values.tolist()[0]/m2_per_acre
    land_acq_cost_perkW = df_inputs.loc['Land Acquisition ($/acre)', A]*total_land_acres/project_size
    return land_acq_cost_perkW


#Function to get final sales tax cost
def get_sales_tax_cost(material_cost, equipment_cost, sales_tax, project_size):
    total_tax = (material_cost+equipment_cost)*sales_tax
    tax_per_kilowatt = total_tax/(project_size)
    
    return tax_per_kilowatt

def get_structural_bos(df_utility,project_size,df_inputs, df_state, state, hist_cost_index, year, steel_inflation, df_plant_measurements,equipment_ratings,plant_layout_params,config,stack_efficiency_LHV):
    
    # Things to include
    # Fuel cell building (including foundation)
    # Fuel cell building racks
    # Fuel cell building piping
    # Inverter foundations
    # Trenches for inverter cables? Check with Vignesh
    # Foundation for cooling pad
    # Piping for cooling pad
    # Pipes and cables in between buildings

    df_fuelcellbuilding = lcf.fuelcellbuilding(df_plant_measurements,equipment_ratings,plant_layout_params,config)
    #df_coolingpad = lcf.coolingpad(df_plant_measurements)
    df_fou_inv_cooling = lcf.foundation_inverter_cooling(df_utility, project_size, df_inputs, df_plant_measurements, df_state, hist_cost_index, state)
    df_trenches = lcf.trenches(df_utility,project_size, df_inputs, df_plant_measurements,plant_layout_params, df_state, hist_cost_index, state)
    df_piping,pipe_DN,pipe_schedule,pipe_lengths_m,pipe_costs_per_m = lcf.piping(df_utility,project_size, df_inputs, df_plant_measurements,plant_layout_params,config, df_state, hist_cost_index, state,stack_efficiency_LHV)

    df_pipe_design = pd.DataFrame.from_dict([pipe_DN,pipe_schedule,pipe_costs_per_m,pipe_lengths_m]).T.rename(columns = {0:'Pipe DN',1:'Pipe schedule',2:'Pipe cost ($/m)',3:'Total pipe length (m)'})
    df_pipe_design['Total pipe cost ($)'] = df_pipe_design['Pipe cost ($/m)']*df_pipe_design['Total pipe length (m)']

    df_valves_fittings_instr,vfi_pipe_size_dict = lcf.valves_fittings_instr(df_plant_measurements,equipment_ratings,plant_layout_params,config,pipe_DN,df_utility,df_state, hist_cost_index, state)

    df_vfi_foroutput = df_valves_fittings_instr.rename(columns = {'Job Quantity':'Number of units'}).drop(labels = ['Labor Hours','Equipment Cost Per Unit'],axis = 1)
    df_vfi_foroutput['Total cost ($)'] = df_vfi_foroutput['Number of units']*df_vfi_foroutput['Material Cost Per Unit']

    vfi_pipe_dn_dict = {}
    for vfi_category in vfi_pipe_size_dict:
        pipe_size = vfi_pipe_size_dict[vfi_category]
        vfi_pipe_dn_dict[vfi_category] = df_pipe_design.loc[pipe_size,'Pipe DN']

    df_vfi_pipe_dn = pd.DataFrame.from_dict([vfi_pipe_dn_dict]).T.rename(columns = {0:'Pipe DN'})

    df_vfi_foroutput = pd.concat([df_vfi_foroutput,df_vfi_pipe_dn],axis = 1)
    
    # Site prep costs - commenting out for now while we use high-level estimate
    df_pre_sur = lcf.preconstruction_surveys(df_utility, df_inputs, df_state, df_plant_measurements, project_size, state, hist_cost_index)
    # df_acc_roa = lcf.access_roads_and_parking(df_utility, df_state, project_size, state, hist_cost_index, df_pre_sur)
    df_sec_fen = lcf.security_fencing(df_utility, df_pre_sur, df_state, hist_cost_index, state)
    #df_tem_off = lcf.temp_office(df_utility, df_state, hist_cost_index, state)
    #df_sto_box = lcf.storage_box(df_utility, df_state, hist_cost_index, state, project_size)
    df_om_build = lcf.om_building(df_utility, df_state, hist_cost_index, state,project_size)
    # df_site_prep = lcf.site_prep(df_inputs, df_utility, df_state, hist_cost_index, state, df_pre_sur)

    df_site_prep = lcf.site_prep_NETL(project_size)



        
    df_list= [
        df_fuelcellbuilding,
        df_fou_inv_cooling,
        df_trenches,
        df_piping,
        df_valves_fittings_instr,
        #df_pre_sur,
        #df_acc_roa,
        df_sec_fen,
        #df_tem_off,
        #df_sto_box,
        df_om_build,
        df_site_prep
    ]

    df_structural_bos = pd.concat(df_list, sort=False)    
    df_structural_bos['Material Cost'] = df_structural_bos['Material Cost Per Unit']*df_structural_bos['Job Quantity']
    df_structural_bos['Equipment Cost'] = df_structural_bos['Equipment Cost Per Unit']*df_structural_bos['Job Quantity']
    structural_bos = df_structural_bos['Material Cost'].sum()/(project_size)
    
    return structural_bos, df_structural_bos,df_pipe_design,df_vfi_foroutput

def get_electrical_bos(df_structural_bos, df_utility, hist_cost_index, df_state, state, equipment_ratings, df_inputs, project_size, df_plant_measurements,plant_layout_params):

    # Things to include
    # Fuel cell building cabling
    # Inverter cabling
    # Cabling between FCB and inverter, between inverters and transformers
    # Grounding?
    # Any other equipment that is not included in subtation (switches?)
    # Transformer substation (including structural)?
    # Transmission
    size_factor = 1
    
    df_cond_wire,df_cable_design = lcf.conduit_wiring(df_plant_measurements,plant_layout_params,project_size,equipment_ratings, df_utility, hist_cost_index, df_state, state, size_factor)
    df_ground,df_ground_cable_design = lcf.grounding_cable(df_plant_measurements,plant_layout_params,project_size,equipment_ratings, df_utility, hist_cost_index, df_state, state, size_factor)
    df_junc = lcf.junction_box(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, size_factor)
    df_inv_house = lcf.inverter_house(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, project_size)
    df_onsite_trans = lcf.onsite_transmission(df_inv_house, df_utility, df_state, state, hist_cost_index)
    df_pvcs = lcf.pv_combining_switchgear(df_inputs, df_utility, df_state, state, hist_cost_index) # Do we need this for fuel cell systems?
    df_onsite_subs = lcf.onsite_transformer_substation(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, size_factor)
    df_instr_control = lcf.instrumentation_and_control(project_size)
    
    df_list = [
            df_cond_wire,
            df_ground,
            df_junc,
            df_inv_house,
            df_onsite_trans,
            df_pvcs,
            df_onsite_subs,
            df_instr_control
              ]
    
    df_electrical_bos = pd.concat(df_list, sort=False) 
    df_electrical_bos['Material Cost'] = df_electrical_bos['Material Cost Per Unit']*df_electrical_bos['Job Quantity']
    df_electrical_bos['Equipment Cost'] = df_electrical_bos['Equipment Cost Per Unit']*df_electrical_bos['Job Quantity']
    electrical_bos = df_electrical_bos['Material Cost'].sum()/(project_size)
    
    # print("Project Size", project_size, "\n", "Electrical Cost", df_electrical_bos['Material Cost'])
    
    return electrical_bos, df_electrical_bos,df_cable_design,df_ground_cable_design

def get_install_cost(df_electrical_bos, df_structural_bos, df_utility, df_labor, df_labor_weight, df_state, state, project_size, df_inputs, df_labor_table):
    
    df_wage = ld.average_wage_by_state(df_inputs, state, df_labor_table, df_labor, project_size, df_state)
    df_install = pd.concat([df_electrical_bos, df_structural_bos], axis=0, sort=False)
    
    df_install['ID'] = df_install.apply(lambda x:df_utility.loc[x.name,'ID'], axis=1)
    df_install['Labor Cost per Unit per Hour'] = df_install['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Base Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Base Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Base Hourly'])/df_labor_weight[x].sum())
        
    df_install['Labor Cost per Unit'] = df_install['Labor Cost per Unit per Hour']*df_install['Labor Hours']
    df_install['Labor Cost'] = df_install['Labor Cost per Unit']*df_install['Job Quantity']    
    
    install_cost= (df_install['Labor Cost'].sum() + df_install['Equipment Cost'].sum())/(project_size)

    df_install.to_csv('results/ldes_bop_labor_costs.csv')
   

    # print("Project Size", project_size)
    # print("Labor Only Cost", df_install['Labor Cost'].sum()/(project_size*1000000))
    # print ("Equipment Only Cost", df_install['Equipment Cost'].sum()/(project_size*1000000))
    # print("Install Labor & Equipment", install_cost,'\n')
    print("Equipment Cost", df_install['Equipment Cost'].sum(), "Labor Cost", df_install['Labor Cost'].sum())
    return install_cost, df_install, df_wage



def get_oh_p_cost(df_inputs, df_install, df_utility, df_state, state, inflation, hist_cost_index, project_size, poi, df_labor_weight, df_wage, df_epc, df_trans):

    epc_min = df_epc.index[0]
    epc_max = df_epc.index[1]
    # Setting to zero while total EPC is overridden in main script
    overhead_profit_markup = 0#(project_size/1000-epc_min)*(df_epc.loc[epc_max,'Percent']-df_epc.loc[epc_min,'Percent'])/(epc_max-epc_min)+df_epc.loc[epc_min,'Percent']
    
    df_site_prep_trans, transmission_len, transmission_line_factor = lcf.site_prep_transmission(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, poi, df_trans)
    df_site_prep_trans['Material Cost'] = df_site_prep_trans['Material Cost Per Unit']*df_site_prep_trans['Job Quantity']
    df_site_prep_trans['Equipment Cost'] = df_site_prep_trans['Equipment Cost Per Unit']*df_site_prep_trans['Job Quantity']
    df_tower_found = lcf.tower_foundation_installation(transmission_len, df_inputs, transmission_line_factor)
    df_tower_struct = lcf.tower_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_tower_top = lcf.tower_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_cond_trans = lcf.conductor_cable_transmission(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_misc_trans = lcf.misc_assembly_transmission(df_utility)
    df_site_prep_dist = lcf.site_prep_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_wood_found = lcf.wood_pole_foundation_installation(df_tower_found, transmission_len)
    df_wood_struct = lcf.wood_pole_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_wood_top = lcf.wood_pole_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_cond_dist = lcf.conductor_cable_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_misc_dist = lcf.misc_assembly_dist(df_utility)
    df_intercon_fee = lcf.interconnection_fee(df_inputs,df_utility, df_state, state, inflation, project_size, poi)
    
    df_list = [
        df_site_prep_trans,
        df_tower_found, 
        df_tower_struct, 
        df_tower_top, 
        df_cond_trans, 
        df_misc_trans, 
        df_site_prep_dist, 
        df_wood_found, 
        df_wood_struct,
        df_wood_top,
        df_cond_dist,
        df_misc_dist,
        df_intercon_fee
    ]
    
    df_temp = pd.concat(df_list, sort=False)

    df_temp['ID'] = df_temp.apply(lambda x:df_utility.loc[x.name,'ID'], axis=1)
    df_temp['Labor Cost per Unit per Hour'] = df_temp['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Base Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Base Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Base Hourly'])/df_labor_weight[x].sum())  
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost']= df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Labor Cost per Unit per Hour']*df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Job Quantity']*df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Labor Hours']
    df_temp.loc['Tower: Foundation Installation', 'Labor Cost'] = 2*df_temp.loc['Tower: Foundation Installation','Labor Cost per Unit per Hour']*df_temp.loc['Tower: Foundation Installation','Job Quantity']
    df_temp.loc['Tower: Top Assembly', 'Labor Cost'] = df_temp.loc['Tower: Top Assembly','Labor Cost per Unit per Hour']*df_temp.loc['Tower: Top Assembly','Job Quantity']
    df_temp.loc['Conductor and Cable Transmission', 'Labor Cost'] = df_temp.loc['Conductor and Cable Transmission','Labor Cost per Unit per Hour']*df_temp.loc['Conductor and Cable Transmission','Job Quantity']*df_temp.loc['Conductor and Cable Transmission','Labor Hours']                                                                 
    df_temp.loc['Misc. Assembly Units Transmission', 'Labor Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Labor Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Labor Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Labor Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost'])                                                                  
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost']= df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Labor Cost per Unit per Hour']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Job Quantity']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Labor Hours']
    df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost'] = 2*df_temp.loc['Wood Pole: Foundation Installation','Labor Cost per Unit per Hour']*df_temp.loc['Wood Pole: Foundation Installation','Job Quantity']
    df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost'] = df_temp.loc['Wood Pole: Top Assembly','Labor Cost per Unit per Hour']*df_temp.loc['Wood Pole: Top Assembly','Job Quantity']
    df_temp.loc['Conductor and Cable Distribution', 'Labor Cost'] = df_temp.loc['Conductor and Cable Distribution','Labor Cost per Unit per Hour']*df_temp.loc['Conductor and Cable Distribution','Job Quantity']*df_temp.loc['Conductor and Cable Distribution','Labor Hours']                                                                 
    df_temp.loc['Misc. Assembly Units Distribution', 'Labor Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Labor Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost'])                                                                  
    
    
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost'] = df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost Per Unit']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Job Quantity']
    df_temp.loc['Tower: Structure Costs', 'Material Cost']= df_temp.loc['Tower: Structure Costs', 'Job Quantity']*20000
    df_temp.loc['Tower: Foundation Installation', 'Material Cost'] = df_temp.loc['Tower: Foundation Installation', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Tower: Top Assembly', 'Material Cost'] = df_temp.loc['Tower: Top Assembly', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Conductor and Cable Transmission', 'Material Cost'] = df_temp.loc['Conductor and Cable Transmission', 'Material Cost Per Unit']*df_temp.loc['Conductor and Cable Transmission', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Transmission', 'Material Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Structure Costs', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Material Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Material Cost'])                                                                  
    
    df_temp.loc['Wood Pole: Structure Costs', 'Material Cost']= df_temp.loc['Wood Pole: Structure Costs', 'Job Quantity']*20000 
    df_temp.loc['Wood Pole: Foundation Installation', 'Material Cost'] = df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Wood Pole: Top Assembly', 'Material Cost'] = df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Conductor and Cable Distribution', 'Material Cost'] =  df_temp.loc['Conductor and Cable Distribution', 'Material Cost Per Unit']*df_temp.loc['Conductor and Cable Distribution', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Distribution', 'Material Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Structure Costs', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Material Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost'])                                                                  
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost'] = df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost Per Unit']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Job Quantity']
    df_temp.loc['Tower: Foundation Installation', 'Equipment Cost'] = df_temp.loc['Tower: Foundation Installation', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Tower: Top Assembly', 'Equipment Cost'] = df_temp.loc['Tower: Top Assembly', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost'] = df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost Per Unit']*df_temp.loc['Conductor and Cable Transmission', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Transmission', 'Equipment Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Equipment Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Equipment Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Equipment Cost'])                                                                  
    
    df_temp.loc['Wood Pole: Foundation Installation', 'Equipment Cost'] = df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Wood Pole: Top Assembly', 'Equipment Cost'] = df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost'] =  df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost Per Unit']*df_temp.loc['Conductor and Cable Distribution', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Distribution', 'Equipment Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Equipment Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Equipment Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost'])                                                                     
    df_temp['Material Cost Incl OH&P'] = df_temp['Material Cost']
    df_temp['Equipment Cost Incl OH&P'] = df_temp['Equipment Cost']
    
    df_temp.loc['Interconnection Fee Per MW', 'Material Cost'] = df_temp.loc['Interconnection Fee Per MW', 'Material Cost Per Unit']*df_temp.loc['Interconnection Fee Per MW', 'Job Quantity']
    df_temp.loc['Interconnection Fee Per MW', 'Material Cost Incl OH&P'] = (1+overhead_profit_markup)*df_temp.loc['Interconnection Fee Per MW', 'Material Cost']
    
    df_install['Material Cost Incl OH&P'] = (1+overhead_profit_markup)*df_install['Material Cost']
    df_install['Equipment Cost Incl OH&P'] = (1+overhead_profit_markup)*df_install['Equipment Cost']
    df_total_installed_cost=pd.concat([df_temp, df_install], axis=0, sort = False)
    
    df_total_installed_cost['Labor Cost Incl OH&P'] = df_total_installed_cost['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Total Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Total Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Total Hourly'])/df_labor_weight[x].sum())  

    df_total_installed_cost=df_total_installed_cost.fillna(0)
    df_total_installed_cost['Labor Cost Incl OH&P'] = df_total_installed_cost['Labor Cost Incl OH&P']*df_total_installed_cost['Job Quantity']*df_total_installed_cost['Labor Hours']
    
    df_total_installed_cost.loc['Tower: Structure Costs','Labor Cost Incl OH&P'] = (1+.33)*df_total_installed_cost.loc['Tower: Structure Costs','Labor Cost']
    df_total_installed_cost.loc['Tower: Foundation Installation','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Tower: Foundation Installation','Labor Cost']
    df_total_installed_cost.loc['Tower: Top Assembly','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Tower: Top Assembly','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Structure Costs','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Wood Pole: Structure Costs','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Foundation Installation','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Wood Pole: Foundation Installation','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Top Assembly','Labor Cost Incl OH&P'] = (1+.33)*df_total_installed_cost.loc['Wood Pole: Top Assembly','Labor Cost']
    df_total_installed_cost.loc['Misc. Assembly Units Transmission', 'Labor Cost Incl OH&P'] = df_total_installed_cost.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_total_installed_cost.loc['Conductor and Cable Transmission', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Tower: Top Assembly', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Tower: Foundation Installation', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost Incl OH&P'])                                                                  
    df_total_installed_cost.loc['Misc. Assembly Units Distribution', 'Labor Cost Incl OH&P'] = df_total_installed_cost.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_total_installed_cost.loc['Conductor and Cable Distribution', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Wood Pole: Top Assembly', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Wood Pole: Foundation Installation', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost Incl OH&P'])                                                                  
    df_bare_cost = pd.concat([df_total_installed_cost['Material Cost'],df_total_installed_cost['Equipment Cost'],df_total_installed_cost['Labor Cost']],axis=1, sort = False)
    
    trans_dist_list = ['Site Preparation (Clearing and Grubbing) Transmission',
                       'Tower: Foundation Installation',
                       'Tower: Structure Costs',
                       'Tower: Top Assembly',
                       'Conductor and Cable Transmission',
                       'Misc. Assembly Units Transmission',
                       'Site Preparation (Clearing and Grubbing) Distribution',
                       'Wood Pole: Foundation Installation',
                       'Wood Pole: Structure Costs',
                       'Wood Pole: Top Assembly',
                       'Conductor and Cable Distribution',
                       'Misc. Assembly Units Distribution'
                      ]
    
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost'] = sum([df_bare_cost.loc[x].sum() for x in trans_dist_list])*(.1/.9)
      
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost Incl OH&P'] = (1+0.33)*df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost']
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Material Cost Incl OH&P']=0
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Equipment Cost Incl OH&P']=0
    epc_overhead = ((df_total_installed_cost['Equipment Cost Incl OH&P'].sum()+df_total_installed_cost['Labor Cost Incl OH&P'].sum()+df_total_installed_cost['Material Cost Incl OH&P'].sum())-\
                (df_total_installed_cost['Equipment Cost'].sum()+df_total_installed_cost['Labor Cost'].sum()+df_total_installed_cost['Material Cost'].sum()))/(project_size)

    df_total_installed_cost['Total Cost (Without OH&P)'] = df_total_installed_cost['Labor Cost'] + df_total_installed_cost['Material Cost'] + df_total_installed_cost['Equipment Cost']
    df_total_installed_cost['Total Cost Incl OH&P'] = df_total_installed_cost['Labor Cost Incl OH&P'] + df_total_installed_cost['Material Cost Incl OH&P'] + df_total_installed_cost['Equipment Cost Incl OH&P']
    
    return epc_overhead, df_total_installed_cost, df_bare_cost, trans_dist_list

def EPC_costs(bare_erected_cost_perkW):
    EPC_cost_per_kW = 0.2*bare_erected_cost_perkW
    return EPC_cost_per_kW

def process_contingency(fuelcell_cost_perkW,inverterMVT_cost_perkW,cooling_cost_perkW):
    process_contingency_perkW = 0.2*fuelcell_cost_perkW + 0.05*inverterMVT_cost_perkW + 0.0*cooling_cost_perkW
    return process_contingency_perkW

def project_contingency(bare_erected_cost_perkW,EPC_cost_perkW,process_contingency_cost_perkW):
    project_contingency_cost_perkW = 0.1*(bare_erected_cost_perkW+EPC_cost_perkW+process_contingency_cost_perkW)
    return project_contingency_cost_perkW

def total_contingency(bare_erected_cost_perkW,EPC_cost_perkW):
    contingency_cost_perkW = 0.2*(bare_erected_cost_perkW+EPC_cost_perkW)
    return contingency_cost_perkW

def get_permitting_cost(state, df_state, df_inputs, project_size, other_inflation):
    interconnection = df_state.loc[state, ('Building & Electrical PE/Interconnection ($)', 'Utility')]
    
    if df_inputs.loc['Environment Saving?', A].lower()=="no":
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]
    elif df_inputs.loc['Environment Saving?', A].lower()=="yes - low cast":
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]*(1-df_inputs.loc['Environment Permit Reduction', B])
    else:
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]*(1-df_inputs.loc['Environment Permit Reduction', C])
    
    #uncertainty_coeff = stat.mean(df_inputs.loc['Permitting Cost', A], df_inputs.loc['Permitting Cost', B], df_inputs.loc['Permitting Cost', C])
    #NEED RAN INPUT ON UNCERTAINTY TAB
    uncertainty_coeff = df_inputs.loc['Permitting Cost', D]
    permitting_cost = (interconnection + blm_cost)/(project_size)*uncertainty_coeff*other_inflation
    permitting_cost = np.nan_to_num(permitting_cost)   
    return permitting_cost


def get_interconnection_cost(df_utility, df_state, state, other_inflation, project_size, poi, df_inputs):
    df_intercon_fee = lcf.interconnection_fee(df_inputs, df_utility, df_state, state, other_inflation, project_size, poi)
    interconn_cost = float(df_intercon_fee.loc[df_intercon_fee.index[0], 'Job Quantity'])*df_intercon_fee.loc[df_intercon_fee.index[0], 'Material Cost Per Unit']/(project_size)

    return interconn_cost


def get_transmission_cost(df_bare_cost, trans_dist_list, project_size, poi):
    df_bare_cost['Total'] = df_bare_cost['Material Cost']+df_bare_cost['Equipment Cost']+df_bare_cost['Labor Cost']
    transmission_cost = 0
    other_eng = 0
    
    transmission_cost = (sum([df_bare_cost.loc[x,'Total'] for x in trans_dist_list])*(1+(.1/.9)))/(project_size)
    other_eng = sum([df_bare_cost.loc[x,'Total'] for x in trans_dist_list])*(0.1/0.9)

    # print("transmission cost", transmission_cost)
    
    return transmission_cost, other_eng

def get_transmission_interconnection_cost():
    # Set transmission and interconnection cost at $100/kW-AC
    transmission_interconnection_cost = 100

    other_eng = 0
    return transmission_interconnection_cost,other_eng

    
def get_contigency_cost(df_inputs, df_bare_cost, other_eng, df_equipment_costs, land_acq_cost, project_size, sales_tax, epc_overhead, permitting_cost):
    if df_inputs.loc['Improved Logistics', A]:
        contigency_percent = 0.015
    else:
        contigency_percent = 0.03
    
    stack_cost = df_equipment_costs.loc['Fuel cell stack'].values.tolist()[0]
    invertermvt_cost = df_equipment_costs.loc['Inverter/MVT'].values.tolist()[0]
    cooling_cost = df_equipment_costs.loc['Cooling'].values.tolist()[0]

    material_cost = df_bare_cost['Material Cost'].sum()+(stack_cost + invertermvt_cost+cooling_cost + land_acq_cost)*project_size
    equipment_cost = df_bare_cost['Equipment Cost'].sum()+other_eng
    labor_cost = df_bare_cost['Labor Cost'].sum()+other_eng
    
    pre_tax_total = material_cost+equipment_cost+labor_cost
    
    total_tax = (material_cost+equipment_cost)*sales_tax 
    total_epc_overhead = epc_overhead*project_size
    permitting_total = (permitting_cost*project_size)
    pre_contigency_developer_oh_total = pre_tax_total + total_tax + total_epc_overhead + permitting_total
    
    contigency_cost = pre_contigency_developer_oh_total*contigency_percent/(project_size)
    
    return contigency_cost, material_cost, equipment_cost, pre_contigency_developer_oh_total


def get_developer_overhead_cost(pre_contigency_developer_oh_total, project_size):
    #NEED RAN INPUT ON NUMBERS
    developer_overhead = 0.2811*(project_size/1000)**(-0.561)
    developer_overhead_cost = developer_overhead*pre_contigency_developer_oh_total/(project_size)

    # print(project_size, developer_overhead, developer_overhead_cost)

    return developer_overhead_cost


def get_net_profit(df_final,state,project_size, df_profit):
    
    if project_size/1000<5:
        profit_margin = df_profit.loc[5,'Percent']
    elif project_size/1000>100:
        profit_margin = df_profit.loc[100,'Percent']
    else:
        profit_margin = (project_size/1000-5)*(df_profit.loc[100,'Percent']-df_profit.loc[5,'Percent'])/(100-5)+df_profit.loc[5,'Percent']
    
    # print(df_final[state])

    net_profit = df_final[state].sum()*profit_margin
    # print(project_size, profit_margin)

    return net_profit


def get_total_cost(df_final, state):
    total_cost = df_final[state].sum()
    
    return total_cost