# -*- coding: utf-8 -*-

import os
import numpy as np
import pandas as pd

def cable_size_cost_analysis(project_size,equipment_ratings,df_plant_measurements,plant_layout_params):

    # Cable ampacity
    cable_info_dir = 'input_data/'

    cable_ampacities = pd.read_csv(cable_info_dir+'nec70_ampacities.csv',index_col = None,header = 0)
    cable_ampacities = cable_ampacities.set_index('Size AWG or kcmil')

    kcmil = '1000'
    material_temp = 'Aluminum 90 deg C'
    ampacity_amps = cable_ampacities.loc[kcmil,material_temp]

    # Determine fuel cell cable costing

    # Fuel cell stack and inverter voltages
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

    #cable_length_fcb_small_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_column = plant_layout_params['fuel']['rack']['grid_per_rack'][2]
    stacks_per_row_medium = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]
    #num_fcb_rows = plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    #cable_length_fcb_large_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_cable_large = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]*plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    #stacks_per_string = 192 # Eventaully needs to be an input
 
    power_fcb_per_column_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*stacks_per_column
    power_fcb_per_row_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*stacks_per_row_medium
    power_system_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Number of units'].values.tolist()[0]

    current_fcb_per_column_amps_DC = power_fcb_per_column_kW_DC/(voltage_system_DC/1000)
    current_fcb_per_row_amps_DC = power_fcb_per_row_kW_DC/(voltage_system_DC/1000)
    current_system_amps_DC = power_system_kW_DC/(voltage_system_DC/1000)

    num_conductors_fcb_per_column = np.ceil(current_fcb_per_column_amps_DC/ampacity_amps)
    num_conductors_fcb_per_row = np.ceil(current_fcb_per_row_amps_DC/ampacity_amps)
    num_conductors_system_large = np.ceil(current_system_amps_DC/ampacity_amps)

    if material_temp == 'Aluminum 90 deg C':
        cost_conductor_per_meter = 9.23*3.28084
    elif material_temp == 'Copper 90 deg C':
        cost_conductor_per_meter = 42.769*3.28084

    cost_allconductors_fcb_small_per_meter = num_conductors_fcb_per_column*cost_conductor_per_meter
    cost_allconductors_fcb_medium_per_meter = num_conductors_fcb_per_row*cost_conductor_per_meter
    cost_allconductors_system_DC_per_meter = num_conductors_system_large*cost_conductor_per_meter

    # Inverter pad 
    inverters_per_row_medium = plant_layout_params['inverter']['grid'][1]
    inverters_per_cable_large = plant_layout_params['inverter']['grid'][0]*plant_layout_params['inverter']['grid'][1]
    
    num_conductors_perinverter_DC = np.ceil(inverter_current_ADC/ampacity_amps)
    cost_allconductors_perinverter_DC_per_meter = num_conductors_perinverter_DC*cost_conductor_per_meter

    num_conductors_perinverter_AC = np.ceil(mvt_current_AAC/ampacity_amps)
    cost_allconductors_perinverter_AC_per_meter = num_conductors_perinverter_AC*cost_conductor_per_meter

    current_inverterpad_per_row_amps_DC = inverter_current_ADC*inverters_per_row_medium
    num_conductors_inverterpad_per_row_DC = np.ceil(current_inverterpad_per_row_amps_DC/ampacity_amps)
    cost_allconductors_inverterpad_medium_DC_per_meter = num_conductors_inverterpad_per_row_DC*cost_conductor_per_meter

    current_inverterpad_per_row_amps_AC = mvt_current_AAC*inverters_per_row_medium
    num_conductors_inverterpad_per_row_AC = np.ceil(current_inverterpad_per_row_amps_AC/ampacity_amps)
    cost_allconductors_inverterpad_medium_AC_per_meter = num_conductors_inverterpad_per_row_AC*cost_conductor_per_meter

    current_inverterpad_large_amps_AC = current_inverterpad_per_row_amps_AC*plant_layout_params['inverter']['grid'][0]
    num_conductors_inverterpad_per_row_AC = np.ceil(current_inverterpad_large_amps_AC /ampacity_amps)
    cost_allconductors_inverterpad_large_AC_per_meter = num_conductors_inverterpad_per_row_AC*cost_conductor_per_meter

    # cable_length_fcb_medium_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # cable_length_fcb_large_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # num_fcb_rows = plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # length_conductors_fcb_medium_total_m = cable_length_fcb_medium_m*num_conductors_fcb_per_row*num_fcb_rows
    # length_conductors_fcb_large_total_m = cable_length_fcb_large_m*num_conductors_system_large

    # cost_conductor_fcb_small = cost_conductor_per_meter*length_conductors_fcb_medium_total_m
    # cost_conductor_fcb_large = cost_conductor_per_meter*length_conductors_fcb_large_total_m
    # cost_conductor_fcb_small_usd_per_kW = cost_conductor_fcb_small/project_size
    # cost_conductor_fcb_large_usd_per_kW = cost_conductor_fcb_large/project_size

    # conductor_diameter = 0.03257
    # conductor_area_c = np.pi*(conductor_diameter/2)**2
    # conductor_volume_total = conductor_area_c*(length_conductors_fcb_small_total_m+length_conductors_fcb_large_total_m)

    # density_copper = 8960

    # conductor_mass_total = density_copper*conductor_volume_total

    # conductor_weight = conductor_mass_total*2.20462

    # #conductor_cost_per_lb = cost_conductor_fcb_total/conductor_weight

    # conductor_mass_per_meter = conductor_area_c*density_copper
    # conductor_weight_per_meter = conductor_mass_per_meter*2.20462
    #$conductor_cost_per_lb = conductorconductor_weight_per_meter

    []

    return cost_allconductors_fcb_small_per_meter,cost_allconductors_fcb_medium_per_meter, cost_allconductors_system_DC_per_meter,cost_allconductors_perinverter_DC_per_meter,cost_allconductors_perinverter_AC_per_meter,cost_allconductors_inverterpad_medium_DC_per_meter,cost_allconductors_inverterpad_medium_AC_per_meter,cost_allconductors_inverterpad_large_AC_per_meter