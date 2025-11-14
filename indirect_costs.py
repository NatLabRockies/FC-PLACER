import pandas as pd
import numpy as np
from footprint import conversions
import electrical_bop_costs as ebop
import labor_cost_functions as lcf

def calculate_total_EPC_cost(EPC_table, df_bare_cost, project_size):
    df_EPC_cost = df_bare_cost.mul(EPC_table['EPC_perc'], axis=0)
    EPC_cost_per_kW = df_EPC_cost.sum().sum() / project_size
    return df_EPC_cost, EPC_cost_per_kW

def calculate_land_acq_cost(df_inputs,df_plant_measurements,project_size):
    # Should change this to dollars per acre
    total_land_acres = conversions.sqm2acres(df_plant_measurements.loc[df_plant_measurements['Property']=='Total plant area (m2)','Value'].values.tolist()[0])
    land_acq_cost_perkW = df_inputs.loc['Land Acquisition ($/acre)', 'Value A']*total_land_acres/project_size
    return land_acq_cost_perkW

def calculate_permitting_cost(state, df_state, df_inputs, project_size, other_inflation):
    interconnection = df_state.loc[state, ('Building & Electrical PE/Interconnection ($)', 'Utility')]
    
    if df_inputs.loc['Environment Saving?', 'Value A'].lower()=="no":
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]
    elif df_inputs.loc['Environment Saving?', 'Value A'].lower()=="yes - low cast":
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]*(1-df_inputs.loc['Environment Permit Reduction', 'Value B'])
    else:
        blm_cost = df_state.loc[state, ('BLM Cost', 'Utility')]*(1-df_inputs.loc['Environment Permit Reduction', 'Value C'])
    #NEED RAN INPUT ON UNCERTAINTY TAB
    uncertainty_coeff = df_inputs.loc['Permitting Cost', 'Value D']
    permitting_cost = (interconnection + blm_cost)/(project_size)*uncertainty_coeff*other_inflation
    permitting_cost = np.nan_to_num(permitting_cost)   
    return permitting_cost

def calculate_transmission_interconnection_cost():
    # Set transmission and interconnection cost at $100/kW-AC
    transmission_interconnection_cost = 100

    other_eng = 0
    return transmission_interconnection_cost,other_eng


def calculate_total_contingency_cost(Contingency_table, df_bare_cost, df_EPC_cost, project_size):   
    df_contingency_cost = (df_bare_cost + df_EPC_cost).mul(Contingency_table['Contigency_perc'],axis=0)
    contingency_cost_per_kW = df_contingency_cost.sum().sum() / project_size
    return df_contingency_cost, contingency_cost_per_kW

def calculate_sales_tax_cost(df_bare_cost, other_eng, land_acq_cost, project_size,sales_tax):

    material_cost = df_bare_cost['Material Cost'].sum()+(land_acq_cost*project_size)
    total_tax = material_cost*sales_tax
    tax_per_kilowatt = total_tax/(project_size)  
    return tax_per_kilowatt

