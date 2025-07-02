# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
import math
import labor_cost_functions as lcf
import helper 
from scipy.optimize import fsolve

def calculate_fuelcellbuilding_costs(df_plant_measurements, equipment_ratings, df_utility):
    # Calculate area in square feet
    fuelcellbuilding_area_sqm = df_plant_measurements.loc[df_plant_measurements['Property'] == 'Fuel cell building area (m2)', 'Value'].values[0]
    fuelcellbuilding_area_sqft = helper.sqm_to_sqft(fuelcellbuilding_area_sqm)

    # Number of stack racks
    n_racks = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack', 'Number of units'].values[0]

    # Load cost template CSV (should already be loaded once globally ideally

    df_fuelcellbuilding_foundstruc = lcf.create_cost_entry_df(
        'Fuel cell building foundation and structure',
        job_quantity=fuelcellbuilding_area_sqft,
        labor_hours=df_utility.loc['Fuel cell building foundation and structure', 'Labor Hours'],
        material_cost=df_utility.loc['Fuel cell building foundation and structure', 'Material Bare Cost'],
        equipment_cost=df_utility.loc['Fuel cell building foundation and structure', 'Equipment Bare Cost']
    )

    df_fuelcellbuilding_racks = lcf.create_cost_entry_df(
        'Fuel cell building stack racks',
        job_quantity=n_racks,
        labor_hours=df_utility.loc['Fuel cell building stack racks', 'Labor Hours'],
        material_cost=df_utility.loc['Fuel cell building stack racks', 'Material Bare Cost'],
        equipment_cost=df_utility.loc['Fuel cell building stack racks', 'Equipment Bare Cost']
    )

    df_h2_storage_tank = lcf.create_cost_entry_df(
        'Forklift H2 storage tank',
        job_quantity=df_utility.loc['Forklift H2 storage tank', 'Job Quantity'],
        labor_hours=df_utility.loc['Forklift H2 storage tank', 'Labor Hours'],
        material_cost=df_utility.loc['Forklift H2 storage tank', 'Material Bare Cost'],
        equipment_cost=df_utility.loc['Forklift H2 storage tank', 'Equipment Bare Cost']
    )

    df_forklift = lcf.create_cost_entry_df(
        'Forklift',
        job_quantity=df_utility.loc['Forklift', 'Job Quantity'],
        labor_hours=df_utility.loc['Forklift', 'Labor Hours'],
        material_cost=df_utility.loc['Forklift', 'Material Bare Cost'],
        equipment_cost=df_utility.loc['Forklift', 'Equipment Bare Cost']
    )

    df_fuelcellbuilding = pd.concat([
        df_fuelcellbuilding_foundstruc,
        df_fuelcellbuilding_racks,
        df_h2_storage_tank,
        df_forklift
    ], axis=0)

    return df_fuelcellbuilding


def calculate_foundation_inverter_cooling(df_utility, df_plant_measurements, df_state, hist_cost_index, state):
    cooling_pad_area_sqft = helper.sqm_to_sqft(df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad area (m2)','Value'].values.tolist()[0])
    df_fou_inv = pd.DataFrame(index=['Foundation for inverters and coolers'])
    df_fou_inv['Job Quantity'] = cooling_pad_area_sqft
    df_fou_inv['Labor Hours'] = df_utility.loc['Foundation for inverters and coolers','Labor Hours']
    df_fou_inv['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Foundation for inverters and coolers', df_state, df_utility, state)*hist_cost_index
    df_fou_inv['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Foundation for inverters and coolers', df_state, df_utility, state)*hist_cost_index
    
    return df_fou_inv
def calculate_trenches_costs(df_utility,df_plant_measurements, config, df_state, hist_cost_index, state):
    df_trenches = pd.DataFrame(index=['Trenches'])
    
    
    # Only AC cables are buried
    # AC cable trench length
    cable_trench_length_ft = (
        helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'AC cable (big) total length (m)', 'Value'].values[0]) +
        helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'AC cable (medium) total length (m)', 'Value'].values[0]) +
        helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'AC cable (small) total length (m)', 'Value'].values[0])
    )

    # TODO: Discuss: do we have to keep cooling pad and FCB separate for the trench or can we restructure this to have 
    # - h2 trenches (large and medium)
    # - cooling trenches for the full length of (large)
    # - cooling trenches for cooling pad (medium)
    # - cooling pipe trenches for FCB (medium)
    # New measurements file just has one length for large cooling pipes
    # also: do the medium cooling pipes and h2 pipes in the FCB have to be separate or could they share a trench?
    
    # Cooling pad pipe trench length
    cooling_pad_pipe_trench_length_ft = (
        helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'Cooling pad medium pipe total length (m)', 'Value'].values[0]) +
        2 * helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'Cooling pad large pipe length (one side) (m)', 'Value'].values[0]) +
        2 * helper.m_to_ft(config['general']['pad']['spacing_mm'] / 1000)
    )

    # FCB pipe trench length
    FCB_pipe_trench_length_ft = (
        helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'FCB medium hydrogen pipe total length (m)', 'Value'].values[0]) +
        2 * helper.m_to_ft(df_plant_measurements.loc[df_plant_measurements['Property'] == 'FCB large pipe length (one side) (m)', 'Value'].values[0])
    )
    # Hydrogen delivery pipe
    h2_delivery_pipe_trench_length_ft = helper.m_to_ft(
    df_plant_measurements.loc[
        df_plant_measurements['Property'] == 'Large pipe for hydrogen supply to system total length (m)', 'Value'
    ].values[0]
)
    # Probably need to add other trenches as well

    df_trenches['Job Quantity']=cable_trench_length_ft + cooling_pad_pipe_trench_length_ft + h2_delivery_pipe_trench_length_ft+ FCB_pipe_trench_length_ft
    df_trenches['Labor Hours'] = df_utility.loc['Trenches','Labor Hours']
    df_trenches['Material Cost Per Unit'] = lcf.calculate_material_bare_cost('Trenches', df_state, df_utility, state)*hist_cost_index
    df_trenches['Equipment Cost Per Unit'] = lcf.calculate_equipment_bare_cost('Trenches', df_state, df_utility, state)*hist_cost_index
    
    return df_trenches

