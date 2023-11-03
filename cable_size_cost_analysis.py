# -*- coding: utf-8 -*-

import os
import numpy as np
import pandas as pd

def cable_size_cost_analysis(project_size,equipment_ratings,df_plant_measurements):

    fuelcell_stack_VDC_max = 750 # Eventually should be an input
    inverter_stack_VDC_max = 1500 # Eventually should be an input

    num_stacks_in_series = np.floor(inverter_stack_VDC_max/fuelcell_stack_VDC_max)

    voltage_system_DC = num_stacks_in_series*fuelcell_stack_VDC_max

    stacks_per_string = 192 # Eventaully needs to be an input
    
    power_per_string_kW = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*stacks_per_string
    power_system_kW = equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Unit rating (kW/unit)'].values.tolist()[0]*equipment_ratings.loc[equipment_ratings['Equipment'] == 'Fuel cell stack','Number of units'].values.tolist()[0]

    current_per_string_kA = power_per_string_kW/(voltage_system_DC/1000)
    current_system_kA = power_system_kW/(voltage_system_DC/1000)



    []