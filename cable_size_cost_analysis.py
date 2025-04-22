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
    cable_costs_lowvoltage = pd.read_csv(cable_info_dir + 'wacyw_prices_lowvoltage_solarPVwire.csv',index_col = None,header = 0)
    cable_costs_lowvoltage = cable_costs_lowvoltage.set_index('Size AWG or kcmil')
    cable_costs_lowvoltage = cable_costs_lowvoltage[[material_LV+' OD [in]',material_LV+' price']]
    cable_costs_lowvoltage = cable_costs_lowvoltage.dropna()
    max_gauge_price_lowvoltage = cable_costs_lowvoltage.index.tolist()[-1]
    ampacity_max_gauge_price_lowvoltage = ampacity_amps_lv.loc[max_gauge_price_lowvoltage]


    # https://www.wireandcableyourway.com/type-mv-105-epr-pvc-power-cable-shielded-25-35kv-sold-by-the-foot
    cable_costs_medvoltage = pd.read_csv(cable_info_dir+'wacyw_prices_medvoltage_interpolated.csv',index_col = None,header=0)
    cable_costs_medvoltage = cable_costs_medvoltage.set_index('Size AWG or kcmil')
    cable_costs_medvoltage = cable_costs_medvoltage[['OD [in]',material_MV]]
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
    stacks_per_inverter = plant_layout_params['leftPod']['grid'][0]*plant_layout_params['leftPod']['grid'][1]*plant_layout_params['leftPod']['grid'][2]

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
        num_conductors_dc_medium = math.ceil(current_dc_medium_cable_ADC/ampacity_amps_lv.loc[min_cable_gauge_medium])

    # Cable gauge for reporting out
    cable_gauge = {}
    cable_gauge['DC Small'] = min_cable_gauge_small
    cable_gauge['DC Medium'] = min_cable_gauge_medium
    
    # Calculate total conductor cost per meter for small and medium DC cables
    cost_conductor_DC_small_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_small,material_LV+ ' price']*3.28084
    cost_conductor_DC_medium_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_medium,material_LV + ' price']*3.28084

    diameter_conductor_DC_small_in = cable_costs_lowvoltage.loc[min_cable_gauge_small,material_LV+ ' OD [in]']
    diameter_conductor_DC_medium_in = cable_costs_lowvoltage.loc[min_cable_gauge_medium,material_LV+ ' OD [in]']

    # if material_temp == 'Aluminum 90 deg C':
    #     cost_conductor_DC_small_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_small,'Aluminum']*3.28084/1000
    #     cost_conductor_DC_medium_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_medium,'Aluminum']*3.28084/1000
    # elif material_temp == 'Copper 90 deg C':
    #     cost_conductor_DC_small_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_small,'Copper']*3.28084/1000
    #     cost_conductor_DC_medium_per_meter = cable_costs_lowvoltage.loc[min_cable_gauge_medium,'Copper']*3.28084/1000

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

    conduit_sizes_prices = pd.read_csv(cable_info_dir+'grainger_conduit_sizes_prices.csv',index_col = None,header = 0)
    conduit_sizes_prices = conduit_sizes_prices.set_index('Trade Size')
    for trade_size in conduit_sizes_prices.index.tolist():
        if conduit_sizes_prices.loc[trade_size,'Inside diameter [in]'] >= diameter_conduit_small_min_in:
            conduit_small_trade_size = trade_size
            conduit_small_cost_per_m = conduit_sizes_prices.loc[trade_size,'Liquatite galvanized steel']*3.28084
            break

    for trade_size in conduit_sizes_prices.index.tolist():
        if conduit_sizes_prices.loc[trade_size,'Inside diameter [in]'] >= diameter_conduit_medium_min_in:
            conduit_medium_trade_size = trade_size
            conduit_medium_cost_per_m = conduit_sizes_prices.loc[trade_size,'Liquatite galvanized steel']*3.28084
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
    current_ac_medium_cable_AAC = 2*plant_layout_params['fuelCellBuilding']['pod_grid'][1] * mvt_current_AAC
    current_ac_large_cable_AAC = math.ceil(plant_layout_params['fuelCellBuilding']['pod_grid'][0]/2)*current_ac_medium_cable_AAC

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
    cost_conductor_AC_small_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_small,'Copper']*3.28084
    cost_conductor_AC_medium_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_med,'Copper']*3.28084
    cost_conductor_AC_large_per_meter = cable_costs_medvoltage.loc[min_cable_gauge_ac_large,'Copper']*3.28084

    cost_allconductors_AC_small_per_meter = num_conductors_ac_small*cost_conductor_AC_small_per_meter
    cost_allconductors_AC_medium_per_meter = num_conductors_ac_med*cost_conductor_AC_medium_per_meter
    cost_allconductors_AC_large_per_meter = num_conductors_ac_large*cost_conductor_AC_large_per_meter

    cost_conductors_per_m['AC Small'] = cost_allconductors_AC_small_per_meter
    cost_conductors_per_m['AC Medium'] = cost_allconductors_AC_medium_per_meter
    cost_conductors_per_m['AC Large'] = cost_allconductors_AC_large_per_meter

    #df_cable_design = pd.DataFrame.from_dict([cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m]).T.rename(columns = {0:'Cable gauge',1:'Number of cables',2:'Conduit trade size (inch)',3:'Number of conduit runs',4:'Total conductor cost ($/m)',5:'Total conduit cost ($/m)'})
    #df_pipe_design = pd.DataFrame.from_dict([pipe_DN,pipe_schedule,pipe_lengths_m]).T.rename(columns = {0:'Pipe DN',1:'Pipe schedule',2:'Pipe length (m)'})

    []

    return cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m

    #return cost_allconductors_DC_small_per_meter,cost_allconductors_DC_medium_per_meter,cost_allconductors_AC_small_per_meter,cost_allconductors_AC_medium_per_meter,cost_allconductors_AC_large_per_meter,cost_conduit_allconductors_dc_small_per_m,cost_conduit_allconductors_dc_medium_per_m,df_cable_design

    #return cost_allconductors_fcb_small_per_meter,cost_allconductors_fcb_medium_per_meter, cost_allconductors_system_DC_per_meter,cost_allconductors_perinverter_DC_per_meter,cost_allconductors_perinverter_AC_per_meter,cost_allconductors_inverterpad_medium_DC_per_meter,cost_allconductors_inverterpad_medium_AC_per_meter,cost_allconductors_inverterpad_large_AC_per_meter