def calculate_piping_cost(df_utility, paths, config, df_plant_measurements, plant_layout_params, df_state, hist_cost_index, state,stack_efficiency_LHV,pipe_schedules):

    # Hydrogen piping costs
    hydrogen_pipe_names = ['Hydrogen pipe (very small)','Hydrogen pipe (small)','Hydrogen pipe (medium)','Hydrogen pipe (large)']

    h2_intermediate_pressure_bar_mincost,hydrogen_pipe_dn,hydrogen_pipe_schedule,hydrogen_pipe_cost_per_meter = hydrogen_steel_pipeline_cost_analysis(pipe_schedules,config,df_plant_measurements,plant_layout_params,stack_efficiency_LHV)

    small_pipe_length_m = config['cooling']['pipe']['small']['small_pipe_length_m']

    hydrogen_pipe_lengths_by_size_m = {}
    #hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)'] = small_pipe_length_m*plant_layout_params['fuelCellBuilding']['podGrid'][0]*plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB very small hydrogen pipe total length (m)','Value'].values.tolist()[0] # new property in measurements file
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (small)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (medium)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (large)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0]  # has its own property in measurements file

    # Water extraction piping
    water_air_pipe_names = ['Water pipe (medium)','Air pipe (small)','Air duct']
   
    water_air_pipe_dn,water_air_pipe_schedule,water_air_pipe_cost_per_m = water_steel_pipeline_cost_analysis(paths)

    water_air_pipe_lengths_by_size_m = {}
    water_air_pipe_lengths_by_size_m['Air pipe (small)'] = hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)']
    # TODO: Yijin & Andy discuss update: -- can remove plant_layout_params from function once updated
    water_air_pipe_lengths_by_size_m['Air duct'] = (plant_layout_params['pipes']['fcb_smallpipe_length_onerun_m']+2)*plant_layout_params['fuelCellBuilding']['podGrid'][0]*plant_layout_params['fuelCellBuilding']['podGrid'][1]*3
    water_air_pipe_lengths_by_size_m['Water pipe (medium)'] = hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (medium)']


    # Coolant piping costs
    coolant_pipe_names = ['Coolant interpad-FCB large','Coolant FCB medium','Coolant FCB small','Coolant FCB very small','Coolant radpad-interpad-FCB large','Coolant radpad medium','Coolant radpad small']
    coolant_pipe_lengths = {}

    coolant_pipe_lengths['Coolant radpad-interpad-FCB large'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for coolant total length (m)','Value'].values.tolist()[0] # new property in measurements file
    coolant_pipe_lengths['Coolant FCB medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium coolant pipe total length (m)','Value'].values.tolist()[0]
    coolant_pipe_lengths['Coolant FCB small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small coolant pipe total length (m)','Value'].values.tolist()[0] # x 2 to account for both hot and cold
    # coolant_pipe_lengths['Coolant FCB very small'] = 2*small_pipe_length_m*plant_layout_params['fuelCellBuilding']['podGrid'][0]*plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2] # x 2 to account for both hot and cold
    coolant_pipe_lengths['Coolant FCB very small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB very small coolant pipe total length (m)','Value'].values.tolist()[0] # new property in measurements file
    coolant_pipe_lengths['Coolant interpad-FCB large'] = coolant_pipe_lengths['Coolant radpad-interpad-FCB large'] # TODO: not sure what this is?
    coolant_pipe_lengths['Coolant radpad medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad medium pipe total length (m)','Value'].values.tolist()[0]
    coolant_pipe_lengths['Coolant radpad small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad small pipe total length (m)','Value'].values.tolist()[0]

    coolant_pipe_dn,coolant_pipe_schedule,coolant_pipe_cost_per_m = coolant_steel_pipeline_cost_analysis(pipe_schedules,config,plant_layout_params,df_plant_measurements,coolant_pipe_names,stack_efficiency_LHV)

    # Aggregate all pipe types
    pipe_dn = hydrogen_pipe_dn.copy()
    pipe_dn.update(water_air_pipe_dn)
    pipe_dn.update(coolant_pipe_dn)

    pipe_schedule = hydrogen_pipe_schedule.copy()
    pipe_schedule.update(water_air_pipe_schedule)
    pipe_schedule.update(coolant_pipe_schedule)

    pipe_cost_per_m = hydrogen_pipe_cost_per_meter.copy()
    pipe_cost_per_m.update(water_air_pipe_cost_per_m)
    pipe_cost_per_m.update(coolant_pipe_cost_per_m)

    pipe_lengths_m = hydrogen_pipe_lengths_by_size_m.copy()
    pipe_lengths_m.update(water_air_pipe_lengths_by_size_m)
    pipe_lengths_m.update(coolant_pipe_lengths)

    pipe_names = hydrogen_pipe_names + water_air_pipe_names + coolant_pipe_names

    pipe_labor_hours = pd.read_csv(paths['pipe_labor_hours'],index_col=1)
    pipe_labor_hours_material_additives = pd.read_csv(paths['pipe_labor_hours_material_additives'],index_col=1)
    bos_quantities_FCB = pd.read_csv(paths['bos_quantities_FCB'],index_col=0)
    bos_quantities_coolingpad = pd.read_csv(paths['bos_quantities_coolingpad'],index_col=0)

    pipe_labor_hours_per_m = {}
    df_piping = lcf.create_cost_entry_df([],[],[],[],[])
    for pipe_name in pipe_names:
        bos_quantities_FCB_pipe = bos_quantities_FCB.loc[bos_quantities_FCB['Cost category']==pipe_name]
        bos_quantities_coolingpad_pipe = bos_quantities_coolingpad.loc[bos_quantities_coolingpad['Cost category']==pipe_name]
        pipe_labor_hours_per_m[pipe_name] = lcf.calculate_pipe_labor_cost(plant_layout_params,config,\
            pipe_labor_hours,pipe_labor_hours_material_additives,bos_quantities_FCB_pipe,bos_quantities_coolingpad_pipe,pipe_dn[pipe_name],pipe_lengths_m[pipe_name])
        pipe_df_pipe = lcf.create_cost_entry_df(pipe_name,pipe_lengths_m[pipe_name],pipe_labor_hours_per_m[pipe_name],pipe_cost_per_m[pipe_name],lcf.calculate_equipment_bare_cost(pipe_name, df_state, df_utility, state)*hist_cost_index)
        df_piping = pd.concat([df_piping,pipe_df_pipe])
    
    return df_piping,pipe_dn,pipe_schedule,pipe_lengths_m,pipe_cost_per_m

def get_structural_bos(
    df_utility,
    project_size,
    paths,
    df_state,
    state,
    hist_cost_index,
    df_plant_measurements,
    equipment_ratings,
    plant_layout_params,
    config,
    stack_efficiency_LHV,
    pipe_schedules,
):
    # Structural elements:
    # - Fuel cell building, foundation, racks, and piping
    # - Inverter foundations
    # - Trenches for inverter cables
    # - Foundation and piping for cooling pad
    # - Pipes and cables between buildings

    df_fuelcellbuilding = calculate_fuelcellbuilding_costs(
        df_plant_measurements, equipment_ratings, df_utility
    )

    df_fou_inv_cooling = calculate_foundation_inverter_cooling(
        df_utility, df_plant_measurements,
        df_state, hist_cost_index, state
    )

    df_trenches = calculate_trenches_costs(
        df_utility, df_plant_measurements,
        config, df_state, hist_cost_index, state
    )

    df_piping, pipe_DN, pipe_schedule, pipe_lengths_m, pipe_costs_per_m = calculate_piping_cost(
        df_utility, paths, config, df_plant_measurements, plant_layout_params, 
        df_state, hist_cost_index, state, stack_efficiency_LHV,pipe_schedules
    )

    df_pipe_design = pd.DataFrame.from_dict([
        pipe_DN, pipe_schedule, pipe_costs_per_m, pipe_lengths_m
    ]).T.rename(columns={
        0: 'Pipe DN',
        1: 'Pipe schedule',
        2: 'Pipe cost ($/m)',
        3: 'Total pipe length (m)'
    })
    df_pipe_design['Total pipe cost ($)'] = (
        df_pipe_design['Pipe cost ($/m)'] * df_pipe_design['Total pipe length (m)']
    )

    df_valves_fittings_instr, vfi_pipe_size_dict = lcf.calculate_valves_fittings_instr_cost(
        paths, plant_layout_params,
        config, pipe_DN
    )

    df_vfi_foroutput = df_valves_fittings_instr.rename(columns={
        'Job Quantity': 'Number of units'
    }).drop(columns=['Labor Hours', 'Equipment Cost Per Unit'])
    df_vfi_foroutput['Total cost ($)'] = (
        df_vfi_foroutput['Number of units'] * df_vfi_foroutput['Material Cost Per Unit']
    )

    # Map pipe DN for each VFI category
    vfi_pipe_dn_dict = {
        vfi_category: df_pipe_design.loc[pipe_size, 'Pipe DN']
        for vfi_category, pipe_size in vfi_pipe_size_dict.items()
    }
    df_vfi_pipe_dn = pd.DataFrame.from_dict([vfi_pipe_dn_dict]).T.rename(columns={0: 'Pipe DN'})
    df_vfi_foroutput = pd.concat([df_vfi_foroutput, df_vfi_pipe_dn], axis=1)

    # Additional structural components
    df_pre_sur = lcf.calculate_preconstruction_survey_costs(
        df_utility, df_state, df_plant_measurements,
        state, hist_cost_index
    )
    df_sec_fen = lcf.calculate_security_fencing_costs(
        df_utility, df_pre_sur, df_state, hist_cost_index, state
    )
    df_om_build = lcf.calculate_om_building_costs(project_size )
    df_site_prep = lcf.calculate_site_prep_NETL_cost(project_size)

    # Combine all structural components
    df_list = [
        df_fuelcellbuilding,
        df_fou_inv_cooling,
        df_trenches,
        df_piping,
        df_valves_fittings_instr,
        # df_pre_sur,
        # df_acc_roa,
        df_sec_fen,
        # df_tem_off,
        # df_sto_box,
        df_om_build,
        df_site_prep
    ]
    df_structural_bos = pd.concat(df_list, sort=False)

    df_structural_bos['Material Cost'] = (
        df_structural_bos['Material Cost Per Unit'] * df_structural_bos['Job Quantity']
    )
    df_structural_bos['Equipment Cost'] = (
        df_structural_bos['Equipment Cost Per Unit'] * df_structural_bos['Job Quantity']
    )

    structural_bos = df_structural_bos['Material Cost'].sum() / project_size

    return structural_bos, df_structural_bos, df_pipe_design, df_vfi_foroutput

# TODO: this doesn't seem to be used
def cable_size_cost_analysis(paths,equipment_ratings, plant_layout_params):

    # Cable ampacity
    cable_info_dir = 'input_data/'

    cable_ampacities_lv = pd.read_csv(paths['low_voltage'],index_col = None,header = 0)
    cable_ampacities_lv = cable_ampacities_lv.set_index('Size AWG or kcmil')

    cable_ampacities_mv = pd.read_csv(paths['medium_voltage'],index_col = None,header = 0)
    cable_ampacities_mv = cable_ampacities_mv.set_index('Size AWG or kcmil')

    material_LV = 'Aluminum'
    temp_LV = '90 deg C'
    material_temp_LV = material_LV + ' ' + temp_LV
    material_MV = 'Copper'
    temp_MV = '90 deg C'
    material_temp_MV = material_MV + ' ' + temp_MV
    ampacity_amps_lv = cable_ampacities_lv.loc[:,material_temp_LV]
    ampacity_amps_mv = cable_ampacities_mv.loc[:,material_temp_MV]

    # Aluminum https://www.wireandcableyourway.com/solar-pv-wire
    # Copper https://www.wireandcableyourway.com/solar-photovoltaic-pv-wire
    cable_costs_lowvoltage = pd.read_csv(paths['low_voltage_prices'],index_col = None,header = 0)
    cable_costs_lowvoltage = cable_costs_lowvoltage.set_index('Size AWG or kcmil')
    cable_costs_lowvoltage = cable_costs_lowvoltage[[material_LV+' OD [in]',material_LV+' price']]
    cable_costs_lowvoltage = cable_costs_lowvoltage.dropna()
    max_gauge_price_lowvoltage = cable_costs_lowvoltage.index.tolist()[-1]
    ampacity_max_gauge_price_lowvoltage = ampacity_amps_lv.loc[max_gauge_price_lowvoltage]


    # https://www.wireandcableyourway.com/type-mv-105-epr-pvc-power-cable-shielded-25-35kv-sold-by-the-foot
    cable_costs_medvoltage = pd.read_csv(paths['medium_voltage_prices'],index_col = None,header=0)
    cable_costs_medvoltage = cable_costs_medvoltage.set_index('Size AWG or kcmil')
    cable_costs_medvoltage = cable_costs_medvoltage[[material_MV+' OD [in]',material_MV+' price']]
    cable_costs_medvoltage = cable_costs_medvoltage.dropna()
    max_gauge_price_medvoltage = cable_costs_medvoltage.index.tolist()[-1]
    ampacity_max_gauge_price_medvoltage = ampacity_amps_mv.loc[max_gauge_price_medvoltage]

    # Determine fuel cell cable costing

    # Fuel cell stack and inverter voltages
    fuelcell_stack_power_kW = equipment_ratings.loc[equipment_ratings['Equipment']=='Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]
    fuelcell_stack_VDC_min = 500
    fuelcell_stack_VDC_max = 750 # Eventually should be an input
    inverter_stack_VDC_max = 1500 # Eventually should be an input
    inverter_AC_output_power_MVA = 2.98
    efficiency_inverter_mvt_system = 0.976
    inverter_max_current_ADC = 3700
    mvt_VAC = 34500

    num_stacks_in_series = np.floor(inverter_stack_VDC_max/fuelcell_stack_VDC_max)
    voltage_system_DC = num_stacks_in_series*fuelcell_stack_VDC_min

    inverter_DC_input_power_MVA = inverter_AC_output_power_MVA/efficiency_inverter_mvt_system
    inverter_current_ADC= min(inverter_DC_input_power_MVA*1000000/voltage_system_DC,inverter_max_current_ADC)

    mvt_current_AAC = inverter_current_ADC*voltage_system_DC*efficiency_inverter_mvt_system/mvt_VAC # Need to check this against max AC current specs for mvt product pages

    max_num_stacks_per_inverter = math.floor(inverter_DC_input_power_MVA*1000/(fuelcell_stack_power_kW))
    # stacks_per_inverter = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    stacks_per_inverter = plant_layout_params['fuelCellBuilding']['nStacks']/len(plant_layout_params['fuelCellBuilding']['invtrans'])

    if stacks_per_inverter > max_num_stacks_per_inverter:
        print('WARNING: Number of stacks per inverter exceeds limit')

    # Calculate current per small and medium DC cables
    current_dc_small_cable_ADC = num_stacks_in_series*fuelcell_stack_power_kW*1000/voltage_system_DC
    #current_dc_medium_cable_ADC = current_dc_small_cable_ADC*plant_layout_params['fuel']['podrack']['grid_per_pod'][1]*plant_layout_params['fuel']['podrack']['grid_per_pod'][2]
    current_dc_medium_cable_ADC = stacks_per_inverter*fuelcell_stack_power_kW*1000/voltage_system_DC #Seems to give same value but it might be a more accurate definition
    if current_dc_medium_cable_ADC > inverter_max_current_ADC:
        print('WARNING: total DC current exceeds inverter limit')

    # Find DC cable size that can support required current. Assume 1000 kcmil is largest cable size
    if current_dc_small_cable_ADC < ampacity_max_gauge_price_lowvoltage:
        
        num_conductors_dc_small = 1
        for gauge in ampacity_amps_lv.index.tolist():
            if ampacity_amps_lv.loc[gauge] > current_dc_small_cable_ADC:
                min_cable_gauge_small = gauge
                break
    else:
        min_cable_gauge_small = max_gauge_price_lowvoltage
        num_conductors_dc_small = math.ceil(current_dc_small_cable_ADC/ampacity_amps_lv.loc[min_cable_gauge_small])

    if current_dc_medium_cable_ADC < ampacity_max_gauge_price_lowvoltage:
        num_conductors_dc_medium = 1
        for gauge in ampacity_amps_lv.index.tolist():
            if ampacity_amps_lv.loc[gauge] > current_dc_small_cable_ADC:
                min_cable_gauge_medium = gauge
                break

    else:
        min_cable_gauge_medium = max_gauge_price_lowvoltage
        # BUG here:
        num_conductors_dc_medium = math.ceil(current_dc_medium_cable_ADC/ampacity_amps_lv.loc[min_cable_gauge_medium])

    # Cable gauge for reporting out
    cable_gauge = {}
    cable_gauge['DC Small'] = min_cable_gauge_small
    cable_gauge['DC Medium'] = min_cable_gauge_medium
    
    # Calculate total conductor cost per meter for small and medium DC cables
    cost_conductor_DC_small_per_meter = helper.m_to_ft(cable_costs_lowvoltage.loc[min_cable_gauge_small,material_LV+ ' price'])
    cost_conductor_DC_medium_per_meter = helper.m_to_ft(cable_costs_lowvoltage.loc[min_cable_gauge_medium,material_LV + ' price'])

    diameter_conductor_DC_small_in = cable_costs_lowvoltage.loc[min_cable_gauge_small,material_LV+ ' OD [in]']
    diameter_conductor_DC_medium_in = cable_costs_lowvoltage.loc[min_cable_gauge_medium,material_LV+ ' OD [in]']

    cost_allconductors_DC_small_per_meter = num_conductors_dc_small*cost_conductor_DC_small_per_meter
    cost_allconductors_DC_medium_per_meter = num_conductors_dc_medium*cost_conductor_DC_medium_per_meter

    # Calculate conduit diameter
    if num_conductors_dc_small == 1:
        diameter_conduit_small_min_in = diameter_conductor_DC_small_in
    elif num_conductors_dc_small == 2:
        diameter_conduit_small_min_in = 2*diameter_conductor_DC_small_in
    elif num_conductors_dc_small >= 3:
        diameter_conduit_small_min_in = (4/3*math.sin(60/180*math.pi)+1)*diameter_conductor_DC_small_in

    if num_conductors_dc_medium == 1:
        diameter_conduit_medium_min_in = diameter_conductor_DC_medium_in
    if num_conductors_dc_medium == 2:
        diameter_conduit_medium_min_in = 2*diameter_conductor_DC_medium_in
    if num_conductors_dc_medium >=3:
        diameter_conduit_medium_min_in = (4/3*math.sin(60/180*math.pi)+1)*diameter_conductor_DC_medium_in

    # Number of cables to report out
    number_of_cables = {}
    number_of_cables['DC Small'] = num_conductors_dc_small
    number_of_cables['DC Medium'] = num_conductors_dc_medium

    conduit_sizes_prices = pd.read_csv(paths['grainger_conduit_sizes_prices'],index_col = None,header = 0)
    conduit_sizes_prices = conduit_sizes_prices.set_index('Trade Size')
    for trade_size in conduit_sizes_prices.index.tolist():
        if conduit_sizes_prices.loc[trade_size,'Inside diameter [in]'] >= diameter_conduit_small_min_in:
            conduit_small_trade_size = trade_size
            conduit_small_cost_per_m = helper.m_to_ft(conduit_sizes_prices.loc[trade_size,'Liquatite galvanized steel'])
            break

    for trade_size in conduit_sizes_prices.index.tolist():
        if conduit_sizes_prices.loc[trade_size,'Inside diameter [in]'] >= diameter_conduit_medium_min_in:
            conduit_medium_trade_size = trade_size
            conduit_medium_cost_per_m = helper.m_to_ft(conduit_sizes_prices.loc[trade_size,'Liquatite galvanized steel'])
            break

    num_conduit_dc_small = math.ceil(num_conductors_dc_small/3)
    num_conduit_dc_medium = math.ceil(num_conductors_dc_medium/3)

    conduit_trade_size = {}
    conduit_trade_size['DC Small'] = conduit_small_trade_size
    conduit_trade_size['DC Medium'] = conduit_medium_trade_size

    # Number of conduit to report out
    number_of_conduit = {}
    number_of_conduit['DC Small'] = num_conduit_dc_small
    number_of_conduit['DC Medium'] = num_conduit_dc_medium

    cost_conduit_allconductors_dc_small_per_m = num_conduit_dc_small*conduit_small_cost_per_m
    cost_conduit_allconductors_dc_medium_per_m = num_conduit_dc_medium*conduit_medium_cost_per_m

    #Cost conductors to report out
    cost_conductors_per_m = {}
    cost_conductors_per_m['DC Small'] = cost_allconductors_DC_small_per_meter
    cost_conductors_per_m['DC Medium'] = cost_allconductors_DC_medium_per_meter

    cost_conduit_per_m = {}
    cost_conduit_per_m['DC Small'] = conduit_small_cost_per_m
    cost_conduit_per_m['DC Medium'] = conduit_medium_cost_per_m

    # Calculate medium and large AC cable current
    current_ac_medium_cable_AAC = 2*plant_layout_params['fuelCellBuilding']['podGrid'][1] * mvt_current_AAC
    current_ac_large_cable_AAC = math.ceil(plant_layout_params['fuelCellBuilding']['podGrid'][0]/2)*current_ac_medium_cable_AAC

    # Find AC cable size that can support required current
    if mvt_current_AAC < ampacity_max_gauge_price_medvoltage:
        num_conductors_ac_small = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > mvt_current_AAC:
                min_cable_gauge_ac_small = gauge
                break
    else:
        min_cable_gauge_ac_small = max_gauge_price_medvoltage
        num_conductors_ac_small = math.ceil(mvt_current_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_small])

    if current_ac_medium_cable_AAC < ampacity_max_gauge_price_medvoltage:
        num_conductors_ac_med = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > current_ac_medium_cable_AAC:
                min_cable_gauge_ac_med = gauge
                break
    else:
        min_cable_gauge_ac_med = max_gauge_price_medvoltage
        num_conductors_ac_med = math.ceil(current_ac_medium_cable_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_med])

    if current_ac_large_cable_AAC < ampacity_max_gauge_price_medvoltage:
        num_conductors_ac_large = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > current_ac_large_cable_AAC:
                min_cable_gauge_ac_large = gauge
                break
    else:
        min_cable_gauge_ac_large = max_gauge_price_medvoltage
        num_conductors_ac_large = math.ceil(current_ac_large_cable_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_large])

    cable_gauge['AC Small'] = min_cable_gauge_ac_small
    cable_gauge['AC Medium'] = min_cable_gauge_ac_med
    cable_gauge['AC Large'] = min_cable_gauge_ac_large

    number_of_cables['AC Small'] = num_conductors_ac_small
    number_of_cables['AC Medium'] = num_conductors_ac_med
    number_of_cables['AC Large'] = num_conductors_ac_large

    # Costs for AC cables
    cost_conductor_AC_small_per_meter = helper.m_to_ft(cable_costs_medvoltage.loc[min_cable_gauge_ac_small,'Copper price'])
    cost_conductor_AC_medium_per_meter = helper.m_to_ft(cable_costs_medvoltage.loc[min_cable_gauge_ac_med,'Copper price'])
    cost_conductor_AC_large_per_meter = helper.m_to_ft(cable_costs_medvoltage.loc[min_cable_gauge_ac_large,'Copper price'])

    cost_allconductors_AC_small_per_meter = num_conductors_ac_small*cost_conductor_AC_small_per_meter
    cost_allconductors_AC_medium_per_meter = num_conductors_ac_med*cost_conductor_AC_medium_per_meter
    cost_allconductors_AC_large_per_meter = num_conductors_ac_large*cost_conductor_AC_large_per_meter

    cost_conductors_per_m['AC Small'] = cost_allconductors_AC_small_per_meter
    cost_conductors_per_m['AC Medium'] = cost_allconductors_AC_medium_per_meter
    cost_conductors_per_m['AC Large'] = cost_allconductors_AC_large_per_meter

    return cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m

