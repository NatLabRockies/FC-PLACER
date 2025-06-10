import numpy as np
import pandas as pd
import math
import pandas as pd
import labor_cost_functions as lcf
import helper

def compute_cable_sizing_and_costs(
    paths,
    equipment_ratings,
    layout_params,
    material_lv='Aluminum',
    temp_lv='90 deg C',
    material_mv='Copper',
    temp_mv='90 deg C',
    fuelcell_stack_VDC_min = 500,
    fuelcell_stack_VDC_max = 750,
    inverter_stack_VDC_max = 1500,
    inverter_AC_output_power_MVA = 2.98,
    efficiency_inverter_mvt_system = 0.976,
    inverter_max_current_ADC = 3700,
    mvt_VAC = 34500):

    def load_ampacity_table(path, material, temperature):
        df = pd.read_csv(path,index_col = None,header = 0)
        df = df.set_index('Size AWG or kcmil')
        material_temp = material + ' ' + temperature
        df = df.loc[:,material_temp]
        return df

    def load_cable_prices(path, material):
        df = pd.read_csv(path,index_col = None,header = 0)
        df = df.set_index('Size AWG or kcmil')
        df = df[[material+' OD [in]',material+' price']]
        df = df.dropna()
        return df
    
    def load_conduit_data(path):
        df = pd.read_csv(path,index_col = None,header = 0)
        return df.set_index('Trade Size')

    def select_cable_size(current, ampacity_table):
        for size in ampacity_table.index:
            if ampacity_table.loc[size] > current:
                return size, 1
        max_size = ampacity_table.index[-1]
        return max_size, math.ceil(current / ampacity_table[max_size])

    def compute_conductor_cost(prices, gauge, count):
        return count * prices.loc[gauge][1] 

    def select_conduit(conduit_data, prices, gauge, conductor_count):
        diameter = prices.loc[gauge][0]
        bundle_diameter = compute_bundle_diameter(diameter, conductor_count)
        for size in conduit_data.index:
            if conduit_data.loc[size]['Inside diameter [in]'] >= bundle_diameter:
                cost = helper.m_to_ft(conduit_data.loc[size]['Liquatite galvanized steel'])
                return {'trade_size': size, 'count': math.ceil(conductor_count / 3), 'cost_per_m': cost}
        return {'trade_size': 'Unknown', 'count': 0, 'cost_per_m': 0}

    def compute_bundle_diameter(diameter, count):
        if count == 1:
            return diameter
        elif count == 2:
            return 2 * diameter
        else:
            return (4/3 * math.sin(math.radians(60)) + 1) * diameter

    ampacity_lv = load_ampacity_table(paths['low_voltage'], material_lv, temp_lv)
    ampacity_mv = load_ampacity_table(paths['medium_voltage'], material_mv, temp_mv)
    prices_lv = load_cable_prices(paths['low_voltage_prices'], material_lv)
    prices_mv = load_cable_prices(paths['medium_voltage_prices'], material_mv)
    conduit_data = load_conduit_data(paths['grainger_conduit_sizes_prices'])


    fuelcell_stack_power_kW = equipment_ratings.loc[equipment_ratings['Equipment']=='Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]
    num_stacks_in_series = np.floor(inverter_stack_VDC_max/fuelcell_stack_VDC_max)
    voltage_system_DC = num_stacks_in_series*fuelcell_stack_VDC_min

    inverter_DC_input_power_MVA = inverter_AC_output_power_MVA/efficiency_inverter_mvt_system
    inverter_current_ADC= min(inverter_DC_input_power_MVA*1e6/voltage_system_DC,inverter_max_current_ADC)

    mvt_current_AAC = inverter_current_ADC*voltage_system_DC*efficiency_inverter_mvt_system/mvt_VAC # Need to check this against max AC current specs for mvt product pages
    current_ac_medium_cable_AAC = 2 * layout_params['fuelCellBuilding']['pod_grid'][1] * mvt_current_AAC
    current_ac_large_cable_AAC = math.ceil(layout_params['fuelCellBuilding']['pod_grid'][0] / 2) * current_ac_medium_cable_AAC
    max_num_stacks_per_inverter = np.floor(inverter_DC_input_power_MVA*1000/(fuelcell_stack_power_kW))
    stacks_per_inverter = layout_params['leftPod']['grid'][0]*layout_params['leftPod']['grid'][1]*layout_params['leftPod']['grid'][2]
    if stacks_per_inverter > max_num_stacks_per_inverter:
        print('WARNING: Number of stacks per inverter exceeds limit')

    current_dc_small_cable_ADC = num_stacks_in_series*fuelcell_stack_power_kW*1000/voltage_system_DC
    current_dc_medium_cable_ADC = stacks_per_inverter*fuelcell_stack_power_kW*1000/voltage_system_DC

    dc_gauge_small, dc_count_small = select_cable_size(current_dc_small_cable_ADC, ampacity_lv)
    dc_gauge_medium, dc_count_medium = select_cable_size(current_dc_medium_cable_ADC, ampacity_mv)
    ac_gauge_small, ac_count_small = select_cable_size(mvt_current_AAC, ampacity_mv)
    ac_gauge_medium, ac_count_medium = select_cable_size(current_ac_medium_cable_AAC, ampacity_mv)
    ac_gauge_large, ac_count_large = select_cable_size(current_ac_large_cable_AAC, ampacity_mv)

    cost_conductor_DC_small_per_meter = compute_conductor_cost(prices_lv, dc_gauge_small, dc_count_small),
    cost_conductor_DC_medium_per_meter = compute_conductor_cost(prices_lv, dc_gauge_medium, dc_count_medium)
    cost_conductor_AC_small_per_meter = compute_conductor_cost(prices_mv, ac_gauge_small, ac_count_small)
    cost_conductor_AC_medium_per_meter = compute_conductor_cost(prices_mv, ac_gauge_medium, ac_count_medium)
    cost_conductor_AC_large_per_meter = compute_conductor_cost(prices_mv, ac_gauge_large, ac_count_large)


    cable_gauge = {
            'DC Small': dc_gauge_small,
            'DC Medium': dc_gauge_medium,
            'AC Small': ac_gauge_small,
            'AC Medium': ac_gauge_medium,
            'AC Large': ac_gauge_large,
        }

    number_of_cables = {
            'DC Small': dc_count_small,
            'DC Medium': dc_count_medium,
            'AC Small': ac_count_small,
            'AC Medium': ac_count_medium,
            'AC Large': ac_count_large,
        }
    
    conduit_info = {
        'DC Small': select_conduit(conduit_data, prices_lv, dc_gauge_small, dc_count_small),
        'DC Medium': select_conduit(conduit_data, prices_lv, dc_gauge_medium, dc_count_medium)
    }
    conduit_trade_size = {k: v['trade_size'] for k, v in conduit_info.items()}
    number_of_conduit = {k: v['count'] for k, v in conduit_info.items()}
    cost_conduit_per_m = {k: v['cost_per_m'] for k, v in conduit_info.items()}

    cost_conductors_per_m = {
        'DC Small': cost_conductor_DC_small_per_meter,
        'DC Medium': cost_conductor_DC_medium_per_meter,
        'AC Small': cost_conductor_AC_small_per_meter,
        'AC Medium': cost_conductor_AC_medium_per_meter,
        'AC Large': cost_conductor_AC_large_per_meter,
        
    }
    

    return cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m


def get_electrical_bos(paths,df_structural_bos, df_utility, hist_cost_index, df_state, state, equipment_ratings, df_inputs, project_size, df_plant_measurements,plant_layout_params):

    size_factor = 1
    
    df_cond_wire,df_cable_design = calculate_conduit_wiring_costs(df_plant_measurements,plant_layout_params,project_size,equipment_ratings, df_utility, hist_cost_index, df_state, state, size_factor,paths)
    df_ground,df_ground_cable_design = calculate_grounding_cable_costs(paths, df_plant_measurements,plant_layout_params,project_size,equipment_ratings, df_utility, hist_cost_index, df_state, state, size_factor)
    df_junc = calculate_junction_box_costs(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, size_factor)
    df_inv_house = calculate_inverter_house_costs(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, project_size)
    df_onsite_trans = calculate_onsite_transmission_costs(df_inv_house, df_utility, df_state, state, hist_cost_index)
    df_pvcs = calculate_pv_combining_switchgear_costs(df_inputs, df_utility, df_state, state, hist_cost_index) # Do we need this for fuel cell systems?
    df_onsite_subs = calculate_onsite_transformer_substation_costs(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, size_factor)
    df_instr_control = calculate_instrumentation_and_control_cost(project_size)
    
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
    
    
    return electrical_bos, df_electrical_bos,df_cable_design,df_ground_cable_design


def calculate_conduit_wiring_costs(df_plant_measurements, plant_layout_params, project_size,equipment_ratings,df_utility, hist_cost_index, df_state, state, size_factor,paths):
        
    cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m = compute_cable_sizing_and_costs(paths,equipment_ratings,plant_layout_params)

    cabling_lengths = {}
    cabling_lengths['DC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (small) total length (m)','Value'].values.tolist()[0]
    cabling_lengths['DC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (medium) total length (m)','Value'].values.tolist()[0]
    cabling_lengths['AC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (small) total length (m)','Value'].values.tolist()[0] 
    cabling_lengths['AC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (medium) total length (m)','Value'].values.tolist()[0]
    cabling_lengths['AC Large'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (big) total length (m)','Value'].values.tolist()[0] + 8

    conduit_lengths = {}
    conduit_lengths['DC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (small) total length (m)','Value'].values.tolist()[0]
    conduit_lengths['DC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (medium) total length (m)','Value'].values.tolist()[0]

    df_cable_design = pd.DataFrame.from_dict([cable_gauge,number_of_cables,cost_conductors_per_m,cabling_lengths,conduit_trade_size,number_of_conduit,cost_conduit_per_m,conduit_lengths]).T.rename(columns = {0:'Cable gauge',1:'Number of cables',2:'Total cable cost ($/m)',3:'Total cable length (m)',4:'Conduit trade size (inch)',5:'Number of conduit runs',6:'Total conduit cost ($/m)',7:'Total conduit length (m)'})
    df_cable_design['Total cable cost ($)'] = df_cable_design['Total cable cost ($/m)']*df_cable_design['Total cable length (m)']
    df_cable_design['Total conduit cost ($)'] = df_cable_design['Total conduit cost ($/m)']*df_cable_design['Total conduit length (m)']

    ### TO DO!!!! Clean up formatting of the est of this function

    # Fuel cell building DC small cables
    df_FCB_cabling_dc_small = pd.DataFrame(index=['Fuel cell building DC cabling (small)'])
    df_FCB_cabling_dc_small['Job Quantity'] = cabling_lengths['DC Small'] # meters
    df_FCB_cabling_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC cabling (small)', 'Labor Hours']
    df_FCB_cabling_dc_small['Material Cost Per Unit'] = cost_conductors_per_m['DC Small']
    df_FCB_cabling_dc_small['Equipment Cost Per Unit'] =lcf.calculate_equipment_bare_cost('Fuel cell building DC cabling (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium cables
    df_FCB_cabling_dc_medium = pd.DataFrame(index=['Fuel cell building DC cabling (medium)'])
    df_FCB_cabling_dc_medium['Job Quantity'] = cabling_lengths['DC Medium'] # meters
    df_FCB_cabling_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC cabling (medium)', 'Labor Hours']
    df_FCB_cabling_dc_medium['Material Cost Per Unit'] = cost_conductors_per_m['DC Medium']
    df_FCB_cabling_dc_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC cabling (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC small cables
    df_FCB_cabling_ac_small = pd.DataFrame(index=['Fuel cell building AC cabling (small)'])
    df_FCB_cabling_ac_small['Job Quantity'] = cabling_lengths['AC Small'] # meters
    df_FCB_cabling_ac_small['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (small)', 'Labor Hours']
    df_FCB_cabling_ac_small['Material Cost Per Unit'] = cost_conductors_per_m['AC Small']
    df_FCB_cabling_ac_small['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC cabling (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC medium cables
    df_FCB_cabling_ac_medium = pd.DataFrame(index=['Fuel cell building AC cabling (medium)'])
    df_FCB_cabling_ac_medium['Job Quantity'] = cabling_lengths['AC Medium'] # meters
    df_FCB_cabling_ac_medium['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (medium)', 'Labor Hours']
    df_FCB_cabling_ac_medium['Material Cost Per Unit'] = cost_conductors_per_m['AC Medium']
    df_FCB_cabling_ac_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC cabling (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC large cables
    df_FCB_cabling_ac_large = pd.DataFrame(index=['Fuel cell building AC cabling (large)'])
    df_FCB_cabling_ac_large['Job Quantity'] = cabling_lengths['AC Large'] # meters
    df_FCB_cabling_ac_large['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (large)', 'Labor Hours']
    df_FCB_cabling_ac_large['Material Cost Per Unit'] = cost_conductors_per_m['AC Large']
    df_FCB_cabling_ac_large['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC cabling (large)', df_state, df_utility, state)*hist_cost_index

    # Bulk cabling between FCB and inverterpad and between inverterpad and substation. Weighted average cost
    df_AC_cabling_FCB_substation = pd.DataFrame(index=['FCB-substation bulk cabling'])
    df_AC_cabling_FCB_substation['Job Quantity'] = 8 # meters
    df_AC_cabling_FCB_substation['Labor Hours'] = df_utility.loc['FCB-substation bulk cabling', 'Labor Hours']
    df_AC_cabling_FCB_substation['Material Cost Per Unit'] = cost_conductors_per_m['AC Large']
    df_AC_cabling_FCB_substation['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('FCB-substation bulk cabling', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small conduit
    df_FCB_conduit_dc_small = pd.DataFrame(index=['Fuel cell building DC conduit (small)'])
    df_FCB_conduit_dc_small['Job Quantity'] = conduit_lengths['DC Small'] # meters
    df_FCB_conduit_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC conduit (small)', 'Labor Hours']
    df_FCB_conduit_dc_small['Material Cost Per Unit'] = cost_conduit_per_m['DC Small']
    df_FCB_conduit_dc_small['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC conduit (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small conduit
    df_FCB_conduit_dc_medium = pd.DataFrame(index=['Fuel cell building DC conduit (medium)'])
    df_FCB_conduit_dc_medium['Job Quantity'] = conduit_lengths['DC Medium'] # meters
    df_FCB_conduit_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC conduit (medium)', 'Labor Hours']
    df_FCB_conduit_dc_medium['Material Cost Per Unit'] = cost_conduit_per_m['DC Medium']
    df_FCB_conduit_dc_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC conduit (medium)', df_state, df_utility, state)*hist_cost_index

    df_cond_wire = pd.concat([df_FCB_cabling_dc_small,df_FCB_cabling_dc_medium,df_FCB_cabling_ac_small,df_FCB_cabling_ac_medium,df_FCB_cabling_ac_large,df_AC_cabling_FCB_substation,df_FCB_conduit_dc_small,df_FCB_conduit_dc_medium],axis=0)
    
    return df_cond_wire,df_cable_design

def calculate_grounding_cable_costs(paths,df_plant_measurements, plant_layout_params, project_size,equipment_ratings,df_utility, hist_cost_index, df_state, state, size_factor):
    #df_ground = df_cond_wire#['Job Quantity']

    # Use same code as cable size cost analysis primarily to get ground cable gauge; lengths are slightly different
    ground_cable_gauge,ground_number_of_cables,ground_conduit_trade_size,ground_number_of_conduit,ground_cost_conductors_per_m,ground_cost_conduit_per_m = compute_cable_sizing_and_costs(paths,equipment_ratings,plant_layout_params)

    #groundcable_cost__DC_small_per_meter,groundcable_cost_DC_medium_per_meter,groundcable_cost_AC_small_per_meter,groundcable_cost_AC_medium_per_meter,groundcable_cost_AC_large_per_meter,grounding_conduit_cost_DC_small_per_meter,grounding_conduit_cost_DC_medium_per_meter,df_cable_design

    ground_cabling_lengths = {}
    ground_cabling_lengths['DC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (small) total length (m)','Value'].values.tolist()[0]
    ground_cabling_lengths['DC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (medium) total length (m)','Value'].values.tolist()[0]
    ground_cabling_lengths['AC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (small) total length (m)','Value'].values.tolist()[0]
    ground_cabling_lengths['AC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (medium) total length (m)','Value'].values.tolist()[0]
    ground_cabling_lengths['AC Large'] = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (big) total length (m)','Value'].values.tolist()[0]

    ground_conduit_lengths = {}
    ground_conduit_lengths['DC Small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (small) total length (m)','Value'].values.tolist()[0]
    ground_conduit_lengths['DC Medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='DC cable (medium) total length (m)','Value'].values.tolist()[0] 

    df_ground_cable_design = pd.DataFrame.from_dict([ground_cable_gauge,ground_number_of_cables,ground_cost_conductors_per_m,ground_cabling_lengths,ground_conduit_trade_size,ground_number_of_conduit,ground_cost_conduit_per_m,ground_conduit_lengths]).T.rename(columns = {0:'Ground cable gauge',1:'Number of ground cables',2:'Total ground cable cost ($/m)',3:'Total ground cable length (m)',4:'Ground conduit trade size (inch)',5:'Number of ground conduit runs',6:'Total ground conduit cost ($/m)',7:'Total ground conduit length (m)'})
    df_ground_cable_design['Total cable cost ($)'] = df_ground_cable_design['Total ground cable cost ($/m)']*df_ground_cable_design['Total ground cable length (m)']
    df_ground_cable_design['Total conduit cost ($)'] = df_ground_cable_design['Total ground conduit cost ($/m)']*df_ground_cable_design['Total ground conduit length (m)']

    # Fuel cell building DC small cables
    df_FCB_grounding_dc_small = pd.DataFrame(index=['Fuel cell building DC grounding (small)'])
    df_FCB_grounding_dc_small['Job Quantity'] = ground_cabling_lengths['DC Small'] # meters
    df_FCB_grounding_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC grounding (small)', 'Labor Hours']
    df_FCB_grounding_dc_small['Material Cost Per Unit'] = ground_cost_conductors_per_m['DC Small']
    df_FCB_grounding_dc_small['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC grounding (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium cables
    df_FCB_grounding_dc_medium = pd.DataFrame(index=['Fuel cell building DC grounding (medium)'])
    df_FCB_grounding_dc_medium['Job Quantity'] = ground_cabling_lengths['DC Medium'] # meters
    df_FCB_grounding_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC cabling (medium)', 'Labor Hours']
    df_FCB_grounding_dc_medium['Material Cost Per Unit'] = ground_cost_conductors_per_m['DC Medium']
    df_FCB_grounding_dc_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC grounding (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC small cables
    df_FCB_grounding_ac_small = pd.DataFrame(index=['Fuel cell building AC grounding (small)'])
    df_FCB_grounding_ac_small['Job Quantity'] = ground_cabling_lengths['AC Small']  # meters
    df_FCB_grounding_ac_small['Labor Hours'] = df_utility.loc['Fuel cell building AC grounding (small)', 'Labor Hours']
    df_FCB_grounding_ac_small['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Small']
    df_FCB_grounding_ac_small['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC grounding (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC medium cables
    df_FCB_grounding_ac_medium = pd.DataFrame(index=['Fuel cell building AC grounding (medium)'])
    df_FCB_grounding_ac_medium['Job Quantity'] = ground_cabling_lengths['AC Medium'] # meters
    df_FCB_grounding_ac_medium['Labor Hours'] = df_utility.loc['Fuel cell building AC grounding (medium)', 'Labor Hours']
    df_FCB_grounding_ac_medium['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Medium']
    df_FCB_grounding_ac_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC grounding (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC large cables
    df_FCB_grounding_ac_large = pd.DataFrame(index=['Fuel cell building AC grounding (large)'])
    df_FCB_grounding_ac_large['Job Quantity'] = ground_cabling_lengths['AC Large']  # meters
    df_FCB_grounding_ac_large['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (large)', 'Labor Hours']
    df_FCB_grounding_ac_large['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Large']
    df_FCB_grounding_ac_large['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building AC grounding (large)', df_state, df_utility, state)*hist_cost_index

    # Bulk cabling between FCB and inverterpad and between inverterpad and substation. Weighted average cost
    df_AC_grounding_FCB_substation = pd.DataFrame(index=['FCB-substation bulk grounding'])
    df_AC_grounding_FCB_substation['Job Quantity'] = 8 # meters
    df_AC_grounding_FCB_substation['Labor Hours'] = df_utility.loc['FCB-substation bulk grounding', 'Labor Hours']
    df_AC_grounding_FCB_substation['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Large']
    df_AC_grounding_FCB_substation['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('FCB-substation bulk grounding', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small ground conduit
    df_FCB_grounding_conduit_dc_small = pd.DataFrame(index=['Fuel cell building DC grounding conduit (small)'])
    df_FCB_grounding_conduit_dc_small['Job Quantity'] = ground_conduit_lengths['DC Small'] # meters
    df_FCB_grounding_conduit_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC grounding conduit (small)', 'Labor Hours']
    df_FCB_grounding_conduit_dc_small['Material Cost Per Unit'] = ground_cost_conduit_per_m['DC Small']
    df_FCB_grounding_conduit_dc_small['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC grounding conduit (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium ground conduit
    df_FCB_grounding_conduit_dc_medium = pd.DataFrame(index=['Fuel cell building DC grounding conduit (medium)'])
    df_FCB_grounding_conduit_dc_medium['Job Quantity'] =ground_conduit_lengths['DC Medium'] # meters
    df_FCB_grounding_conduit_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC grounding conduit (medium)', 'Labor Hours']
    df_FCB_grounding_conduit_dc_medium['Material Cost Per Unit'] = ground_cost_conduit_per_m['DC Medium']
    df_FCB_grounding_conduit_dc_medium['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Fuel cell building DC grounding conduit (medium)', df_state, df_utility, state)*hist_cost_index

    #df_ground = pd.concat([df_FCB_grounding_dc_small,df_FCB_grounding_dc_medium,df_FCB_grounding_ac_small,df_FCB_grounding_ac_medium,df_FCB_grounding_ac_large,df_AC_grounding_FCB_substation],axis=0)
    df_ground = pd.concat([df_FCB_grounding_dc_small,df_FCB_grounding_dc_medium,df_FCB_grounding_conduit_dc_small,df_FCB_grounding_conduit_dc_medium],axis=0)

    return df_ground,df_ground_cable_design

def calculate_junction_box_costs(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, size_factor):
    df_junc = pd.DataFrame(index=['Junction/Combiner Boxes'])

    # inverter_1000 = df_inv_calc.loc[('Combiner Box','Combiner box #'),'720CP-US']/df_inv_calc.loc[('Combiner Box','Combiner box #'),'500CP-US 600V']-1
    # inverter_1500 = df_inv_calc.loc[('Combiner Box','Combiner box #'),'SC 2500']/df_inv_calc.loc[('Combiner Box','Combiner box #'),'500CP-US 600V']-1
    # if df_inputs.loc['System VDC',Value A] == 600.0:
    #     inverter_factor = 1
    # elif df_inputs.loc['System VDC','Value A'] == 1000.0:
    #     inverter_factor = 1+inverter_1000
    # else:
    #     inverter_factor = 1+inverter_1500

    num_stacks = equipment_ratings.loc[equipment_ratings['Equipment']=='Fuel cell stack','Number of units'].values.tolist()[0]
    
    # Need to make this calculation more intelligent
    df_junc['Job Quantity'] = num_stacks/12/12
    df_junc['Labor Hours'] = df_utility.loc['Junction/Combiner Boxes', 'Labor Hours']
    df_junc['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Junction/Combiner Boxes', df_state, df_utility, state)*hist_cost_index*size_factor
    df_junc['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Junction/Combiner Boxes', df_state, df_utility, state)*hist_cost_index
    
    return df_junc

def calculate_inverter_house_costs(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, project_size):
    df_inv_house = pd.DataFrame(index=['Inverter House'])
    # inverter_1000 = df_inv_calc.loc[('Inverter','Inverter #'),'720CP-US']/df_inv_calc.loc[('Inverter','Inverter #'),'500CP-US 600V']-1
    # inverter_1500 = df_inv_calc.loc[('Inverter','Inverter #'),'SC 2500']/df_inv_calc.loc[('Inverter','Inverter #'),'500CP-US 600V']-1
    # if df_inputs.loc['System VDC','Value A'] == 600.0:
    #     inverter_factor = 1
    # elif df_inputs.loc['System VDC','Value A'] == 1000.0:
    #     inverter_factor = 1+inverter_1000
    # else:
    #     inverter_factor = 1+inverter_1500
    
    # if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', 'Value A']:
    #     df_inv_house['Job Quantity'] = 1
    # else:
    #     #NEED RAN INPUT ON NUMBER
    #     df_inv_house['Job Quantity'] = project_size/1.1*inverter_factor

    num_inverters = equipment_ratings.loc[equipment_ratings['Equipment']=='Inverter/MVT','Number of units'].values.tolist()[0]
    # Need to check this calculation in the future
    df_inv_house['Job Quantity'] = num_inverters
    df_inv_house['Labor Hours'] = df_utility.loc['Inverter House', 'Labor Hours']
    df_inv_house['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Inverter House', df_state, df_utility, state)*hist_cost_index
    df_inv_house['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Inverter House', df_state, df_utility, state)*hist_cost_index
    
    return df_inv_house

def calculate_onsite_transmission_costs(df_inv_house, df_utility, df_state, state, hist_cost_index):
    df_onsite_trans = pd.DataFrame(index=['On-site Transmission'])
    df_onsite_trans['Job Quantity'] = df_inv_house.loc[df_inv_house.index[0],'Job Quantity']
    df_onsite_trans['Labor Hours'] = df_utility.loc['On-site Transmission', 'Labor Hours']
    df_onsite_trans['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('On-site Transmission', df_state, df_utility, state)*hist_cost_index
    df_onsite_trans['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('On-site Transmission', df_state, df_utility, state)*hist_cost_index
    
    return df_onsite_trans

def calculate_pv_combining_switchgear_costs(df_inputs, df_utility, df_state, state, hist_cost_index):
    df_pvcs=pd.DataFrame(index=['PV Combining Switchgear (PVCS)'])
    
    if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', 'Value A']:
        df_pvcs['Job Quantity'] = 0
    else:
        #NEED RAN INPUT ON NUMBER
        df_pvcs['Job Quantity'] = 1
    
    df_pvcs['Labor Hours'] = df_utility.loc['PV Combining Switchgear (PVCS)', 'Labor Hours']
    df_pvcs['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('PV Combining Switchgear (PVCS)', df_state, df_utility, state)*hist_cost_index
    df_pvcs['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('PV Combining Switchgear (PVCS)', df_state, df_utility, state)*hist_cost_index
    
    return df_pvcs

def calculate_onsite_transformer_substation_costs(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, size_factor):
    df_onsite_subs =pd.DataFrame(index=['On-site transformer & Substation'])
    #NEED RAN INPUT ON NUMBER
    # if df_inputs.loc['System VDC', 'Value A']==1500:
    #     if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', 'Value A']:
    #         df_onsite_subs['Job Quantity'] = 0.3*0 + 0.7*0.75
    #     else:
    #         df_onsite_subs['Job Quantity'] = 0.3*(df_inv_calc.loc[('Inverter','Inverter #'),'SC 2500']/df_inv_calc.loc[('Inverter','Inverter #'),'720CP-US']) + 0.7*1
    # else:
    #     if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', 'Value A']:
    #         df_onsite_subs['Job Quantity'] = 0.3*1 + 0.7*0.75
    #     else:
    df_onsite_subs['Job Quantity'] = 0.3*1 + 0.7*1
            
    df_onsite_subs['Labor Hours'] = df_utility.loc['On-site transformer & Substation', 'Labor Hours']
    #NEED RAN INPUT ON NUMBER
#     substation_cost_factor = stat.mean([df_inputs.loc['Substation Cost', 'Value A'], df_inputs.loc['Substation Cost', B], df_inputs.loc['Substation Cost', C]])
    substation_cost_factor = df_inputs.loc['Substation Cost', 'Value D']

    df_onsite_subs['Material Cost Per Unit'] = 42.49*project_size
    # df_onsite_subs['Material Cost Per Unit'] = ((1240674.0-247620.0)/19.0+2540000.0/27.0)/2.0*project_size/1000*size_factor*hist_cost_index* \
    #                                     substation_cost_factor* \
    #                                     float(df_state.loc[state, ('Location Factor', 'Material')])/100
    
    df_onsite_subs['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('On-site transformer & Substation', df_state, df_utility, state)*hist_cost_index
    
    return df_onsite_subs

def calculate_site_prep_transmission_costs(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, poi, df_trans):
    df_site_prep_trans =pd.DataFrame(index=['Site Preparation (Clearing and Grubbing) Transmission'])
    trans_min = df_trans.index[0]
    trans_max = df_trans.index[1]
    if poi<trans_min:
        transmission_len = df_trans.loc[trans_min,'Mile']
    elif poi>trans_max:
        transmission_len = df_trans.loc[trans_max,'Mile']
    else:
        transmission_len = (poi-trans_min)*(df_trans.loc[trans_max,'Mile']-df_trans.loc[trans_min,'Mile'])/(trans_max-trans_min)+df_trans.loc[trans_min,'Mile']
    
#     transmission_line_factor = stat.mean([df_inputs.loc['Transmission line distance (mode=0.5 mile)', 'Value A'], df_inputs.loc['Transmission line distance (mode=0.5 mile)', B], df_inputs.loc['Transmission line distance (mode=0.5 mile)', C]])
    transmission_line_factor = df_inputs.loc['Transmission line distance (mode=0.5 mile)', 'Value D']
    
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_site_prep_trans['Job Quantity']=68.33*4/5*transmission_len/5*transmission_line_factor                                        
    else:
        df_site_prep_trans['Job Quantity']=0*transmission_len/5
        
    df_site_prep_trans['Labor Hours'] = df_utility.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Hours']
    df_site_prep_trans['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Site Preparation (Clearing and Grubbing) Transmission', df_state, df_utility, state)*hist_cost_index
    df_site_prep_trans['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Site Preparation (Clearing and Grubbing) Transmission', df_state, df_utility, state)*hist_cost_index
    
    # print("transmission length", transmission_len)
    
    return df_site_prep_trans, transmission_len, transmission_line_factor

def calculate_tower_foundation_installation_costs(transmission_len, df_inputs, transmission_line_factor):
    df_tower_found =pd.DataFrame(index=['Tower: Foundation Installation'])
    
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_found['Job Quantity']=60*8*transmission_len/5*transmission_line_factor
    else:
        df_tower_found['Job Quantity']=0*transmission_len/5
    
    df_tower_found['Labor Hours'] = float('nan')
    df_tower_found['Material Cost Per Unit'] = float('nan')
    df_tower_found['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_found

def calculate_tower_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_tower_struct =pd.DataFrame(index=['Tower: Structure Costs'])
    
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_struct['Job Quantity']=4*10*transmission_len/5*transmission_line_factor
    else:
        df_tower_struct['Job Quantity']=0*transmission_len/5
    
    df_tower_struct['Labor Hours'] = df_utility.loc['Tower: Structure Costs', 'Labor Hours']
    df_tower_struct['Material Cost Per Unit'] = float('nan')
    df_tower_struct['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_struct

def calculate_tower_top_assembly_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_tower_top =pd.DataFrame(index=['Tower: Top Assembly'])
      
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_top['Job Quantity']=200*8*transmission_len/5*transmission_line_factor
    else:
        df_tower_top['Job Quantity']=0*transmission_len/5
    
    df_tower_top['Labor Hours'] = df_utility.loc['Tower: Top Assembly', 'Labor Hours']
    df_tower_top['Material Cost Per Unit'] = float('nan')
    df_tower_top['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_top

def calculate_conductor_cable_transmission_costs(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_cond_trans =pd.DataFrame(index=['Conductor and Cable Transmission'])
  
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_cond_trans['Job Quantity']=4*5280*transmission_len/5*0.5*transmission_line_factor
    else:
        df_cond_trans['Job Quantity']=0*transmission_len/5
    
    df_cond_trans['Labor Hours'] = df_utility.loc['Conductor and Cable Transmission', 'Labor Hours']
    df_cond_trans['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Conductor and Cable Transmission', df_state, df_utility, state)*hist_cost_index
    df_cond_trans['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Conductor and Cable Transmission', df_state, df_utility, state)*hist_cost_index
    
    return df_cond_trans

def calculate_misc_assembly_transmission_costs(df_utility):
    df_misc_trans =pd.DataFrame(index=['Misc. Assembly Units Transmission'])
    
    df_misc_trans['Job Quantity']=float(df_utility.loc['Misc. Assembly Units Transmission', 'Job Quantity'])
    df_misc_trans['Labor Hours'] = float('nan')
    df_misc_trans['Material Cost Per Unit'] = float('nan')
    df_misc_trans['Equipment Cost Per Unit'] = float('nan')
    
    return df_misc_trans

def calculate_site_prep_distribution_costs(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_site_prep_dist =pd.DataFrame(index=['Site Preparation (Clearing and Grubbing) Distribution'])

    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_site_prep_dist['Job Quantity']=68.33*1/5*transmission_len/5*transmission_line_factor
    else:
        df_site_prep_dist['Job Quantity']=0*transmission_len/5
    
    df_site_prep_dist['Labor Hours'] = df_utility.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Hours']
    df_site_prep_dist['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Site Preparation (Clearing and Grubbing) Distribution', df_state, df_utility, state)*hist_cost_index
    df_site_prep_dist['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Site Preparation (Clearing and Grubbing) Distribution', df_state, df_utility, state)*hist_cost_index
    
    return df_site_prep_dist

def calculate_wood_pole_foundation_installation_costs(df_tower_found, transmission_len):
    df_wood_found =pd.DataFrame(index=['Wood Pole: Foundation Installation'])
    
    df_wood_found['Job Quantity']=df_tower_found.loc[df_tower_found.index[0], 'Job Quantity']*(1/5)*transmission_len/5
    df_wood_found['Labor Hours'] = float('nan')
    df_wood_found['Material Cost Per Unit'] = float('nan')
    df_wood_found['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_found

def calculate_wood_pole_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_wood_struct =pd.DataFrame(index=['Wood Pole: Structure Costs'])

    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_wood_struct['Job Quantity']=1*10*transmission_len/5*transmission_line_factor
    else:
        df_wood_struct['Job Quantity']=0*transmission_len/5
    
    df_wood_struct['Labor Hours'] = df_utility.loc['Wood Pole: Structure Costs', 'Labor Hours']
    df_wood_struct['Material Cost Per Unit'] = float('nan')
    df_wood_struct['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_struct

def calculate_wood_pole_top_assembly_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_wood_top =pd.DataFrame(index=['Wood Pole: Top Assembly'])
  
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_wood_top['Job Quantity']=8*100*transmission_len/5*transmission_line_factor
    else:
        df_wood_top['Job Quantity']=0*transmission_len/5
    
    df_wood_top['Labor Hours'] = df_utility.loc['Wood Pole: Top Assembly', 'Labor Hours']
    df_wood_top['Material Cost Per Unit'] = float('nan')
    df_wood_top['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_top

def calculate_conductor_cable_distribution_costs(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_cond_dist =pd.DataFrame(index=['Conductor and Cable Distribution'])
  
    if df_inputs.loc['Transmission?', 'Value A']:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_cond_dist['Job Quantity']=1*5280*transmission_len/5*transmission_line_factor
    else:
        df_cond_dist['Job Quantity']=0*transmission_len/5
    
    df_cond_dist['Labor Hours'] = df_utility.loc['Conductor and Cable Distribution', 'Labor Hours']
    df_cond_dist['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Conductor and Cable Distribution', df_state, df_utility, state)*hist_cost_index
    df_cond_dist['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Conductor and Cable Distribution', df_state, df_utility, state)*hist_cost_index
    
    return df_cond_dist

def calculate_misc_assembly_dist_costs(df_utility):
    df_misc_dist =pd.DataFrame(index=['Misc. Assembly Units Distribution'])
    
    df_misc_dist['Job Quantity']=float(df_utility.loc['Misc. Assembly Units Distribution', 'Job Quantity'])
    df_misc_dist['Labor Hours'] = float('nan')
    df_misc_dist['Material Cost Per Unit'] = float('nan')
    df_misc_dist['Equipment Cost Per Unit'] = float('nan')
    
    return df_misc_dist

def calculate_interconnection_fee_costs(df_inputs, df_utility, df_state, state, other_inflation, project_size,poi):

    df_intercon_fee = pd.DataFrame(index=['Interconnection Fee Per MW'])
    df_intercon_fee['Job Quantity'] = 0#float(df_utility.loc['Interconnection Fee Per MW','Job Quantity'])
    df_intercon_fee['Labor Hours'] = 0#float(df_utility.loc['Interconnection Fee Per MW','Labor Hours'])
    
    # intercon_cost_factor = stat.mean([df_inputs.loc['Interconnection Fee Factor', A], df_inputs.loc['Interconnection Fee Factor', B], df_inputs.loc['Interconnection Fee Factor', C]])
    intercon_cost_factor = df_inputs.loc['Interconnection Fee Factor', 'Value D']
    
    df_intercon_fee['Material Cost Per Unit'] = 0#calculate_material_bare_cost('Interconnection Fee Per MW', df_state, df_utility, state)*other_inflation*poi*df_inputs.loc['Interconnection Fee Factor', D] \
                                            #*stat.mean([float(df_inputs.loc['Interconnection Fee Factor', A]), float(df_inputs.loc['Interconnection Fee Factor', B]), float(df_inputs.loc['Interconnection Fee Factor', C])])
    
    df_intercon_fee['Equipment Cost Per Unit'] = 0#calculate_equipment_bare_cost('Interconnection Fee Per MW', df_state, df_utility, state)*other_inflation
    return df_intercon_fee

def calculate_instrumentation_and_control_cost(project_size):
    instr_control_cost_per_kw = 20.3
    instr_control_total_cost = instr_control_cost_per_kw*project_size
    df_instr_control = lcf.create_cost_entry_df('Instrumentation and Control',1,0,instr_control_total_cost,0)

    return df_instr_control