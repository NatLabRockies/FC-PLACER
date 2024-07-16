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


def hydrogen_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config,stack_efficiency_LHV):

    #cost_method = 'HDSAM'
    cost_method = 'Per kg'

    medium_pipe_length_m = round((plant_layout_params['fuelCellBuilding']['dimensions_mm'][1] - config['fuel']['rack']['spacing_mm'])*0.001,4)
    stacks_per_medium_pipe = 12*plant_layout_params['fuelCellBuilding']['pod_grid'][1] #changed to 12 so because there are two medium pipes per column of pods

    large_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm'])*0.001
    stacks_per_large_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*plant_layout_params['fuelCellBuilding']['pod_grid'][0]

    small_pipe_length_m = plant_layout_params['fuelCellBuilding']['stack_rack_dimensions_mm'][2]*0.001
    stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][2]

    pipe_info_dir = 'input_data/'
    steel_cost_per_kg = 9.5
    density_steel = 7840

    dn_verysmall = 8
    schedule_verysmall = 'S 5S'

    pipe_schedules = pd.read_csv(pipe_info_dir+'pipe_dimensions_metric.csv',index_col = None,header = 0)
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
        large_pipe_diameter_min_mm.append(25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(large_pipe_length_m,m_dot_large_pipe_kgpsec,inlet_pressure_large_bar,int_pressure_bar))
        medium_pipe_diameter_min_mm.append(25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(medium_pipe_length_m,m_dot_medium_pipe_kgpsec,int_pressure_bar,outlet_pressure_medium_bar))
        small_pipe_diameter_min_mm.append(25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe(small_pipe_length_m,m_dot_small_pipe_kgpsec,outlet_pressure_medium_bar,outlet_pressure_small_bar))

    # Design specifications for the pipes
    # grade = 'X52'
    # design_option = 'B'
    # location_class = 1
    # joint_factor = 1
    design_pressure_asme = inlet_pressure_large_bar/10

    

    # Economic analysis
    #steel_costs_per_kg_all_grades = pd.read_csv(pipe_info_dir+'steel_costs_per_kg.csv',index_col = None,header = 0)
    #steel_cost_per_kg = steel_costs_per_kg_all_grades.loc[steel_costs_per_kg_all_grades['Grade']==grade,'Price [$/kg]'].to_list()[0]
    # steel_cost_per_kg = 9.5
    # density_steel = 7840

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