def get_diameter_of_pipe(L:float,m_dot:float,p_inlet:float,p_outlet:float):
    '''
    Overview:
    ---------
        This function returns the diameter of a pipe for a given length,flow rate, and pressure boundaries

    Parameters:
    -----------
        L : float - Length of pipeline [km]
        m_dot : float = Mass flow rate [kg/s]
        p_inlet : float = Pressure at inlet of pipe [bar]
        p_outlet : float = Pressure at outlet of pipe [bar]

    Returns:
    --------
        diameter_in : float - Diameter of pipe [inches]

    '''

    #   Conversions
    m2in = 39.3701

    #   Various inputs
    f = 0.01                # Friction factor
    Z = 0.9                 # Compressibility
    R = 8.314/(2.016/1000)  # J/kg-K For hydrogen
    T = 15+273              # Temperature [K]
    nodes = 50              # Number of nodes to discretize with
    params = (m_dot,p_inlet,p_outlet,L,Z*R*T,f,nodes)

    #   Generate guess values
    d_init = 0.01           # Diameter [m]
    p_init = np.linspace(p_inlet,p_outlet,nodes-1) #[bar]
    x_init = np.concatenate(([d_init],p_init))

    #   Solve for the diameter
    diameter_m = fsolve(momentum_bal,x_init,args = params)[0]
    diameter_in = diameter_m * m2in

    return diameter_in

