import pandas as pd
import numpy as np

A = 'Value A'
B = 'Value B'
C = 'Value C'
D = 'Value D'

def get_total_EPC_cost(EPC_table, df_bare_cost, project_size):
    df_EPC_cost = df_bare_cost.mul(EPC_table['EPC_perc'], axis=0)
    EPC_cost_per_kW = df_EPC_cost.sum().sum() / project_size
    return df_EPC_cost, EPC_cost_per_kW

def get_total_Contingency_cost(Contingency_table, df_bare_cost, df_EPC_cost, project_size):   
    df_contingency_cost = (df_bare_cost + df_EPC_cost).mul(Contingency_table['Contigency_perc'],axis=0)
    contingency_cost_per_kW = df_contingency_cost.sum().sum() / project_size
    return df_contingency_cost, contingency_cost_per_kW

def get_land_acq_cost(df_inputs,df_plant_measurements,project_size):
    # Should change this to dollars per acre
    m2_per_acre = 4046.86
    total_land_acres = df_plant_measurements.loc[df_plant_measurements['Property']=='Total plant area (m2)','Value'].values.tolist()[0]/m2_per_acre
    land_acq_cost_perkW = df_inputs.loc['Land Acquisition ($/acre)', A]*total_land_acres/project_size
    return land_acq_cost_perkW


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


def get_sales_tax_cost(material_cost, equipment_cost, sales_tax, project_size):
    total_tax = (material_cost+equipment_cost)*sales_tax
    tax_per_kilowatt = total_tax/(project_size)
    
    return tax_per_kilowatt

def get_total_cost(df_final, state):
    total_cost = df_final[state].sum()
    
    return total_cost

def cost_category_df_entry(cost_category_name,job_quantity,labor_hours,material_cost,equipment_cost):
    df_out = pd.DataFrame(index=[cost_category_name])
    df_out['Job Quantity']=job_quantity
    df_out['Labor Hours'] = labor_hours
    df_out['Material Cost Per Unit'] = material_cost
    df_out['Equipment Cost Per Unit'] = equipment_cost

    return df_out