def water_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config):

    # # medium_pipe_length_m = (plant_layout_params['fuel']['dimensions_mm'][1] - 2*plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # # stacks_per_medium_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    # # large_pipe_length_m = (plant_layout_params['fuel']['dimensions_mm'][0] - plant_layout_params['fuel']['rack']['spacing_mm'])*0.001
    # # stacks_per_large_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][0]*plant_layout_params['fuel']['rack']['grid_per_rack'][1]*plant_layout_params['fuel']['rack']['grid_per_rack'][2]*plant_layout_params['fuel']['rack']['grid_racks'][0]*plant_layout_params['fuel']['rack']['grid_racks'][1]

    # # small_pipe_length_m = plant_layout_params['fuel']['rack']['dimensions_mm'][2]*0.001
    # # stacks_per_small_pipe = plant_layout_params['fuel']['rack']['grid_per_rack'][2]

    # medium_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][1] - 2*config['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_medium_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]

    # large_pipe_length_m = (plant_layout_params['fuelCellBuilding']['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm'])*0.001
    # stacks_per_large_pipe = 24*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*plant_layout_params['fuelCellBuilding']['pod_grid'][0]

    # small_pipe_length_m = plant_layout_params['fuelCellBuilding']['stack_rack_dimensions_mm'][2]*0.001
    # stacks_per_small_pipe = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][2]

    # m_dot_per_stack_kgpsec = 0.00128 # Assumes all hydrogen is converted to water. Needs to be an input at some point

    # m_dot_small_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_small_pipe
    # m_dot_large_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_large_pipe
    # m_dot_medium_pipe_kgpsec = m_dot_per_stack_kgpsec*stacks_per_medium_pipe

    # outlet_pressure_fuelcell_bar = 2
    # deltaP_small_pipe_bar = 0.01
    # deltaP_medium_pipe_bar = 0.05
    # deltaP_large_pipe_bar = 0.05
    # outlet_pressure_small_pipe_bar = outlet_pressure_fuelcell_bar - deltaP_small_pipe_bar
    # outlet_pressure_medium_pipe_bar = outlet_pressure_small_pipe_bar - deltaP_medium_pipe_bar
    # outlet_pressure_large_pipe_bar = outlet_pressure_medium_pipe_bar - deltaP_large_pipe_bar

    # small_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(small_pipe_length_m,m_dot_small_pipe_kgpsec,outlet_pressure_fuelcell_bar,outlet_pressure_small_pipe_bar,1000,0.005)
    # medium_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(medium_pipe_length_m,m_dot_medium_pipe_kgpsec,outlet_pressure_small_pipe_bar,outlet_pressure_medium_pipe_bar,1000,0.015)
    # large_pipe_water_diameter_min_mm = 25.5*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(large_pipe_length_m,m_dot_large_pipe_kgpsec,outlet_pressure_medium_pipe_bar,outlet_pressure_large_pipe_bar,1000,0.01)

    # design_pressure_MPa = outlet_pressure_fuelcell_bar/10
    # pipe_info_dir = 'input_data/'

    # density_steel = 7840
    # steel_cost_per_kg = 9.5 # SS 316, https://www.savoypipinginc.com/blog/live-stock-and-current-price.html

    # # Get pipe DN and schedule

    # dn_large,pipe_outer_diameter_large,schedule_minviable_large,thickness_of_schedule_large=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,large_pipe_water_diameter_min_mm,design_pressure_MPa)
    # dn_medium,pipe_outer_diameter_medium,schedule_minviable_medium,thickness_of_schedule_medium=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,medium_pipe_water_diameter_min_mm,design_pressure_MPa)
    # dn_small,pipe_outer_diameter_small,schedule_minviable_small,thickness_of_schedule_small=hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,small_pipe_water_diameter_min_mm,design_pressure_MPa)

    # # Calculate inner diameters, cross sectional area, and cost per meter
    # inner_diameter_large = pipe_outer_diameter_large - 2*thickness_of_schedule_large
    # inner_diameter_medium = pipe_outer_diameter_medium - 2*thickness_of_schedule_medium
    # inner_diameter_small = pipe_outer_diameter_small - 2*thickness_of_schedule_small
    # area_c_large = np.pi/4*((0.001*pipe_outer_diameter_large)**2 - (0.001*inner_diameter_large)**2)
    # area_c_medium = np.pi/4*((0.001*pipe_outer_diameter_medium)**2 - (0.001*inner_diameter_medium)**2)
    # area_c_small = np.pi/4*((0.001*pipe_outer_diameter_small)**2 - (0.001*inner_diameter_small)**2)
    # cost_per_meter_large = density_steel*area_c_large*steel_cost_per_kg
    # cost_per_meter_medium = density_steel*area_c_medium*steel_cost_per_kg
    # cost_per_meter_small = density_steel*area_c_small*steel_cost_per_kg

    # pipe_dn = {}
    # pipe_schedule = {}
    # pipe_cost_per_meter = {}
    # pipe_dn['Water pipe (large)'] = dn_large
    # pipe_dn['Water pipe (medium)'] = dn_medium
    # pipe_dn['Water pipe (small)'] = dn_small
    # pipe_schedule['Water pipe (large)'] = schedule_minviable_large
    # pipe_schedule['Water pipe (medium)'] = schedule_minviable_medium
    # pipe_schedule['Water pipe (small)'] = schedule_minviable_small
    # pipe_cost_per_meter['Water pipe (large)'] = cost_per_meter_large
    # pipe_cost_per_meter['Water pipe (medium)'] = cost_per_meter_medium
    # pipe_cost_per_meter['Water pipe (small)'] = cost_per_meter_small

    pipe_info_dir = 'input_data/'

    density_steel = 7840
    steel_cost_per_kg = 9.5 # SS 316, https://www.savoypipinginc.com/blog/live-stock-and-current-price.html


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

    air_duct_costs_per_ft = pd.read_csv(pipe_info_dir + 'air_duct_costs_per_foot.csv',index_col = 1)
    feet_to_meter = 0.3048
    pipe_cost_per_meter['Air duct'] = air_duct_costs_per_ft.loc[pipe_dn['Air duct'],'Price [$/ft]']*feet_to_meter

    return pipe_dn,pipe_schedule,pipe_cost_per_meter