def get_diameter_of_pipe_liquid(L:float,m_dot:float,p_inlet:float,p_outlet:float,rho:float,d_init:float):
    '''
    Overview:
    ---------
        This function returns the diameter of a pipe for a given length,flow rate, and pressure boundaries

    Parameters:
    -----------
        L : float - Length of pipeline [km]
        m_dot : float = Mass flow rate [kg/s]
        p_inlet : float = Pressure at inlet of pipe [bar]
        p_outlet : float = Pressure at outlet of pipe [bar]

    Returns:
    --------
        diameter_in : float - Diameter of pipe [inches]

    '''

    #   Conversions
    m2in = 39.3701

    #   Various inputs
    f = 0.01                # Friction factor
    # Z = 0.9                 # Compressibility
    # R = 8.314/(2.016/1000)  # J/kg-K For hydrogen
    # T = 15+273              # Temperature [K]
    #rho = 1055               # Density (kg/m3)
    nodes = 50              # Number of nodes to discretize with
    params = (m_dot,p_inlet,p_outlet,L,rho,f,nodes)

    #   Generate guess values
    #d_init = 0.1           # Diameter [m]
    p_init = np.linspace(p_inlet,p_outlet,nodes-1) #[bar]
    x_init = np.concatenate(([d_init],p_init))

    #   Solve for the diameter
    diameter_m = fsolve(momentum_bal_liquid,x_init,args = params)[0]
    diameter_in = diameter_m * m2in

    return diameter_in