def cost_table_aggregation(project_size,df_equipment_costs,df_structural_bos,df_electrical_bos,df_indirect_costs,df_final,df_owners_costs_summary):

    df_equipment_costs = df_equipment_costs.rename(columns = {'United States':'Total Cost ($)'})
    df_equipment_costs.loc['Total'] = df_equipment_costs.sum(axis=0)
    df_equipment_costs_total = pd.DataFrame(index=['Total Primary Equipment Cost'])
    df_equipment_costs_total['Total Cost ($)'] = df_equipment_costs.loc['Total','Total Cost ($)']
    df_equipment_costs = df_equipment_costs.drop(index='Total')
    df_equipment_costs = pd.concat([df_equipment_costs,df_equipment_costs_total],axis=0)

    df_indirect_costs = df_indirect_costs.rename(columns={'United States':'Total Cost ($)'})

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
    df_siteprep_aggregated['Total Cost ($)'] = df_structural_bos.loc['Site preparation','Material Cost']
    df_piping = pd.DataFrame(index=['Piping'])
    df_piping['Total Cost ($)'] = df_structural_bos.loc[['Hydrogen pipe (very small)',
                                                     'Hydrogen pipe (small)',
                                                     'Hydrogen pipe (medium)',
                                                     'Hydrogen pipe (large)',
                                                     'Air pipe (small)',
                                                     'Water pipe (medium)',
                                                     'Air duct',
                                                     'Coolant cold large',
                                                     'Coolant FCB medium',
                                                     'Coolant FCB small',
                                                     'Coolant FCB very small',
                                                     'Coolant warm large',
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
                                                                        #'Coolant FCB medium reducing tee connectors',
                                                                        'Coolant FCB small stub-in weld',
                                                                        'Hydrogen large reducing tee connectors',
                                                                        'Coolant FCB medium stub-in weld',
                                                                        #'Coolant FCB large reducing tee connectors',
                                                                        'Coolant FCB thermocouple',
                                                                        'Hydrogen flow meter',
                                                                        'FCB IR-UV camera',
                                                                        'Hydrogen sensors',
                                                                        'Ultrasonic gas leak detectors',
                                                                        'Coolant  radpadshutoff valve flange',
                                                                        'Coolant radpad small stub-in weld',
                                                                        #'Coolant radpad medium reducing tee connectors',
                                                                        'Coolant radpad shutoff valve',
                                                                        'Coolant radpad medium stub-in weld',
                                                                        #'Coolant radpad large reducing tee connectors',
                                                                        'Coolant radpad thermocouple',
                                                                        ],'Material Cost'].sum() 

    df_security_fencing = pd.DataFrame(index=['Security Fencing'])
    df_security_fencing['Total Cost ($)'] = df_structural_bos.loc['Security Fencing','Material Cost']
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

    df_transmission_interconnection = pd.DataFrame(index = ['Transmission and Interconnection'])
    df_transmission_interconnection['Total Cost ($)'] = df_final.loc['Transmission and Interconnection','United States']*project_size

    df_install_labor_equip = pd.DataFrame(index = ['Install Labor & Equipment'])
    df_install_labor_equip['Total Cost ($)']=df_final.loc['Install Labor & Equipment','United States']*project_size

    df_indirect_costs = pd.concat([df_install_labor_equip,df_indirect_costs],axis = 0)
    df_indirect_costs = df_indirect_costs.drop(index='Total')
    df_indirect_total = pd.DataFrame(index=['Total Indirect Cost'])
    df_indirect_total['Total Cost ($)'] = df_indirect_costs.loc[:,'Total Cost ($)'].sum()
    df_indirect_costs = pd.concat([df_indirect_costs,df_indirect_total],axis=0)

    df_equipment_costs['Total Cost ($/kW)'] = df_equipment_costs['Total Cost ($)']/project_size
    df_structural_bos_aggregated['Total Cost ($/kW)'] = df_structural_bos_aggregated['Total Cost ($)']/project_size
    df_electrical_bos_aggregated['Total Cost ($/kW)'] = df_electrical_bos_aggregated['Total Cost ($)']/project_size

    df_transmission_interconnection['Total Cost ($/kW)'] = df_transmission_interconnection['Total Cost ($)']/project_size
    df_indirect_costs['Total Cost ($/kW)'] = df_indirect_costs['Total Cost ($)']/project_size

    df_allcosts_aggregated = pd.concat([df_equipment_costs,df_structural_bos_aggregated,df_electrical_bos_aggregated,df_indirect_costs],axis=0)
    df_allcosts_installed_total = pd.DataFrame(index=['Total Installed Cost'])
    df_allcosts_installed_total['Total Cost ($)'] = df_allcosts_aggregated.loc['Total Primary Equipment Cost','Total Cost ($)'] + df_allcosts_aggregated.loc['Total Structural BOS Cost','Total Cost ($)']\
                                        + df_allcosts_aggregated.loc['Total Electrical BOS Cost','Total Cost ($)']\
                                        + df_allcosts_aggregated.loc['Total Indirect Cost','Total Cost ($)']
    df_allcosts_installed_total['Total Cost ($/kW)'] = df_allcosts_aggregated.loc['Total Primary Equipment Cost','Total Cost ($/kW)'] + df_allcosts_aggregated.loc['Total Structural BOS Cost','Total Cost ($/kW)']\
                                        + df_allcosts_aggregated.loc['Total Electrical BOS Cost','Total Cost ($/kW)']\
                                        + df_allcosts_aggregated.loc['Total Indirect Cost','Total Cost ($/kW)']
    
    df_owners_costs_summary = df_owners_costs_summary#.rename(columns = {'Cost ($)':'Total Cost ($)','Cost ($/kW)':'Total Cost ($/kW)'})

    df_total_overnight_cost = pd.DataFrame(index =['Total Overnight Cost'])
    df_total_overnight_cost['Total Cost ($)'] = float(df_allcosts_installed_total['Total Cost ($)']) + df_owners_costs_summary.loc['Total Owner\'s Cost','Total Cost ($)']
    df_total_overnight_cost['Total Cost ($/kW)'] = float(df_allcosts_installed_total['Total Cost ($/kW)']) + df_owners_costs_summary.loc['Total Owner\'s Cost','Total Cost ($/kW)']

    df_allcosts_aggregated = pd.concat([df_allcosts_aggregated,df_allcosts_installed_total,df_owners_costs_summary,df_total_overnight_cost],axis=0)

    return df_structural_bos_aggregated,df_electrical_bos_aggregated,df_allcosts_aggregated

