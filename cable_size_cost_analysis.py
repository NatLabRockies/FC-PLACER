# -*- coding: utf-8 -*-

import os
import numpy as np
import pandas as pd
import math

def cable_size_cost_analysis(project_size,equipment_ratings,df_plant_measurements,plant_layout_params):

    # Cable ampacity
    cable_info_dir = 'input_data/'

    cable_ampacities_lv = pd.read_csv(cable_info_dir+'nec70_ampacities_lowvoltage.csv',index_col = None,header = 0)
    cable_ampacities_lv = cable_ampacities_lv.set_index('Size AWG or kcmil')

    cable_ampacities_mv = pd.read_csv(cable_info_dir+'nec70_ampacities_medvoltage_limited.csv',index_col = None,header = 0)
    cable_ampacities_mv = cable_ampacities_mv.set_index('Size AWG or kcmil')

    # https://www.southwire.com/pricing
    cable_costs_lowvoltage = pd.read_csv(cable_info_dir + 'southwire_prices_commercial.csv',index_col = None,header = 0)
    cable_costs_lowvoltage = cable_costs_lowvoltage.set_index('Size AWG or kcmil')

    # https://www.wireandcableyourway.com/type-mv-105-epr-pvc-power-cable-shielded-25-35kv-sold-by-the-foot
    cable_costs_medvoltage = pd.read_csv(cable_info_dir+'wacyw_prices_medvoltage_interpolated.csv',index_col = None,header=0)
    cable_costs_medvoltage = cable_costs_medvoltage.set_index('Size AWG or kcmil')

    #kcmil = '1000'
    material_temp = 'Copper 90 deg C'
    ampacity_amps_lv = cable_ampacities_lv.loc[:,material_temp]
    ampacity_amps_mv = cable_ampacities_mv.loc[:,material_temp]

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
    stacks_per_inverter = plant_layout_params['leftPod']['grid'][0]*plant_layout_params['leftPod']['grid'][1]*plant_layout_params['leftPod']['grid'][2]

    if stacks_per_inverter > max_num_stacks_per_inverter:
        print('WARNING: Number of stacks per inverter exceeds limit')

    # Calculate current per small and medium DC cables
    current_dc_small_cable_ADC = num_stacks_in_series*fuelcell_stack_power_kW*1000/voltage_system_DC
    current_dc_medium_cable_ADC = current_dc_small_cable_ADC*plant_layout_params['leftPod']['grid'][1]*plant_layout_params['leftPod']['grid'][2]
    if current_dc_medium_cable_ADC > inverter_max_current_ADC:
        print('WARNING: total DC current exceeds inverter limit')

    # Find DC cable size that can support required current. Assume 1000 kcmil is largest cable size
    if current_dc_small_cable_ADC < ampacity_amps_lv.loc['1000']:
        
        num_conductors_dc_small = 1
        for gauge in ampacity_amps_lv.index.tolist():
            if ampacity_amps_lv.loc[gauge] > current_dc_small_cable_ADC:
                min_cable_gauge_small = gauge
                break
    else:
        min_cable_gauge_small = '1000'
        num_conductors_dc_small = math.ceil(current_dc_small_cable_ADC/ampacity_amps_lv.loc[min_cable_gauge_small])

    if current_dc_medium_cable_ADC < ampacity_amps_lv.loc['1000']:
        num_conductors_dc_medium = 1
        for gauge in ampacity_amps_lv.index.tolist():
            if ampacity_amps_lv.loc[gauge] > current_dc_small_cable_ADC:
                min_cable_gauge_medium = gauge
                break

    else:
        min_cable_gauge_medium = '1000'
        num_conductors_dc_medium = math.ceil(current_dc_medium_cable_ADC/ampacity_amps_lv.loc[min_cable_gauge_small])
        
    # Calculate total conductor cost per meter for small and medium DC cables
    if material_temp == 'Aluminum 90 deg C':
        cost_conductor_DC_small_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_small,'Aluminum']*3.28084/1000
        cost_conductor_DC_medium_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_medium,'Aluminum']*3.28084/1000
    elif material_temp == 'Copper 90 deg C':
        cost_conductor_DC_small_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_small,'Copper']*3.28084/1000
        cost_conductor_DC_medium_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_medium,'Copper']*3.28084/1000

    cost_allconductors_DC_small_per_meter = num_conductors_dc_small*cost_conductor_DC_small_per_meter
    cost_allconductors_DC_medium_per_meter = num_conductors_dc_medium*cost_conductor_DC_medium_per_meter

    # Calculate medium and large AC cable current
    current_ac_medium_cable_AAC = 2*plant_layout_params['fuelCellBuilding']['pod_grid'][1] * mvt_current_AAC
    current_ac_large_cable_AAC = math.ceil(plant_layout_params['fuelCellBuilding']['pod_grid'][0]/2)*current_ac_medium_cable_AAC

    # Find AC cable size that can support required current
    if mvt_current_AAC < ampacity_amps_mv.loc['750']:
        num_conductors_ac_small = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > mvt_current_AAC:
                min_cable_gauge_ac_small = gauge
                break
    else:
        min_cable_gauge_ac_small = '750'
        num_conductors_ac_small = math.ceil(mvt_current_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_small])

    if current_ac_medium_cable_AAC < ampacity_amps_mv.loc['750']:
        num_conductors_ac_med = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > current_ac_medium_cable_AAC:
                min_cable_gauge_ac_med = gauge
                break
    else:
        min_cable_gauge_ac_med = '750'
        num_conductors_ac_med = math.ceil(current_ac_medium_cable_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_med])

    if current_ac_large_cable_AAC < ampacity_amps_mv.loc['750']:
        num_conductors_ac_large = 1
        for gauge in ampacity_amps_mv.index.tolist():
            if ampacity_amps_mv.loc[gauge] > current_ac_large_cable_AAC:
                min_cable_gauge_ac_large = gauge
                break
    else:
        min_cable_gauge_ac_large = '750'
        num_conductors_ac_large = math.ceil(current_ac_large_cable_AAC/ampacity_amps_mv.loc[min_cable_gauge_ac_large])

    # Costs for AC cables
    cost_conductor_AC_small_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_small,'Copper']*3.28084
    cost_conductor_AC_medium_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_med,'Copper']*3.28084
    cost_conductor_AC_large_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_large,'Copper']*3.28084

    cost_allconductors_AC_small_per_meter = num_conductors_ac_small*cost_conductor_AC_small_per_meter
    cost_allconductors_AC_medium_per_meter = num_conductors_ac_med*cost_conductor_AC_medium_per_meter
    cost_allconductors_AC_large_per_meter = num_conductors_ac_large*cost_conductor_AC_large_per_meter

    # # cable_length_fcb_small_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_column = plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    # stacks_per_small_cable = 1

    # stacks_per_row_medium = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]
    # #num_fcb_rows = plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # #cable_length_fcb_large_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_cable_large = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]*plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # #stacks_per_string = 192 # Eventaully needs to be an input
 
    # power_fcb_per_column_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*stacks_per_column
    # power_fcb_per_row_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*stacks_per_row_medium
    # power_system_kW_DC = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Number of units'].values.tolist()[0]

    # current_fcb_per_column_amps_DC = power_fcb_per_column_kW_DC/(voltage_system_DC/1000)
    # current_fcb_per_row_amps_DC = power_fcb_per_row_kW_DC/(voltage_system_DC/1000)
    # current_system_amps_DC = power_system_kW_DC/(voltage_system_DC/1000)

    # num_conductors_fcb_per_column = np.ceil(current_fcb_per_column_amps_DC/ampacity_amps)
    # num_conductors_fcb_per_row = np.ceil(current_fcb_per_row_amps_DC/ampacity_amps)
    # num_conductors_system_large = np.ceil(current_system_amps_DC/ampacity_amps)

    # if material_temp == 'Aluminum 90 deg C':
    #     cost_conductor_per_meter = 9.23*3.28084
    # elif material_temp == 'Copper 90 deg C':
    #     cost_conductor_per_meter = 42.769*3.28084

    # cost_allconductors_fcb_small_per_meter = num_conductors_fcb_per_column*cost_conductor_per_meter
    # cost_allconductors_fcb_medium_per_meter = num_conductors_fcb_per_row*cost_conductor_per_meter
    # cost_allconductors_system_DC_per_meter = num_conductors_system_large*cost_conductor_per_meter

    # # Inverter pad 
    # inverters_per_row_medium = plant_layout_params['inverter']['grid'][1]
    # inverters_per_cable_large = plant_layout_params['inverter']['grid'][0]*plant_layout_params['inverter']['grid'][1]
    
    # num_conductors_perinverter_DC = np.ceil(inverter_current_ADC/ampacity_amps)
    # cost_allconductors_perinverter_DC_per_meter = num_conductors_perinverter_DC*cost_conductor_per_meter

    # num_conductors_perinverter_AC = np.ceil(mvt_current_AAC/ampacity_amps)
    # cost_allconductors_perinverter_AC_per_meter = num_conductors_perinverter_AC*cost_conductor_per_meter

    # current_inverterpad_per_row_amps_DC = inverter_current_ADC*inverters_per_row_medium
    # num_conductors_inverterpad_per_row_DC = np.ceil(current_inverterpad_per_row_amps_DC/ampacity_amps)
    # cost_allconductors_inverterpad_medium_DC_per_meter = num_conductors_inverterpad_per_row_DC*cost_conductor_per_meter

    # current_inverterpad_per_row_amps_AC = mvt_current_AAC*inverters_per_row_medium
    # num_conductors_inverterpad_per_row_AC = np.ceil(current_inverterpad_per_row_amps_AC/ampacity_amps)
    # cost_allconductors_inverterpad_medium_AC_per_meter = num_conductors_inverterpad_per_row_AC*cost_conductor_per_meter

    # current_inverterpad_large_amps_AC = current_inverterpad_per_row_amps_AC*plant_layout_params['inverter']['grid'][0]
    # num_conductors_inverterpad_per_row_AC = np.ceil(current_inverterpad_large_amps_AC /ampacity_amps)
    # cost_allconductors_inverterpad_large_AC_per_meter = num_conductors_inverterpad_per_row_AC*cost_conductor_per_meter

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

    return cost_allconductors_DC_small_per_meter,cost_allconductors_DC_medium_per_meter,cost_allconductors_AC_small_per_meter,cost_allconductors_AC_medium_per_meter,cost_allconductors_AC_large_per_meter

    #return cost_allconductors_fcb_small_per_meter,cost_allconductors_fcb_medium_per_meter, cost_allconductors_system_DC_per_meter,cost_allconductors_perinverter_DC_per_meter,cost_allconductors_perinverter_AC_per_meter,cost_allconductors_inverterpad_medium_DC_per_meter,cost_allconductors_inverterpad_medium_AC_per_meter,cost_allconductors_inverterpad_large_AC_per_meter