def momentum_bal(x,*params):
    '''
    Overview:
    ---------
        Residual equation for momentum balance

    Parameters:
    -----------
        x : list[float] - Guess values. Index 0 is the diameter. The remaining are the pressures
        params : tuple(float) - Parameters in the order m_dot,p_inlet,p_outlet,L_km,ZRT,f,nodes

    Returns:
    --------
        residual : list[float] - Residual values of momentum equation
    '''
    
    #   Useful conversions
    bar2Pa = 100000     #   Convert bar to Pa 
    km2m = 1000         #   Convert km to m

    # Unload params into local varibles
    m_dot,p_inlet,p_outlet,L,ZRT,f,nodes = params 

    #   Extract guess values
    D = x[0]                                                    #   Diameter of pipe [m]
    p_bar = x[1:]                                               #   Pressure inside the pipe [bar]

    #   Geometric parameters
    A = np.pi/4*D**2                                            #   Calculate area of pipe [m2]
    #L = L_km * km2m                                             #   Length of pipe [m]
    dz = L/nodes                                                #   Uniform spacing of nodes [m]

    #   Pressure, density, and velocity for each node
    p = np.concatenate(([p_inlet],p_bar,[p_outlet]))*bar2Pa     #   Pressure array with boundary conditions [Pa]
    rho = p/ZRT                                                 #   Density of gas [kg/m3]
    rho_avg = np.mean([rho[0:-1],rho[1:]],axis=0)               #   Average density in each node [kg/m3]
    v = m_dot/rho/A                                             #   Velocity of gas [m/s]
    v_avg = np.mean([v[0:-1],v[1:]],axis=0)                     #   Average density in each node [m/s]

    #   Momentum balance terms
    dpdz = (p[1:]-p[0:-1])/dz                                   #   Pressure drop [Pa/m]
    tau = 0.5*f*rho_avg*v_avg**2                                #   Viscous drag [Pa]
    pududz = rho_avg*v_avg * (v[1:]-v[0:-1])/dz                 #   Velocity change effect [Pa/m]

    #   Momentum balance
    residual = -dpdz - tau/D - pududz 

    return residual

def momentum_bal_liquid(x,*params):
    '''
    Overview:
    ---------
        Residual equation for momentum balance

    Parameters:
    -----------
        x : list[float] - Guess values. Index 0 is the diameter. The remaining are the pressures
        params : tuple(float) - Parameters in the order m_dot,p_inlet,p_outlet,L_km,ZRT,f,nodes

    Returns:
    --------
        residual : list[float] - Residual values of momentum equation
    '''
    
    #   Useful conversions
    bar2Pa = 100000     #   Convert bar to Pa 
    km2m = 1000         #   Convert km to m

    # Unload params into local varibles
    m_dot,p_inlet,p_outlet,L,rho,f,nodes = params 

    #   Extract guess values
    D = x[0]                                                    #   Diameter of pipe [m]
    p_bar = x[1:]                                               #   Pressure inside the pipe [bar]

    #   Geometric parameters
    A = np.pi/4*D**2                                            #   Calculate area of pipe [m2]
    #L = L_km * km2m                                             #   Length of pipe [m]
    dz = L/nodes                                                #   Uniform spacing of nodes [m]

    #   Pressure, density, and velocity for each node
    p = np.concatenate(([p_inlet],p_bar,[p_outlet]))*bar2Pa     #   Pressure array with boundary conditions [Pa]
    #rho = p/ZRT                                                 #   Density of gas [kg/m3]
    rho = rho*np.ones(len(p))
    rho_avg = np.mean([rho[0:-1],rho[1:]],axis=0)               #   Average density in each node [kg/m3]
    v = m_dot/rho/A                                             #   Velocity of gas [m/s]
    v_avg = np.mean([v[0:-1],v[1:]],axis=0)                     #   Average density in each node [m/s]

    #   Momentum balance terms
    dpdz = (p[1:]-p[0:-1])/dz                                   #   Pressure drop [Pa/m]
    tau = 0.5*f*rho_avg*v_avg**2                                #   Viscous drag [Pa]
    pududz = rho_avg*v_avg * (v[1:]-v[0:-1])/dz                 #   Velocity change effect [Pa/m]

    #   Momentum balance
    residual = -dpdz - tau/D - pududz 

    return residual

def get_dn_schedule_of_pipe_hydrogen(pipe_schedules,pipe_inner_diameter,design_pressure_asme):

    yield_strength = 137.895 # MPa 20 ksi, ASME B31.12-2019 page 190 for A312 TP 316 at 200 F
    joint_factor = 0.8 # ASME B31.12-2019 page 212
    y = 0.4 # page 80 of ASME B31.12

    # Design pressure array for ASME B31.12 Table for material performance factor
    dp_array = np.array([6.8948,13.7895,15.685,16.5474,17.9264,19.3053,20.6843])
    
    # Isolate the nominal diameter options
    dn_options = pipe_schedules['DN'].to_list()
    
    for dn in dn_options:
    
        #dn = dn_options[9]
            
        # Clean up table leaving what is actually needed
        pipe_schedules_DN = pipe_schedules.loc[(pipe_schedules['DN'] == dn)].drop(labels = ['DN','Outer diameter [mm]'], axis = 1).transpose().reset_index()
        pipe_schedules_DN = pipe_schedules_DN.rename(columns = {pipe_schedules_DN.columns[0]:'Schedule',pipe_schedules_DN.columns[1]:'Wall thickness [mm]'}).dropna()
        pipe_schedules_DN = pipe_schedules_DN.reset_index().drop(labels = ['index'],axis=1)
        
        pipe_outer_diameter = pipe_schedules.loc[(pipe_schedules['DN']==dn),'Outer diameter [mm]'].values[0]
        
        if pipe_outer_diameter <= pipe_inner_diameter:
            continue
        else:

            if yield_strength <= 358.528:
                h_f_array = np.array([1,1,0.954,0.91,0.88,0.84,0.78])
            elif yield_strength > 358.528 and yield_strength <=413.686:
                h_f_array = np.array([0.874,0.874,0.834,0.796,0.77,0.734,0.682])
            elif yield_strength > 413.686 and yield_strength <= 482.633:
                h_f_array = np.array([0.776,0.776,0.742,0.706,0.684,0.652,0.606])
            elif yield_strength > 482.633 and yield_strength<= 551.581:
                h_f_array = np.array([0.694,0.694,0.662,0.632,0.61,0.584,0.542]) 
            mat_perf_factor = np.interp(design_pressure_asme,dp_array,h_f_array)
            #thickness.append(design_pressure_asme*diam_outer[0]/(2*yield_strengths.loc[k,'SMYS [Mpa]']*design_factor*joint_factor*mat_perf_factor))
            #thickness = design_pressure_asme*pipe_outer_diameter/(2*yield_strength*design_factor*joint_factor*mat_perf_factor)
            thickness = design_pressure_asme*pipe_outer_diameter/(2*(yield_strength*joint_factor*mat_perf_factor+design_pressure_asme*y)) # ASME B31.12 page 80 for industrial piping
            if max(pipe_schedules_DN['Wall thickness [mm]']) >= thickness:
                schedule_minviable=pipe_schedules_DN.loc[pipe_schedules_DN["Wall thickness [mm]"] == min(pipe_schedules_DN.loc[pipe_schedules_DN['Wall thickness [mm]'] >= thickness,'Wall thickness [mm]']),'Schedule'].to_list()[0]
                thickness_of_schedule = pipe_schedules_DN.loc[pipe_schedules_DN['Schedule']==schedule_minviable,'Wall thickness [mm]'].to_list()[0]
            else:
                continue
                
            inner_diameter_min_viable_schedule = pipe_outer_diameter-2*thickness_of_schedule
            
            if inner_diameter_min_viable_schedule > pipe_inner_diameter:
                break
            
    return(dn,pipe_outer_diameter,schedule_minviable,thickness_of_schedule)