def coolant_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config,pipe_names,stack_efficiency_LHV):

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

    coolant_flowrate_kgphr_total = -211802135*stack_efficiency_LHV**3 + 433960111*stack_efficiency_LHV**2 - 305307997*stack_efficiency_LHV + 75249240
    m_dot_coolant_per_stack_kgpsec = coolant_flowrate_kgphr_total/3600/stacks_per_large_pipe

    #m_dot_coolant_per_stack_kgpsec = 0.7 # Based on preliminary estimate; should eventually be calculate d from process modeling or at least stack size and efficiency and coolant requirements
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
    #deltaP_segment_bar = 0.2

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

    pipe_lengths = [fuelcell_pipe_length_large_m+interpad_pipe_length_large_m,fuelcell_pipe_length_medium_m,fuelcell_pipe_length_small_m,0.5,fuelcell_pipe_length_large_m+interpad_pipe_length_large_m+coolingpad_pipe_length_large_m,coolingpad_pipe_length_medium_m,coolingpad_pipe_length_small_m]
    pipe_flowrates = [m_dot_large_pipe_kgpsec,m_dot_fcb_medium_pipe_kgpsec,m_dot_fcb_small_pipe_kgpsec,m_dot_coolant_per_stack_kgpsec,m_dot_large_pipe_kgpsec,m_dot_coolingpad_per_row_kgpsec,m_dot_coolingpad_per_cooler_kgpsec]
    pipe_inlet_pressure = [fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,fuelcell_outlet_pressure_bar,2,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar,rad_outlet_pressure_bar]
    pipe_outlet_pressure = [pump_inlet_pressure_bar,fcb_coolant_medium_outlet_pressure_bar,fcb_coolant_small_outlet_pressure_bar,2,fcb_coolant_medium_inlet_pressure_bar,rad_pad_medium_outlet_pressure_bar,rad_pad_small_outlet_pressure_bar]

    pipe_diameter_min_mm = {}
    pipe_dn = {}
    pipe_outer_diameter = {}
    schedule_minviable = {}
    thickness_of_schedule = {}
    cost_per_meter = {}

    pipe_schedules = pd.read_csv(pipe_info_dir+'pipe_dimensions_metric.csv',index_col = None,header = 0)

    for j in range(len(pipe_names)):
        if pipe_names[j] == 'Coolant FCB very small':
            pipe_dn[pipe_names[j]] = 15
            schedule_minviable[pipe_names[j]] = 'S 5S'
            pipe_outer_diameter[pipe_names[j]] = pipe_schedules.loc[(pipe_schedules['DN']==pipe_dn[pipe_names[j]]),'Outer diameter [mm]'].values[0]
            thickness_of_schedule[pipe_names[j]] = pipe_schedules.loc[(pipe_schedules['DN']==pipe_dn[pipe_names[j]]),schedule_minviable[pipe_names[j]]].to_list()[0]

        else:
            pipe_diameter_min_mm[pipe_names[j]]=25.4*hydrogen_steel_pipe_cost_functions.get_diameter_of_pipe_liquid(pipe_lengths[j],pipe_flowrates[j],pipe_inlet_pressure[j],pipe_outlet_pressure[j],1055,0.1)
            pipe_dn[pipe_names[j]],pipe_outer_diameter[pipe_names[j]],schedule_minviable[pipe_names[j]],thickness_of_schedule[pipe_names[j]] = hydrogen_steel_pipe_cost_functions.get_dn_schedule_of_pipe_coolant_water(pipe_info_dir,pipe_diameter_min_mm[pipe_names[j]],design_pressure_MPa)

        # Calculate inner diameters
        inner_diameter = pipe_outer_diameter[pipe_names[j]] - 2*thickness_of_schedule[pipe_names[j]]
        area_c = np.pi/4*((0.001*pipe_outer_diameter[pipe_names[j]])**2 - (0.001*inner_diameter)**2)
        cost_per_meter[pipe_names[j]] = density_steel*area_c*steel_cost_per_kg
    

    return pipe_dn,schedule_minviable,cost_per_meter