def calculate_TPC(df_allcosts_aggregated):   
    TPC = (df_allcosts_aggregated.loc['Total Primary Equipment Cost','Total Cost ($)'] +
    df_allcosts_aggregated.loc['Total Structural BOS Cost','Total Cost ($)'] + 
    df_allcosts_aggregated.loc['Total Electrical BOS Cost','Total Cost ($)'] +
    df_allcosts_aggregated.loc['Install Labor & Equipment','Total Cost ($)'] +
    df_allcosts_aggregated.loc['EPC Costs','Total Cost ($)'] +
    df_allcosts_aggregated.loc['Contingency','Total Cost ($)'])
    print(TPC)
    return float(TPC)

def calculate_owners_cost(paths,TPC,df_inputs,df_plant_measurements,state,df_state,inflation,system_rating_kw_ac):
    #TPC = (calculate_TPC(cost_inputs))  # Ensure TPC is a float
    inputs=pd.read_csv(paths['owner_cost_FOM_VOM'],index_col=0)
    preprod = (
        float(inputs.loc['6 Months All Labor', 'Amount']) +
        float(inputs.loc['1 Month Maintenance Materials', 'Amount']) +
        float(inputs.loc['1 Month Non-Fuel Consumables', 'Amount']) +
        float(inputs.loc['1 Month Waste Disposal', 'Amount']) +
            (float(inputs.loc['pre-production_fuel_cost_percent', 'Amount']) *
            1 * # 100% capacity factor
            float(inputs.loc['Fuel_cell_capacity', 'Amount']) *
            30 * # 1 month
            24 *  # hours per day
            float(inputs.loc['H2_cost', 'Amount']) * 0.1341 /  # $/kg to $/MMbtu
            float(inputs.loc['fc_efficiency_HHV', 'Amount']) /
            float(inputs.loc['H2_HHV', 'Amount'])
        ) +
        (TPC * float(inputs.loc['pre-production_percent', 'Amount']))  # 2%

    )
    dict_preprod_cost = {}

    dict_preprod_cost['6 Months All Labor'] = float(inputs.loc['6 Months All Labor', 'Amount'])
    dict_preprod_cost['1 Month Maintenance Materials'] = float(inputs.loc['1 Month Maintenance Materials', 'Amount'])
    dict_preprod_cost['1 Month Non-Fuel Consumables'] = float(inputs.loc['1 Month Non-Fuel Consumables', 'Amount'])
    dict_preprod_cost['1 Month Waste Disposal'] = float(inputs.loc['1 Month Waste Disposal', 'Amount'])
    dict_preprod_cost['25 % of 1 Months Fuel Cost at 100% CF'] = (float(inputs.loc['pre-production_fuel_cost_percent', 'Amount']) *
            1 * # 100% capacity factor
            float(inputs.loc['Fuel_cell_capacity', 'Amount']) *
            30 * # 1 month
            24 *  # hours per day
            float(inputs.loc['H2_cost', 'Amount']) * 0.1341 /  # $/kg to $/MMbtu
            float(inputs.loc['fc_efficiency_HHV', 'Amount']) /
            float(inputs.loc['H2_HHV', 'Amount'])
        )
    dict_preprod_cost['2% of TPC'] = (TPC * float(inputs.loc['pre-production_percent', 'Amount']))

    df_preproduction_costs = pd.DataFrame.from_dict(dict_preprod_cost,orient = 'index',columns = ['Total Cost ($)'])

    preproduction_costs_total = df_preproduction_costs.loc[:,'Total Cost ($)'].sum()

    dict_inventory_capital = {}

    dict_inventory_capital['60-day supply of consumables at 100% CF'] = float(inputs.loc['60-day supply of consumables at 100% CF', 'Amount'])
    dict_inventory_capital['0.5% of TPC (spare parts)'] = (TPC* float(inputs.loc['spare_parts_percent', 'Amount']))

    df_inventory_capital = pd.DataFrame.from_dict(dict_inventory_capital,orient = 'index',columns = ['Total Cost ($)'])
    inventory_capital_total = df_inventory_capital.loc[:,'Total Cost ($)'].sum()

    df_land_cost = pd.DataFrame(index=['Land Cost'])
    df_land_cost['Total Cost ($)'] = calculate_land_acq_cost(df_inputs, df_plant_measurements, system_rating_kw_ac)*system_rating_kw_ac
    df_land_cost['Total Cost ($/kW)'] = calculate_land_acq_cost(df_inputs, df_plant_measurements, system_rating_kw_ac)

    land_cost_total = df_land_cost['Total Cost ($)'].tolist()[0]

    df_financing_costs = pd.DataFrame(index = ['Financing Costs'])
    df_financing_costs['Total Cost ($)'] = (TPC * float(inputs.loc['financing_cost_percent', 'Amount']))
    df_financing_costs['Total Cost ($/kW)'] = (TPC * float(inputs.loc['financing_cost_percent', 'Amount']))/system_rating_kw_ac

    financing_cost_total = df_financing_costs['Total Cost ($)'].tolist()[0]

    dict_otherowners_costs = {}
    #dict_otherowners_costs['Financing Costs'] = (TPC * float(inputs.loc['financing_cost_percent', 'Amount']))
    #dict_otherowners_costs['Land Cost'] = calculate_land_acq_cost(df_inputs, df_plant_measurements, system_rating_kw_ac)*system_rating_kw_ac
    #dict_otherowners_costs['Permitting Cost'] = calculate_permitting_cost(state, df_state, df_inputs, system_rating_kw_ac, inflation)*system_rating_kw_ac
    dict_otherowners_costs['Other Owners Costs'] = (TPC * float(inputs.loc['other_owner_cost_percent', 'Amount']))# -dict_otherowners_costs['Permitting Cost']
 
    df_otherowners_costs = pd.DataFrame.from_dict(dict_otherowners_costs,orient = 'index',columns = ['Total Cost ($)'])
    otherowners_costs_total = df_otherowners_costs.loc[:,'Total Cost ($)'].sum()

    df_owners_costs = pd.concat([df_preproduction_costs,df_inventory_capital,df_land_cost,df_financing_costs,df_otherowners_costs],axis = 0)
    df_owners_costs['Total Cost ($/kW)'] = df_owners_costs['Total Cost ($)']/system_rating_kw_ac
    owners_cost_total = preproduction_costs_total + inventory_capital_total + land_cost_total + financing_cost_total+otherowners_costs_total
    owners_cost_kW= owners_cost_total / system_rating_kw_ac
    
    dict_owners_costs_summary = {}
    dict_owners_costs_summary['Preproduction costs'] = preproduction_costs_total
    dict_owners_costs_summary['Inventory capital'] = inventory_capital_total
    dict_owners_costs_summary['Land'] = land_cost_total
    dict_owners_costs_summary['Financing Costs'] = financing_cost_total
    dict_owners_costs_summary['Other Owner\'s Costs'] = otherowners_costs_total
    dict_owners_costs_summary['Total Owner\'s Cost'] = owners_cost_total
    df_owners_costs_summary = pd.DataFrame.from_dict(dict_owners_costs_summary,orient = 'index',columns = ['Total Cost ($)'])
    df_owners_costs_summary['Total Cost ($/kW)'] = df_owners_costs_summary['Total Cost ($)']/system_rating_kw_ac
                                                    
    return owners_cost_total, owners_cost_kW,df_owners_costs,df_owners_costs_summary

def calculate_FOM(paths,cost_inputs,project_size):
    TPC = float(calculate_TPC(cost_inputs))  # Ensure TPC is a float
    inputs=pd.read_csv(paths['owner_cost_FOM_VOM'],index_col=0)

    FOM = (
        float(inputs.loc['Annual Operating Labor', 'Amount']) +
         float(inputs.loc['Maintenance Labor', 'Amount']) + 
         float(inputs.loc['Administrative & Support Labor', 'Amount']) +
        (float(inputs.loc['Property Taxes and Insurance_percent', 'Amount']) * TPC)  
    )
    FOM_kW = FOM / project_size
    return FOM, FOM_kW

def calculate_VOM(paths,project_size):
    inputs=pd.read_csv(paths['owner_cost_FOM_VOM'],index_col=0)
    VOM = (
        float(inputs.loc['Maintenance Material', 'Amount']) +
         float(inputs.loc['Consumables', 'Amount']) + 
         float(inputs.loc['Waste Disposal', 'Amount']) 
    )
    VOM_kW = VOM / (project_size*8760*0.1) # for 10% capacity factor
    return VOM, VOM_kW