def get_dn_schedule_of_pipe_coolant_water(pipe_schedules,pipe_inner_diameter,design_pressure_asme):

    yield_strength = 107.5582 # MPa
    weld_strength_factor = 1 # Low temp operation
    add_thickness = 0 
    y = 0.4

    # Not really necessary because min schedule is almost always thicker than what we require
    #thickness_eq8 = (design_pressure_asme*pipe_inner_diameter + 2*yield_strength*weld_strength_factor*add_thickness + 2*y*design_pressure_asme*add_thickness)/\
    #                (2*(yield_strength*weld_strength_factor + design_pressure_asme*y-design_pressure_asme))

    # Isolate the nominal diameter options
    dn_options = pipe_schedules['DN'].to_list()
    
    for dn in dn_options:

        # Clean up table leaving what is actually needed
        pipe_schedules_DN = pipe_schedules.loc[(pipe_schedules['DN'] == dn)].drop(labels = ['DN','Outer diameter [mm]'], axis = 1).transpose().reset_index()
        pipe_schedules_DN = pipe_schedules_DN.rename(columns = {pipe_schedules_DN.columns[0]:'Schedule',pipe_schedules_DN.columns[1]:'Wall thickness [mm]'}).dropna()
        pipe_schedules_DN = pipe_schedules_DN.reset_index().drop(labels = ['index'],axis=1)
        
        pipe_outer_diameter = pipe_schedules.loc[(pipe_schedules['DN']==dn),'Outer diameter [mm]'].values[0]
        
        if pipe_outer_diameter <= pipe_inner_diameter:
            continue
        else:
            thickness_eq7 = design_pressure_asme*pipe_outer_diameter/(2*yield_strength*weld_strength_factor +design_pressure_asme*y) + add_thickness
            if max(pipe_schedules_DN['Wall thickness [mm]']) >= thickness_eq7:
                schedule_minviable=pipe_schedules_DN.loc[pipe_schedules_DN["Wall thickness [mm]"] == min(pipe_schedules_DN.loc[pipe_schedules_DN['Wall thickness [mm]'] >= thickness_eq7,'Wall thickness [mm]']),'Schedule'].to_list()[0]
                thickness_of_schedule = pipe_schedules_DN.loc[pipe_schedules_DN['Schedule']==schedule_minviable,'Wall thickness [mm]'].to_list()[0]
            else:
                continue
                
            inner_diameter_min_viable_schedule = pipe_outer_diameter-2*thickness_of_schedule
            
            if inner_diameter_min_viable_schedule > pipe_inner_diameter:
                break
    []

    return(dn,pipe_outer_diameter,schedule_minviable,thickness_of_schedule)

def hydrogen_steel_pipeline_cost_analysis(pipe_schedules,config,df_plant_measurements,plant_layout_params,stack_efficiency_LHV):

    #cost_method = 'HDSAM'
    cost_method = 'Per kg'

    df_plant_measurements['pipes']['warm']['medium']
    # medium_pipe_length_m = plant_layout_params['pipes']['fcb_medpipe_length_onerun_m']
    medium_pipe_length_m = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0]
    stacks_per_medium_pipe = plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    
    # large_pipe_length_m = plant_layout_params['pipes']['fcb_largepipe_length_onerun_m']
    large_pipe_length_m = df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0]
    # stacks_per_large_pipe = plant_layout_params['fuelCellBuilding']['podGrid'][0]*plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    stacks_per_large_pipe = plant_layout_params['fuelCellBuilding']['nStacks'] # previous version was essentially just number of stacks
    
    # small_pipe_length_m = plant_layout_params['pipes']['fcb_smallpipe_length_onerun_m']
    small_pipe_length_m = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0]
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][2]

    pipe_info_dir = 'input_data/'
    steel_cost_per_kg = 50 # SS 316, seamless pipe https://www.pipingnow.com/Catalog/pipe/seamless-pipe
    steel_cost_per_kg = 20 # Yijin to put in inputs
    density_steel = 7840

    dn_verysmall = 8
    schedule_verysmall = 'S 5S'

    pipe_outer_diameter_verysmall = pipe_schedules.loc[(pipe_schedules['DN']==dn_verysmall),'Outer diameter [mm]'].values[0]
    thickness_pipe_verysmall= pipe_schedules.loc[(pipe_schedules['DN']==dn_verysmall),schedule_verysmall].to_list()[0]

    pipe_inner_diameter_verysmall = pipe_outer_diameter_verysmall-2*thickness_pipe_verysmall
    area_c_verysmall = np.pi/4*((0.001*pipe_outer_diameter_verysmall)**2 - (0.001*pipe_inner_diameter_verysmall)**2)
    cost_per_meter_verysmall = density_steel*area_c_verysmall*steel_cost_per_kg

    h2_flowrate_kgphr_total = -35452*stack_efficiency_LHV**3 + 79297*stack_efficiency_LHV**2 - 65629*stack_efficiency_LHV + 23678
    m_dot_per_stack_kgpsec = h2_flowrate_kgphr_total/3600/stacks_per_large_pipe

    #m_dot_per_stack_kgpsec = 0.001426
    m_dot_medium_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_medium_pipe
    m_dot_large_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_large_pipe
    m_dot_small_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_small_pipe

    outlet_pressure_medium_bar = 2 # Allow some headroom
    inlet_pressure_large_bar = 5 # 200 psig

    intermediate_pressure_bar = [2.5,3,3.5,4,4.5]

    outlet_pressure_small_bar = 1.9

    large_pipe_diameter_min_mm = []
    medium_pipe_diameter_min_mm = []
    small_pipe_diameter_min_mm = []
    for int_pressure_bar in intermediate_pressure_bar:
        large_pipe_diameter_min_mm.append(25.4*get_diameter_of_pipe(large_pipe_length_m,m_dot_large_pipe_kgpsec,inlet_pressure_large_bar,int_pressure_bar))
        medium_pipe_diameter_min_mm.append(25.4*get_diameter_of_pipe(medium_pipe_length_m,m_dot_medium_pipe_kgpsec,int_pressure_bar,outlet_pressure_medium_bar))
        small_pipe_diameter_min_mm.append(25.5*get_diameter_of_pipe(small_pipe_length_m,m_dot_small_pipe_kgpsec,outlet_pressure_medium_bar,outlet_pressure_small_bar))

    # Design specifications for the pipes
    # grade = 'X52'
    # design_option = 'B'
    # location_class = 1
    # joint_factor = 1
    design_pressure_asme = inlet_pressure_large_bar/10


    #   ANL costing coefficients for all regions. Material cost is ignored as internal methods are used
    anl_coefs_regional = {'GP':{'labor':[10406,0.20953,-0.08419],'misc':[4944,0.17351,-0.07621],'ROW':[2751,-0.28294,0.00731],'Material':[5813,0.31599,-0.00376]},
                            'NE':{'labor':[249131,-0.33162,-0.17892],'misc':[65990,-0.29673,-0.06856],'ROW':[83124,-0.66357,-0.07544],'Material':[10409,0.296847,-0.07257]},
                            'MA':{'labor':[43692,0.05683,-0.10108],'misc':[14616,0.16354,-0.16186],'ROW':[1942,0.17394,-0.01555],'Material':[9113,0.279875,-0.00840]},
                            'GL':{'labor':[58154,-0.14821,-0.10596],'misc':[41238,-0.34751,-0.11104],'ROW':[14259,-0.65318,0.06865],'Material':[8971,0.255012,-0.03138]},
                            'RM':{'labor':[10406,0.20953,-0.08419],'misc':[4944,0.17351,-0.07621],'ROW':[2751,-0.28294,0.00731],'Material':[5813,0.31599,-0.00376]},
                            'SE':{'labor':[32094,0.06110,-0.14828],'misc':[11270,0.19077,-0.13669],'ROW':[9531,-0.37284,0.02616],'Material':[6207,0.38224,-0.05211]},
                            'PN':{'labor':[32094,0.06110,-0.14828],'misc':[11270,0.19077,-0.13669],'ROW':[9531,-0.37284,0.02616],'Material':[6207,0.38224,-0.05211]},
                            'SW':{'labor':[95295,-0.53848,0.03070],'misc':[19211,-0.14178,-0.04697],'ROW':[72634,-1.07566,0.05284],'Material':[5605,0.41642,-0.06441]},
                            'CA':{'labor':[95295,-0.53848,0.03070],'misc':[19211,-0.14178,-0.04697],'ROW':[72634,-1.07566,0.05284],'Material':[5605,0.41642,-0.06441]}}

    region='GL'

    anl_coefs = anl_coefs_regional[region]
    small_positive = 1e-7 # This allows solution and file output writing when length of a given DN is set to zero, but usually this is a sign of an issue somewhere

    cpi_2004 = 251.1
    cpi_2019 = 255.7

    cpi_ratio = cpi_2019/cpi_2004

    # Calculate minimum DN, schedule, and associated thickness
    pipe_min_DN_large = []
    pipe_min_schedule_large = []
    pipe_min_DN_medium = []
    pipe_min_schedule_medium = []
    pipe_min_DN_small = []
    pipe_min_schedule_small = []

    cost_per_meter_large = []
    cost_per_meter_medium = []
    cost_per_meter_small = []

    cost_total_large_USD = []
    cost_total_medium_USD = []
    cost_total_small_USD = []
    cost_total_USD = []

    # Loop through pipes in the network
    for j in range(len(large_pipe_diameter_min_mm)):

        # Get pipe DN and schedule
        dn_large,outer_diameter_large,schedule_minviable_large,thickness_of_schedule_large=get_dn_schedule_of_pipe_hydrogen(pipe_schedules,large_pipe_diameter_min_mm[j],design_pressure_asme)
        dn_medium,outer_diameter_medium,schedule_minviable_medium,thickness_of_schedule_medium=get_dn_schedule_of_pipe_hydrogen(pipe_schedules,medium_pipe_diameter_min_mm[j],design_pressure_asme)
        dn_small,outer_diameter_small,schedule_minviable_small,thickness_of_schedule_small=get_dn_schedule_of_pipe_hydrogen(pipe_schedules,small_pipe_diameter_min_mm[j],design_pressure_asme) 

        # Save min DN and schedule
        pipe_min_DN_large.append(dn_large)
        pipe_min_schedule_large.append(schedule_minviable_large)

        pipe_min_DN_medium.append(dn_medium)
        pipe_min_schedule_medium.append(schedule_minviable_medium)

        pipe_min_DN_small.append(dn_small)
        pipe_min_schedule_small.append(schedule_minviable_small)

        if cost_method == 'HDSAM':
            # Calculate outer diameter in inches
            outer_diameter_large_inch = outer_diameter_large*0.0393701
            outer_diameter_medium_inch = outer_diameter_medium*0.0393701
            outer_diameter_small_inch = outer_diameter_small*0.0393701

            pipe_length_large_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0]*0.000621371
            pipe_length_medium_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0]*0.000621371
            pipe_length_small_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0]*0.000621371

            cost_total_large_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_large_inch**anl_coefs['Material'][1])*(pipe_length_large_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_large_inch*pipe_length_large_mi)
            cost_total_medium_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_medium_inch**anl_coefs['Material'][1])*(pipe_length_medium_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_medium_inch*pipe_length_medium_mi)
            cost_total_small_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_small_inch**anl_coefs['Material'][1])*(pipe_length_small_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_small_inch*pipe_length_small_mi)

            cost_per_meter_large.append(cost_total_large_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0])
            cost_per_meter_medium.append(cost_total_medium_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0])
            cost_per_meter_small.append(cost_total_small_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0])

        else:
            # Calculate inner diameters
            inner_diameter_large = outer_diameter_large - 2*thickness_of_schedule_large
            inner_diameter_medium = outer_diameter_medium - 2*thickness_of_schedule_medium
            inner_diameter_small = outer_diameter_small - 2*thickness_of_schedule_small


            # Calculate cross sectional area
            area_c_large = np.pi/4*((0.001*outer_diameter_large)**2 - (0.001*inner_diameter_large)**2)
            area_c_medium = np.pi/4*((0.001*outer_diameter_medium)**2 - (0.001*inner_diameter_medium)**2)
            area_c_small = np.pi/4*((0.001*outer_diameter_small)**2 - (0.001*inner_diameter_small)**2)

            # Calculate cost per meter
            cost_per_meter_large.append(density_steel*area_c_large*steel_cost_per_kg)
            cost_per_meter_medium.append(density_steel*area_c_medium*steel_cost_per_kg)
            cost_per_meter_small.append(density_steel*area_c_small*steel_cost_per_kg)

            # Calculate total cost
            cost_total_large_USD.append(cost_per_meter_large[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0])
            cost_total_medium_USD.append(cost_per_meter_medium[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0])
            cost_total_small_USD.append(cost_per_meter_small[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0])
            
        cost_total_USD.append(cost_total_large_USD[j]+cost_total_medium_USD[j]+cost_total_small_USD[j])

    min_cost = min(cost_total_USD)

    index_min_cost = cost_total_USD.index(min_cost)

    hydrogen_pipe_dn = {}
    hydrogen_pipe_schedule = {}
    hydrogen_pipe_cost_per_meter = {}

    intermediate_pressure_bar_mincost = intermediate_pressure_bar[index_min_cost]
    # pipe_min_DN_large_mincost = pipe_min_DN_large[index_min_cost]
    # pipe_min_schedule_large_mincost = pipe_min_schedule_large[index_min_cost]
    # pipe_min_DN_medium_mincost = pipe_min_DN_medium[index_min_cost]
    # pipe_min_schedule_medium_mincost = pipe_min_schedule_medium[index_min_cost]
    # pipe_min_DN_small_mincost = pipe_min_DN_small[index_min_cost]
    # pipe_min_schedule_small_mincost = pipe_min_schedule_small[index_min_cost]
    # cost_per_meter_large_mincost = cost_per_meter_large[index_min_cost]
    # cost_per_meter_medium_mincost = cost_per_meter_medium[index_min_cost]
    # cost_per_meter_small_mincost = cost_per_meter_small[index_min_cost]

    hydrogen_pipe_dn['Hydrogen pipe (large)'] = pipe_min_DN_large[index_min_cost]
    hydrogen_pipe_schedule['Hydrogen pipe (large)'] = pipe_min_schedule_large[index_min_cost]
    hydrogen_pipe_dn['Hydrogen pipe (medium)'] = pipe_min_DN_medium[index_min_cost]
    hydrogen_pipe_schedule['Hydrogen pipe (medium)'] = pipe_min_schedule_medium[index_min_cost]
    hydrogen_pipe_dn['Hydrogen pipe (small)'] = pipe_min_DN_small[index_min_cost]
    hydrogen_pipe_schedule['Hydrogen pipe (small)'] = pipe_min_schedule_small[index_min_cost]
    hydrogen_pipe_cost_per_meter['Hydrogen pipe (large)'] = cost_per_meter_large[index_min_cost]
    hydrogen_pipe_cost_per_meter['Hydrogen pipe (medium)']= cost_per_meter_medium[index_min_cost]
    hydrogen_pipe_cost_per_meter['Hydrogen pipe (small)'] = cost_per_meter_small[index_min_cost]
    hydrogen_pipe_dn['Hydrogen pipe (very small)'] = dn_verysmall
    hydrogen_pipe_schedule['Hydrogen pipe (very small)'] = schedule_verysmall
    hydrogen_pipe_cost_per_meter['Hydrogen pipe (very small)'] = cost_per_meter_verysmall

    return(intermediate_pressure_bar_mincost,hydrogen_pipe_dn,hydrogen_pipe_schedule,hydrogen_pipe_cost_per_meter)#pipe_min_DN_large_mincost,pipe_min_schedule_large_mincost,pipe_min_DN_medium_mincost,pipe_min_schedule_medium_mincost,pipe_min_DN_small_mincost,pipe_min_schedule_small_mincost,cost_per_meter_large_mincost,cost_per_meter_medium_mincost,cost_per_meter_small_mincost)