def cost_table_aggregation(project_size,df_equipment_costs,df_structural_bos,df_electrical_bos,df_indirect_costs,df_final):
    df_equipment_costs = df_equipment_costs.rename(columns = {'United States':'Total Cost ($)'})
    df_equipment_costs_total = pd.DataFrame(index=['Total Primary Equipment Cost'])
    df_equipment_costs_total['Total Cost ($)'] = df_equipment_costs.loc['Total','Total Cost ($)']
    df_equipment_costs = df_equipment_costs.drop(index='Total')
    df_equipment_costs = pd.concat([df_equipment_costs,df_equipment_costs_total],axis=0)

    df_indirect_costs = df_indirect_costs.rename(columns={'United States':'Total Cost ($)'})

    #df_plant_total_overnight_cost = df_plant_total_overnight_cost.rename(columns = {'United States':'Total Cost ($)'})

    df_fcb_aggregated= pd.DataFrame(index=['Fuel cell building'])
    df_fcb_aggregated['Total Cost ($)']= df_structural_bos.loc[['Fuel cell building foundation and structure',
                                                                'Fuel cell building stack racks'],
                                                                'Material Cost'].sum()
    df_coolingpad_foundation = pd.DataFrame(index = ['Cooling pad foundation'])
    df_coolingpad_foundation['Total Cost ($)'] = df_structural_bos.loc['Foundation for inverters and coolers','Material Cost']
    df_forklift_aggregated = pd.DataFrame(index=['Forklift and refueling infrastructure'])
    df_forklift_aggregated['Total Cost ($)'] = df_structural_bos.loc[['Forklift H2 storage tank',
                                                                    'Forklift'],
                                                                    'Material Cost'].sum()
    df_maintenance_building = pd.DataFrame(index=['Maintenance and control building'])
    df_maintenance_building['Total Cost ($)'] = df_structural_bos.loc[['O & M Building'],'Material Cost'].sum()
    df_siteprep_aggregated = pd.DataFrame(index=['Site Preparation'])
    # df_siteprep_aggregated['Total Cost ($)'] = df_structural_bos.loc[['Site Preparation (Geotechnical Investigation)',
    #                                                  'Site Preparation (Clearing and Grubbing)',
    #                                                  'Site Preparation (Soil Stripping and stockpiling)',
    #                                                  'Site Preparation (Grading)',
    #                                                  'Site Preparation (Compaction)',
    #                                                  'Preconstruction Surveys'],'Material Cost'].sum()
    
    df_siteprep_aggregated['Total Cost ($)'] = df_structural_bos.loc['Site preparation','Material Cost']
    df_piping = pd.DataFrame(index=['Piping'])
    df_piping['Total Cost ($)'] = df_structural_bos.loc[['Hydrogen pipe (very small)',
                                                     'Hydrogen pipe (small)',
                                                     'Hydrogen pipe (medium)',
                                                     'Hydrogen pipe (large)',
                                                     'Air pipe (small)',
                                                     'Water pipe (medium)',
                                                     'Air duct',
                                                     'Coolant interpad-FCB large',
                                                     'Coolant FCB medium',
                                                     'Coolant FCB small',
                                                     'Coolant FCB very small',
                                                     'Coolant radpad-interpad-FCB large',
                                                     'Coolant radpad medium',
                                                     'Coolant radpad small'],'Material Cost'].sum()

    df_valves_fittings_instr = pd.DataFrame(index=['Valves, Fittings, and Instrumentation'])
    df_valves_fittings_instr['Total Cost ($)'] = df_structural_bos.loc[['Hydrogen shutoff valve flange',
                                                                        'Coolant FCB shutoff valve flange',
                                                                        'Hydrogen shutoff valve',
                                                                        'Coolant FCB shutoff valve',
                                                                        'Hydrogen small reducing tee connectors',
                                                                        'Coolant FCB small reducing tee connectors',
                                                                        'Coolant FCB air relief valve',
                                                                        'Hydrogen FCB pressure relief valve',
                                                                        'Hydrogen medium reducing tee connectors',
                                                                        'Coolant FCB medium reducing tee connectors',
                                                                        'Hydrogen large reducing tee connectors',
                                                                        'Coolant FCB large reducing tee connectors',
                                                                        'Coolant FCB thermocouple',
                                                                        'Hydrogen flow meter',
                                                                        'FCB IR-UV camera',
                                                                        'Hydrogen sensors',
                                                                        'Ultrasonic gas leak detectors',
                                                                        'Coolant  radpadshutoff valve flange',
                                                                        'Coolant radpad medium reducing tee connectors',
                                                                        'Coolant radpad shutoff valve',
                                                                        'Coolant radpad large reducing tee connectors',
                                                                        'Coolant radpad thermocouple',
                                                                        ],'Material Cost'].sum() 

    # df_accessroads_parking = pd.DataFrame(index=['Access Roads and Parking'])
    # df_accessroads_parking['Total Cost ($)']=df_structural_bos.loc['Access Roads and Parking','Material Cost']
    df_security_fencing = pd.DataFrame(index=['Security Fencing'])
    df_security_fencing['Total Cost ($)'] = df_structural_bos.loc['Security Fencing','Material Cost']
    #df_const_management = pd.DataFrame(index=['Construction management'])
    #df_const_management['Total Cost ($)'] = df_structural_bos.loc[['Temporary Office','Storage Box'],'Material Cost'].sum()
    
    

    #df_structural_bos_aggregated = pd.concat([df_fcb_aggregated,df_coolingpad_foundation,df_forklift_aggregated,df_maintenance_building,df_siteprep_aggregated,df_piping,df_valves_fittings_instr,df_accessroads_parking,df_security_fencing,df_const_management],axis=0)
    df_structural_bos_aggregated = pd.concat([df_fcb_aggregated,df_coolingpad_foundation,df_forklift_aggregated,df_maintenance_building,df_siteprep_aggregated,df_piping,df_valves_fittings_instr,df_security_fencing],axis=0)
    
    df_sbos_total = pd.DataFrame(index=['Total Structural BOS Cost'])
    df_sbos_total['Total Cost ($)'] = df_structural_bos_aggregated.loc[:,'Total Cost ($)'].sum()
    df_structural_bos_aggregated = pd.concat([df_structural_bos_aggregated,df_sbos_total],axis=0)

    df_cabling_aggregated = pd.DataFrame(index=['Cabling'])
    df_cabling_aggregated['Total Cost ($)']=df_electrical_bos.loc[['Fuel cell building DC cabling (small)',
                                                              'Fuel cell building DC cabling (medium)',
                                                              'Fuel cell building AC cabling (small)',
                                                              'Fuel cell building AC cabling (medium)',
                                                              'Fuel cell building AC cabling (large)',
                                                              'FCB-substation bulk cabling'],'Material Cost'].sum()
    df_grounding_aggregated = pd.DataFrame(index=['Grounding'])
    df_grounding_aggregated['Total Cost ($)']=df_electrical_bos.loc[['Fuel cell building DC grounding (small)',
                                                              'Fuel cell building DC grounding (medium)'],'Material Cost'].sum()#,
                                                              #'Fuel cell building AC grounding (small)',
                                                              #'Fuel cell building AC grounding (medium)',
                                                              #'Fuel cell building AC grounding (large)',
                                                              #'FCB-substation bulk grounding'],'Material Cost'].sum()
    df_conduit_aggregated = pd.DataFrame(index=['Conduit'])
    df_conduit_aggregated['Total Cost ($)']=df_electrical_bos.loc[['Fuel cell building DC conduit (small)',
                                                              'Fuel cell building DC conduit (medium)',
                                                              'Fuel cell building DC grounding conduit (small)',
                                                              'Fuel cell building DC grounding conduit (medium)',],'Material Cost'].sum()

                                
    df_cbsg_aggregated = pd.DataFrame(index=['Combiner boxes and Switchgear'])
    df_cbsg_aggregated['Total Cost ($)'] = df_electrical_bos.loc[['Junction/Combiner Boxes',
                                                              'PV Combining Switchgear (PVCS)'],'Material Cost'].sum()
    df_substation = pd.DataFrame(index = ['On-site substation'])
    df_substation['Total Cost ($)'] = df_electrical_bos.loc['On-site transformer & Substation','Material Cost']

    df_instr_control = pd.DataFrame(index = ['Instrumentation and Control'])
    df_instr_control['Total Cost ($)'] = df_electrical_bos.loc['Instrumentation and Control','Material Cost']

    df_electrical_bos_aggregated = pd.concat([df_cabling_aggregated,df_grounding_aggregated,df_cbsg_aggregated,df_substation,df_conduit_aggregated,df_instr_control],axis=0)
    df_ebos_total = pd.DataFrame(index = ['Total Electrical BOS Cost'])
    df_ebos_total['Total Cost ($)'] = df_electrical_bos_aggregated.loc[:,'Total Cost ($)'].sum()
    df_electrical_bos_aggregated = pd.concat([df_electrical_bos_aggregated,df_ebos_total],axis=0)

    # df_transmission = pd.DataFrame(index=['Transmission Line'])
    # df_transmission['Total Cost ($)'] = df_final.loc['Transmission Line (if any)','United States']*project_size
    # df_interconnect = pd.DataFrame(index=['Interconnection Fee'])
    # df_interconnect['Total Cost ($)'] = df_final.loc['Interconnection Fee','United States']*project_size

    df_transmission_interconnection = pd.DataFrame(index = ['Transmission and Interconnection'])
    df_transmission_interconnection['Total Cost ($)'] = df_final.loc['Transmission and Interconnection','United States']*project_size

    df_install_labor_equip = pd.DataFrame(index = ['Install Labor & Equipment'])
    df_install_labor_equip['Total Cost ($)']=df_final.loc['Install Labor & Equipment','United States']*project_size
    # df_epc_overhead = pd.DataFrame(index=['EPC Overhead'])
    # df_epc_overhead['Total Cost ($)'] = df_final.loc['Epc Overhead','United States']*project_size

    #df_indirect_costs = pd.concat([df_install_labor_equip,df_epc_overhead,df_indirect_costs],axis=0)
    df_indirect_costs = pd.concat([df_install_labor_equip,df_indirect_costs],axis = 0)
    df_indirect_costs = df_indirect_costs.drop(index='Total')
    df_indirect_total = pd.DataFrame(index=['Total Indirect Cost'])
    df_indirect_total['Total Cost ($)'] = df_indirect_costs.loc[:,'Total Cost ($)'].sum()
    df_indirect_costs = pd.concat([df_indirect_costs,df_indirect_total],axis=0)

    df_equipment_costs['Total Cost ($/kW)'] = df_equipment_costs['Total Cost ($)']/project_size
    df_structural_bos_aggregated['Total Cost ($/kW)'] = df_structural_bos_aggregated['Total Cost ($)']/project_size
    df_electrical_bos_aggregated['Total Cost ($/kW)'] = df_electrical_bos_aggregated['Total Cost ($)']/project_size
    # df_interconnect['Total Cost ($/kW)'] = df_interconnect['Total Cost ($)']/project_size
    # df_transmission['Total Cost ($/kW)'] = df_transmission['Total Cost ($)']/project_size
    df_transmission_interconnection['Total Cost ($/kW)'] = df_transmission_interconnection['Total Cost ($)']/project_size
    df_indirect_costs['Total Cost ($/kW)'] = df_indirect_costs['Total Cost ($)']/project_size

    df_allcosts_aggregated = pd.concat([df_equipment_costs,df_structural_bos_aggregated,df_electrical_bos_aggregated,df_indirect_costs],axis=0)
    df_allcosts_total = pd.DataFrame(index=['Total Plant Cost'])
    df_allcosts_total['Total Cost ($)'] = df_allcosts_aggregated.loc['Total Primary Equipment Cost','Total Cost ($)'] + df_allcosts_aggregated.loc['Total Structural BOS Cost','Total Cost ($)']\
                                        + df_allcosts_aggregated.loc['Total Electrical BOS Cost','Total Cost ($)']\
                                        + df_allcosts_aggregated.loc['Total Indirect Cost','Total Cost ($)']
    df_allcosts_total['Total Cost ($/kW)'] = df_allcosts_aggregated.loc['Total Primary Equipment Cost','Total Cost ($/kW)'] + df_allcosts_aggregated.loc['Total Structural BOS Cost','Total Cost ($/kW)']\
                                        + df_allcosts_aggregated.loc['Total Electrical BOS Cost','Total Cost ($/kW)']\
                                        + df_allcosts_aggregated.loc['Total Indirect Cost','Total Cost ($/kW)']
    df_allcosts_aggregated = pd.concat([df_allcosts_aggregated,df_allcosts_total],axis=0)

    return df_structural_bos_aggregated,df_electrical_bos_aggregated,df_allcosts_aggregated