def pipe_labor_cost(project_size,df_plant_measurements,plant_layout_params,config,pipe_labor_hours,pipe_labor_hours_material_additives,bos_quantities_FCB_pipe,bos_quantities_coolingpad_pipe,pipe_name,pipe_DN,pipe_schedule,pipe_length):


    feet_to_meter = 0.3048
    shop_field_handling_hours_per_meter = (pipe_labor_hours.loc[pipe_DN,'Shop handling (labor hours per foot)']*pipe_labor_hours_material_additives.loc[pipe_DN,'Shop handling SS additive']\
                                       + pipe_labor_hours.loc[pipe_DN,'Field handling (labor hours per foot)']*pipe_labor_hours_material_additives.loc[pipe_DN,'Field handling SS additive'])/feet_to_meter


    number_of_rows = plant_layout_params['fuelCellBuilding']['pod_grid'][0]
    number_of_pods = plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]
    number_of_stacks_per_pod = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    number_of_stacks = number_of_pods*number_of_stacks_per_pod
    

    fcb_bos_total_labor_hours_pipe = 0
    for fcb_cost_category in bos_quantities_FCB_pipe.index.tolist():
        []
        fcb_bos_total_labor_hours_pipe = fcb_bos_total_labor_hours_pipe + \
            (bos_quantities_FCB_pipe.loc[fcb_cost_category,'Number per stack']*number_of_stacks+bos_quantities_FCB_pipe.loc[fcb_cost_category,'Number per pod']*number_of_pods + bos_quantities_FCB_pipe.loc[fcb_cost_category,'Number per row']*number_of_rows)\
                * pipe_labor_hours.loc[pipe_DN,fcb_cost_category]*(1+pipe_labor_hours_material_additives.loc[pipe_DN,fcb_cost_category])

    fcb_bos_total_labor_hours_pipe_per_meter = fcb_bos_total_labor_hours_pipe/pipe_length


    number_of_cooler_rows = plant_layout_params['coolingPad']['grid'][0]
    number_of_coolers = number_of_cooler_rows*plant_layout_params['coolingPad']['grid'][1]
    
    coolingpad_bos_total_labor_hours_pipe = 0
    for cp_cost_category in bos_quantities_coolingpad_pipe.index.tolist():
        []
        coolingpad_bos_total_labor_hours_pipe = coolingpad_bos_total_labor_hours_pipe +\
            (bos_quantities_coolingpad_pipe.loc[cp_cost_category,'Number per cooler']*number_of_coolers + bos_quantities_coolingpad_pipe.loc[cp_cost_category,'Number per row']*number_of_cooler_rows)\
                *pipe_labor_hours.loc[pipe_DN,cp_cost_category]*(1+pipe_labor_hours_material_additives.loc[pipe_DN,cp_cost_category])

    coolingpad_bos_total_labor_hours_per_meter = coolingpad_bos_total_labor_hours_pipe/pipe_length

    pipe_total_labor_hours_per_meter = shop_field_handling_hours_per_meter + fcb_bos_total_labor_hours_pipe_per_meter + coolingpad_bos_total_labor_hours_per_meter

    return pipe_total_labor_hours_per_meter