def water_steel_pipeline_cost_analysis(paths):

    pipe_info_dir = 'input_data/'

    density_steel = 7840
    steel_cost_per_kg = 50 # SS 316, seamless pipe https://www.pipingnow.com/Catalog/pipe/seamless-pipe
    steel_cost_per_kg = 20 # Yijin to put in inputs


    # Air ducting sizing  based on https://www.cedengineering.com/userfiles/M06-032%20-%20HVAC%20-%20How%20to%20Size%20and%20Design%20Ducts%20-%20US.pdf
    # 7 WC, 4000 fpm = 20.32 m/s maxvelocity
    # 2.3 m3/s volumetric flow per pod, or 0.767 m3/s volumetric flow for 1/3 of a pod
    # Gives cross sectional area = 0.038 m2, corresponding to diameter of 0.219 = 8.62 in
    # Round up to 10 inches
    # Assume small air pipe size is 2 inches
    # Assume water pipe size is 2 inches
    pipe_dn = {}
    pipe_schedule = {}
    pipe_outer_diameter = {}
    pipe_inner_diameter = {}
    pipe_cost_per_meter = {}
    pipe_area_c = {}
    pipe_dn['Air pipe (small)'] = 50
    pipe_dn['Water pipe (medium)'] = 50
    pipe_dn['Air duct'] = 250
    pipe_schedule['Air duct'] = 'S 5S'
    pipe_schedule['Water pipe (medium)'] = 'S 5S'
    pipe_schedule['Air pipe (small)'] = 'S 5S'
    pipe_outer_diameter['Air pipe (small)'] = 60.33
    pipe_outer_diameter['Water pipe (medium)'] = 60.33
    pipe_inner_diameter['Air pipe (small)'] = pipe_outer_diameter['Air pipe (small)'] - 2*1.651
    pipe_inner_diameter['Water pipe (medium)'] = pipe_outer_diameter['Water pipe (medium)'] - 2*1.651
    pipe_area_c['Air pipe (small)'] = np.pi/4*((0.001*pipe_outer_diameter['Air pipe (small)'])**2 - (0.001*pipe_inner_diameter['Air pipe (small)'])**2)
    pipe_area_c['Water pipe (medium)'] = np.pi/4*((0.001*pipe_outer_diameter['Water pipe (medium)'])**2 - (0.001*pipe_inner_diameter['Water pipe (medium)'])**2)
    pipe_cost_per_meter['Air pipe (small)'] = pipe_area_c['Air pipe (small)']*density_steel*steel_cost_per_kg
    pipe_cost_per_meter['Water pipe (medium)'] = pipe_area_c['Water pipe (medium)']*density_steel*steel_cost_per_kg
    air_duct_costs_per_ft = pd.read_csv(paths['air_duct_costs'],index_col = 1)
    feet_to_meter = 0.3048
    pipe_cost_per_meter['Air duct'] = air_duct_costs_per_ft.loc[pipe_dn['Air duct'],'Price [$/ft]']*feet_to_meter

    return pipe_dn,pipe_schedule,pipe_cost_per_meter

