# -*- coding: utf-8 -*-
"""
Created on Fri Nov 18 09:06:19 2022

@author: ereznic2
"""
import os
import numpy as np
import pandas as pd
import math

import hydrogen_steel_pipe_cost_functions as hydrogen_steel_pipe_cost_functions


def hydrogen_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config):

    #cost_method = 'HDSAM'
    cost_method = 'Per kg'

    medium_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][1] - 2*config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_medium_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]

    large_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_large_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*plant_layout_params['fuelCellBuilding']['pod_grid'][0]

    small_pipe_length_m = plant_layout_params['fuelCellBuilding']['stack_rack_dimensions_mm'][2]*0.001
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][2]

    m_dot_per_stack_kgpsec = 0.001426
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
        large_pipe_diameter_min_mm.append(25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(large_pipe_length_m,m_dot_large_pipe_kgpsec,inlet_pressure_large_bar,int_pressure_bar))
        medium_pipe_diameter_min_mm.append(25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(medium_pipe_length_m,m_dot_medium_pipe_kgpsec,int_pressure_bar,outlet_pressure_medium_bar))
        small_pipe_diameter_min_mm.append(25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(small_pipe_length_m,m_dot_small_pipe_kgpsec,outlet_pressure_medium_bar,outlet_pressure_small_bar))

    # Design specifications for the pipes
    # grade = 'X52'
    # design_option = 'B'
    # location_class = 1
    # joint_factor = 1
    design_pressure_asme = inlet_pressure_large_bar/10

    pipe_info_dir = 'input_data/'

    # Economic analysis
    #steel_costs_per_kg_all_grades = pd.read_csv(pipe_info_dir+'steel_costs_per_kg.csv',index_col = None,header = 0)
    #steel_cost_per_kg = steel_costs_per_kg_all_grades.loc[steel_costs_per_kg_all_grades['Grade']==grade,'Price [$/kg]'].to_list()[0]
    steel_cost_per_kg = 9.5
    density_steel = 7840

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
        dn_large,outer_diameter_large,schedule_minviable_large,thickness_of_schedule_large=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_hydrogen(pipe_info_dir,large_pipe_diameter_min_mm[j],design_pressure_asme)
        dn_medium,outer_diameter_medium,schedule_minviable_medium,thickness_of_schedule_medium=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_hydrogen(pipe_info_dir,medium_pipe_diameter_min_mm[j],design_pressure_asme)
        dn_small,outer_diameter_small,schedule_minviable_small,thickness_of_schedule_small=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_hydrogen(pipe_info_dir,small_pipe_diameter_min_mm[j],design_pressure_asme)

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

            pipe_length_large_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB big pipe length per type (m)','Value'].values.tolist()[0]*0.000621371
            pipe_length_medium_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium pipe length per type (m)','Value'].values.tolist()[0]*0.000621371
            pipe_length_small_mi = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small pipe length per type (m)','Value'].values.tolist()[0]*0.000621371

            cost_total_large_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_large_inch**anl_coefs['Material'][1])*(pipe_length_large_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_large_inch*pipe_length_large_mi)
            cost_total_medium_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_medium_inch**anl_coefs['Material'][1])*(pipe_length_medium_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_medium_inch*pipe_length_medium_mi)
            cost_total_small_USD.append(cpi_ratio*anl_coefs['Material'][0]*(outer_diameter_small_inch**anl_coefs['Material'][1])*(pipe_length_small_mi**anl_coefs['Material'][2]+small_positive)*outer_diameter_small_inch*pipe_length_small_mi)

            cost_per_meter_large.append(cost_total_large_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='FCB big pipe length per type (m)','Value'].values.tolist()[0])
            cost_per_meter_medium.append(cost_total_medium_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium pipe length per type (m)','Value'].values.tolist()[0])
            cost_per_meter_small.append(cost_total_small_USD[j]/df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small pipe length per type (m)','Value'].values.tolist()[0])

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
            cost_total_large_USD.append(cost_per_meter_large[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB big pipe length per type (m)','Value'].values.tolist()[0])
            cost_total_medium_USD.append(cost_per_meter_medium[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium pipe length per type (m)','Value'].values.tolist()[0])
            cost_total_small_USD.append(cost_per_meter_small[j]*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small pipe length per type (m)','Value'].values.tolist()[0])
            
        cost_total_USD.append(cost_total_large_USD[j]+cost_total_medium_USD[j]+cost_total_small_USD[j])

    min_cost = min(cost_total_USD)

    index_min_cost = cost_total_USD.index(min_cost)

    intermediate_pressure_bar_mincost = intermediate_pressure_bar[index_min_cost]
    pipe_min_DN_large_mincost = pipe_min_DN_large[index_min_cost]
    pipe_min_schedule_large_mincost = pipe_min_schedule_large[index_min_cost]
    pipe_min_DN_medium_mincost = pipe_min_DN_medium[index_min_cost]
    pipe_min_schedule_medium_mincost = pipe_min_schedule_medium[index_min_cost]
    pipe_min_DN_small_mincost = pipe_min_DN_small[index_min_cost]
    pipe_min_schedule_small_mincost = pipe_min_schedule_small[index_min_cost]
    cost_per_meter_large_mincost = cost_per_meter_large[index_min_cost]
    cost_per_meter_medium_mincost = cost_per_meter_medium[index_min_cost]
    cost_per_meter_small_mincost = cost_per_meter_small[index_min_cost]

    return(intermediate_pressure_bar_mincost,pipe_min_DN_large_mincost,pipe_min_schedule_large_mincost,pipe_min_DN_medium_mincost,pipe_min_schedule_medium_mincost,pipe_min_DN_small_mincost,pipe_min_schedule_small_mincost,cost_per_meter_large_mincost,cost_per_meter_medium_mincost,cost_per_meter_small_mincost)

def water_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config):

    # medium_pipe_length_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_medium_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    # large_pipe_length_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_large_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]*plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # small_pipe_length_m = plant_layout_params['fuel']['rack']['dimensions_mm'][2]*0.001
    # stacks_per_small_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    medium_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][1] - 2*config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_medium_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]

    large_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_large_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*plant_layout_params['fuelCellBuilding']['pod_grid'][0]

    small_pipe_length_m = plant_layout_params['fuelCellBuilding']['stack_rack_dimensions_mm'][2]*0.001
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][2]

    m_dot_per_stack_kgpsec = 0.00128 # Assumes all hydrogen is converted to water. Needs to be an input at some point

    m_dot_small_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_small_pipe
    m_dot_large_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_large_pipe
    m_dot_medium_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_medium_pipe

    outlet_pressure_fuelcell_bar = 2
    deltaP_small_pipe_bar = 0.01
    deltaP_medium_pipe_bar = 0.05
    deltaP_large_pipe_bar = 0.05
    outlet_pressure_small_pipe_bar = outlet_pressure_fuelcell_bar - deltaP_small_pipe_bar
    outlet_pressure_medium_pipe_bar = outlet_pressure_small_pipe_bar - deltaP_medium_pipe_bar
    outlet_pressure_large_pipe_bar = outlet_pressure_medium_pipe_bar - deltaP_large_pipe_bar

    small_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(small_pipe_length_m,m_dot_small_pipe_kgpsec,outlet_pressure_fuelcell_bar,outlet_pressure_small_pipe_bar,1000,0.005)
    medium_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(medium_pipe_length_m,m_dot_medium_pipe_kgpsec,outlet_pressure_small_pipe_bar,outlet_pressure_medium_pipe_bar,1000,0.015)
    large_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(large_pipe_length_m,m_dot_large_pipe_kgpsec,outlet_pressure_medium_pipe_bar,outlet_pressure_large_pipe_bar,1000,0.01)

    design_pressure_MPa = outlet_pressure_fuelcell_bar/10
    pipe_info_dir = 'input_data/'

    density_steel = 7840
    steel_cost_per_kg = 9.5 # SS 316, https://www.savoypipinginc.com/blog/live-stock-and-current-price.html

 # Get pipe DN and schedule
    dn_large,pipe_outer_diameter_large,schedule_minviable_large,thickness_of_schedule_large=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,large_pipe_water_diameter_min_mm,design_pressure_MPa)
    dn_medium,pipe_outer_diameter_medium,schedule_minviable_medium,thickness_of_schedule_medium=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,medium_pipe_water_diameter_min_mm,design_pressure_MPa)
    dn_small,pipe_outer_diameter_small,schedule_minviable_small,thickness_of_schedule_small=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,small_pipe_water_diameter_min_mm,design_pressure_MPa)

    # Calculate inner diameters, cross sectional area, and cost per meter
    inner_diameter_large = pipe_outer_diameter_large - 2*thickness_of_schedule_large
    inner_diameter_medium = pipe_outer_diameter_medium - 2*thickness_of_schedule_medium
    inner_diameter_small = pipe_outer_diameter_small - 2*thickness_of_schedule_small
    area_c_large = np.pi/4*((0.001*pipe_outer_diameter_large)**2 - (0.001*inner_diameter_large)**2)
    area_c_medium = np.pi/4*((0.001*pipe_outer_diameter_medium)**2 - (0.001*inner_diameter_medium)**2)
    area_c_small = np.pi/4*((0.001*pipe_outer_diameter_small)**2 - (0.001*inner_diameter_small)**2)
    cost_per_meter_large = density_steel*area_c_large*steel_cost_per_kg
    cost_per_meter_medium = density_steel*area_c_medium*steel_cost_per_kg
    cost_per_meter_small = density_steel*area_c_small*steel_cost_per_kg

    return dn_large,dn_medium,dn_small,schedule_minviable_large,schedule_minviable_medium,schedule_minviable_small,cost_per_meter_large,cost_per_meter_medium,cost_per_meter_small

def coolant_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config,pipe_names):

    # fuelcell_pipe_length_medium_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_medium_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    # fuelcell_pipe_length_large_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_large_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]*plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # fuelcell_pipe_length_small_m = plant_layout_params['fuel']['rack']['dimensions_mm'][2]*0.001
    # stacks_per_small_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    fuelcell_pipe_length_medium_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][1] - 2*config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_medium_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]

    fuelcell_pipe_length_large_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_large_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*plant_layout_params['fuelCellBuilding']['pod_grid'][0]

    fuelcell_pipe_length_small_m = plant_layout_params['fuelCellBuilding']['stack_rack_dimensions_mm'][2]*0.001
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][2]

    m_dot_coolant_per_stack_kgpsec = 0.7 # Based on preliminary estimate; should eventually be calculate d from process modeling or at least stack size and efficiency and coolant requirements
    m_dot_fcb_small_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_small_pipe
    m_dot_fcb_medium_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_medium_pipe
    m_dot_large_pipe_kgpsec = m_dot_coolant_per_stack_kgpsec*stacks_per_large_pipe

    interpad_pipe_length_large_m = (plant_layout_params['fuelCellBuilding']['offset_mm'][0] - (plant_layout_params['coolingPad']['dimensions_mm'][0]+plant_layout_params['coolingPad']['offset_mm'][0]))*0.001

    #coolingpad_pipe_length_medium_m = (plant_layout_params['cooling']['dimensions_mm'][1] - 2*plant_layout_params['cooling']['unit']['spacing_mm'][1])*0.001
    coolingpad_pipe_length_medium_m = (math.ceil(plant_layout_params['coolingPad']['dimensions_mm'][1] - 2 * plant_layout_params['coolingPad']['unit']['spacing_mm'][1]))*0.001
    #coolingpad_pipe_length_large_m = (plant_layout_params['cooling']['dimensions_mm'][0] - plant_layout_params['cooling']['unit']['spacing_mm'][0])*0.001
    coolingpad_pipe_length_large_m = (math.ceil(plant_layout_params['coolingPad']['dimensions_mm'][0] - plant_layout_params['coolingPad']['unit']['spacing_mm'][0]))*0.001
    coolingpad_pipe_length_small_m = math.ceil((plant_layout_params['coolingPad']['unit']['spacing_mm'][0]/2))*0.001

    num_coolingpad_rows = plant_layout_params['coolingPad']['grid'][0]
    m_dot_coolingpad_per_row_kgpsec = m_dot_large_pipe_kgpsec/num_coolingpad_rows # Might need to round for partial rows
    m_dot_coolingpad_per_cooler_kgpsec= m_dot_large_pipe_kgpsec/(plant_layout_params['coolingPad']['grid'][0]*plant_layout_params['coolingPad']['grid'][1])

    deltaP_fuelcell_bar = 0.2
    deltaP_fuelcell_smallpipe_bar = 0.02
    deltaP_rad_bar = 0.2
    deltaP_rad_smallpipe_bar = 0.01

    pump_inlet_pressure_bar = 1.25

    deltaP_segment_bar = 0.05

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
    steel_cost_per_kg = 9.5 # SS 316, https://www.savoypipinginc.com/blog/live-stock-and-current-price.html

    pipe_lengths = [fuelcell_pipe_length_large_m+interpad_pipe_length_large_m,fuelcell_pipe_length_medium_m,fuelcell_pipe_length_small_m,fuelcell_pipe_length_large_m+interpad_pipe_length_large_m+coolingpad_pipe_length_large_m,coolingpad_pipe_length_medium_m,coolingpad_pipe_length_small_m]
    pipe_flowrates = [m_dot_large_pipe_kgpsec,m_dot_fcb_medium_pipe_kgpsec,m_dot_fcb_small_pipe_kgpsec,m_dot_large_pipe_kgpsec,m_dot_coolingpad_per_row_kgpsec,m_dot_coolingpad_per_cooler_kgpsec]
    pipe_inlet_pressure = [fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,fuelcell_outlet_pressure_bar,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar,rad_outlet_pressure_bar]
    pipe_outlet_pressure = [pump_inlet_pressure_bar,fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,fcb_coolant_medium_inlet_pressure_bar,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar]

    pipe_diameter_min_mm = {}
    pipe_dn = {}
    pipe_outer_diameter = {}
    schedule_minviable = {}
    thickness_of_schedule = {}
    cost_per_meter = {}

    for j in range(len(pipe_names)):
        pipe_diameter_min_mm[pipe_names[j]]=25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(pipe_lengths[j],pipe_flowrates[j],pipe_inlet_pressure[j],pipe_outlet_pressure[j],1055,0.1)
        pipe_dn[pipe_names[j]],pipe_outer_diameter[pipe_names[j]],schedule_minviable[pipe_names[j]],thickness_of_schedule[pipe_names[j]] = hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,pipe_diameter_min_mm[pipe_names[j]],design_pressure_MPa)

        # Calculate inner diameters
        inner_diameter = pipe_outer_diameter[pipe_names[j]] - 2*thickness_of_schedule[pipe_names[j]]
        area_c = np.pi/4*((0.001*pipe_outer_diameter[pipe_names[j]])**2 - (0.001*inner_diameter)**2)
        cost_per_meter[pipe_names[j]] = density_steel*area_c*steel_cost_per_kg
    

    return pipe_dn,schedule_minviable,cost_per_meter