def coolant_steel_pipeline_cost_analysis(pipe_schedules,config,plant_layout_params,df_plant_measurements,pipe_names,stack_efficiency_LHV):

    fuelcell_pipe_length_medium_m = plant_layout_params['pipes']['fcb_medpipe_length_onerun_m']
    stacks_per_medium_pipe = plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    
    fuelcell_pipe_length_large_m  = plant_layout_params['pipes']['fcb_largepipe_length_onerun_m']
    stacks_per_large_pipe = plant_layout_params['fuelCellBuilding']['podGrid'][0]*plant_layout_params['fuelCellBuilding']['podGrid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    
    fuelcell_pipe_length_small_m = plant_layout_params['pipes']['fcb_smallpipe_length_onerun_m']
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][2]

    coolant_flowrate_kgphr_total = -211802135*stack_efficiency_LHV**3 + 433960111*stack_efficiency_LHV**2 - 305307997*stack_efficiency_LHV + 75249240

    m_dot_coolant_per_stack_kgpsec = coolant_flowrate_kgphr_total/3600/stacks_per_large_pipe

    #m_dot_coolant_per_stack_kgpsec = 0.7 # Based on preliminary estimate; should eventually be calculate d from process modeling or at least stack size and efficiency and coolant requirements
    m_dot_fcb_small_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_small_pipe
    m_dot_fcb_medium_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_medium_pipe
    m_dot_large_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_large_pipe

    interpad_pipe_length_large_m = config['general']['pad']['spacing_mm']*0.001
    # TODO: Yijin and Andy discuss
    coolingpad_pipe_length_large_m = plant_layout_params['pipes']['radpad_largepipe_length_onerun_m'] # Contains interpad spacing
    # coolingpad_pipe_length_medium_m = plant_layout_params['pipes']['radpad_medpipe_length_onerun_m']
    # coolingpad_pipe_length_small_m = plant_layout_params['pipes']['radpad_smallpipe_length_onerun_m']
    coolingpad_pipe_length_medium_m = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad medium pipe total length (m)','Value'].values.tolist()[0]
    coolingpad_pipe_length_small_m = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad small pipe total length (m)','Value'].values.tolist()[0]
    

    num_coolingpad_rows = plant_layout_params['coolingPad']['grid'][0]
    m_dot_coolingpad_per_row_kgpsec = m_dot_large_pipe_kgpsec/num_coolingpad_rows # Might need to round for partial rows
    m_dot_coolingpad_per_cooler_kgpsec= m_dot_large_pipe_kgpsec/(plant_layout_params['coolingPad']['grid'][0]*plant_layout_params['coolingPad']['grid'][1])

    deltaP_fuelcell_bar = 0.2
    deltaP_fuelcell_smallpipe_bar = 0.02
    deltaP_rad_bar = 0.2
    deltaP_rad_smallpipe_bar = 0.01

    pump_inlet_pressure_bar = 1.25

    deltaP_segment_bar = 0.1    # Used for lower efficiency
 

    # System pressures
    fcb_coolant_medium_outlet_pressure_bar = pump_inlet_pressure_bar+deltaP_segment_bar
    fcb_coolant_small_outlet_pressure_bar = fcb_coolant_medium_outlet_pressure_bar + deltaP_segment_bar
    fuelcell_outlet_pressure_bar = fcb_coolant_small_outlet_pressure_bar + deltaP_fuelcell_smallpipe_bar
    fuelcell_inlet_pressure_bar = fuelcell_outlet_pressure_bar + deltaP_fuelcell_bar
    fcb_coolant_medium_inlet_pressure_bar = fuelcell_inlet_pressure_bar + deltaP_fuelcell_smallpipe_bar # Assume that coolant cold-side small pipe diameter is same as for hot side
    rad_pad_medium_outlet_pressure_bar = fcb_coolant_medium_inlet_pressure_bar + deltaP_segment_bar
    rad_pad_small_outlet_pressure_bar = rad_pad_medium_outlet_pressure_bar + deltaP_segment_bar
    rad_outlet_pressure_bar = rad_pad_small_outlet_pressure_bar + deltaP_rad_smallpipe_bar
    pump_outlet_pressure_bar = rad_outlet_pressure_bar + deltaP_rad_bar + deltaP_segment_bar
    pump_dP_bar = pump_outlet_pressure_bar - pump_inlet_pressure_bar

    design_pressure_MPa = pump_outlet_pressure_bar/10
    pipe_info_dir = 'input_data/'

    density_steel = 7840
    #steel_cost_per_kg = 9.5 # SS 316, https://www.savoypipinginc.com/blog/live-stock-and-current-price.html
    steel_cost_per_kg = 50 # SS 316, seamless pipe https://www.pipingnow.com/Catalog/pipe/seamless-pipe
    steel_cost_per_kg = 20 # Yijin

    pipe_lengths = [fuelcell_pipe_length_large_m+interpad_pipe_length_large_m,fuelcell_pipe_length_medium_m,fuelcell_pipe_length_small_m,0.5,fuelcell_pipe_length_large_m+coolingpad_pipe_length_large_m,coolingpad_pipe_length_medium_m,coolingpad_pipe_length_small_m]
    pipe_flowrates = [m_dot_large_pipe_kgpsec,m_dot_fcb_medium_pipe_kgpsec,m_dot_fcb_small_pipe_kgpsec,m_dot_coolant_per_stack_kgpsec,m_dot_large_pipe_kgpsec,m_dot_coolingpad_per_row_kgpsec,m_dot_coolingpad_per_cooler_kgpsec]
    pipe_inlet_pressure = [fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,fuelcell_outlet_pressure_bar,2,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar,rad_outlet_pressure_bar]
    pipe_outlet_pressure = [pump_inlet_pressure_bar,fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,2,fcb_coolant_medium_inlet_pressure_bar,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar]

    pipe_diameter_min_mm = {}
    pipe_dn = {}
    pipe_outer_diameter = {}
    schedule_minviable = {}
    thickness_of_schedule = {}
    cost_per_meter = {}

    for j in range(len(pipe_names)):
        if pipe_names[j] == 'Coolant FCB very small':
            pipe_dn[pipe_names[j]] = 15
            schedule_minviable[pipe_names[j]] = 'S 5S'
            pipe_outer_diameter[pipe_names[j]] = pipe_schedules.loc[(pipe_schedules['DN']==pipe_dn[pipe_names[j]]),'Outer diameter [mm]'].values[0]
            thickness_of_schedule[pipe_names[j]] = pipe_schedules.loc[(pipe_schedules['DN']==pipe_dn[pipe_names[j]]),schedule_minviable[pipe_names[j]]].to_list()[0]

        else:
            pipe_diameter_min_mm[pipe_names[j]]=25.4*get_diameter_of_pipe_liquid(pipe_lengths[j],pipe_flowrates[j],pipe_inlet_pressure[j],pipe_outlet_pressure[j],1055,0.1)
            pipe_dn[pipe_names[j]],pipe_outer_diameter[pipe_names[j]],schedule_minviable[pipe_names[j]],thickness_of_schedule[pipe_names[j]] = get_dn_schedule_of_pipe_coolant_water(pipe_schedules,pipe_diameter_min_mm[pipe_names[j]],design_pressure_MPa)

        # Calculate inner diameters
        inner_diameter = pipe_outer_diameter[pipe_names[j]] - 2*thickness_of_schedule[pipe_names[j]]
        area_c = np.pi/4*((0.001*pipe_outer_diameter[pipe_names[j]])**2 - (0.001*inner_diameter)**2)
        cost_per_meter[pipe_names[j]] = density_steel*area_c*steel_cost_per_kg
    

    return pipe_dn,schedule_minviable,cost_per_meter




