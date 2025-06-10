import pandas as pd
import helper

def get_national_datasets(paths):

    labor_data = pd.read_csv(paths['labor_data_file'])
    labor_data.set_index(['STATE'], inplace=True)

    spi_data = pd.read_excel(paths['spi_data_file'])
    spi_data = spi_data[9:]
    spi_data.columns = spi_data.iloc[0]
    spi_data.rename(columns={'WPU101704': 'spi'}, inplace=True)
    spi_data = spi_data[1:]
    spi_data['year'] = pd.to_datetime(spi_data['observation_date']).dt.year
    spi_data = spi_data[['year', 'spi']].astype(int)
    spi_data = spi_data.groupby('year').mean()
  
    cpi_data = pd.read_excel(paths['cpi_data_file'])
    cpi_data = cpi_data[9:]
    cpi_data.columns = cpi_data.iloc[0]
    cpi_data.rename(columns={'CPIAUCSL': 'cpi'}, inplace=True )
    cpi_data = cpi_data[1:]
    cpi_data['year'] = pd.to_datetime( cpi_data['observation_date'] ).dt.year
    cpi_data['month'] = pd.to_datetime( cpi_data['observation_date'] ).dt.month
    cpi_data = cpi_data[['year', 'cpi']].astype(int)
    cpi_annual_avg = cpi_data.groupby('year').mean()

    return cpi_annual_avg, spi_data, labor_data

def calculate_average_wage_by_state(state, df_labor_table, df_labor, df_state):
    df_wage = pd.DataFrame(index=['Common Laborers', 'Electricians', 'Equipment Operators'])

    # Hard-coding labor base hours for now until we can update BLS data
    df_wage.loc['Common Laborers', 'BLS Survey'] = 24  # df_labor_table.loc[state, 'Construction Laborers - 50']
    df_wage.loc['Electricians', 'BLS Survey'] = 33     # df_labor_table.loc[state, 'Electricians - 50']
    df_wage.loc['Equipment Operators', 'BLS Survey'] = 24  # df_labor_table.loc[state, 'Operating Engineers and Other Construction Equipment Operators - 50']

    df_wage['Base Hourly'] = df_wage['BLS Survey']

    # Base overhead & profit percentage
    base_ohp = (
        float(df_state.loc[state, ('Labor', 'Workers Compensation Insurance Rates')].strip('%')) / 100 +
        float(df_labor.loc['Federal and State Unemployment Cost', 'Value']) +
        float(df_labor.loc['Social Security Taxes (FICA)', 'Value']) +
        float(df_labor.loc["Builder's Risk Insurance Cost", 'Value']) +
        float(df_labor.loc['Public Liability Cost', 'Value']) +
        float(df_labor.loc['Profit', 'Value'])
    )

    df_wage['Overhead & Profit %'] = base_ohp

    # Add category-specific overheads
    df_wage.loc['Common Laborers', 'Overhead & Profit %'] += float(df_labor.loc['Common Laborers Overhead', 'Value'])
    df_wage.loc['Electricians', 'Overhead & Profit %'] += float(df_labor.loc['Electricians Overhead', 'Value'])
    df_wage.loc['Equipment Operators', 'Overhead & Profit %'] += float(df_labor.loc['Equipment Operators Overhead', 'Value'])

    # Total hourly wage calculation
    df_wage['Total Hourly'] = df_wage['Base Hourly'] * (1 + df_wage['Overhead & Profit %'])

    return df_wage


def calculate_install_cost(
    df_electrical_bos,
    df_structural_bos,
    df_utility,
    df_labor,
    df_labor_weight,
    df_state,
    state,
    project_size,
    df_labor_table
):
    # Compute state-level wage table
    df_wage = calculate_average_wage_by_state(state, df_labor_table, df_labor, df_state)

    # Combine electrical and structural BoS
    df_install = pd.concat([df_electrical_bos, df_structural_bos], axis=0, sort=False)

    # Assign utility ID
    df_install['ID'] = df_install.apply(lambda x: df_utility.loc[x.name, 'ID'], axis=1)

    # Calculate weighted labor cost per unit per hour
    df_install['Labor Cost per Unit per Hour'] = df_install['ID'].apply(
        lambda x: (
            df_labor_weight.loc['Common Laborers', x] * df_wage.loc['Common Laborers', 'Base Hourly'] +
            df_labor_weight.loc['Electricians', x] * df_wage.loc['Electricians', 'Base Hourly'] +
            df_labor_weight.loc['Equipment Operators', x] * df_wage.loc['Equipment Operators', 'Base Hourly']
        ) / df_labor_weight[x].sum()
    )

    # Compute labor costs
    df_install['Labor Cost per Unit'] = df_install['Labor Cost per Unit per Hour'] * df_install['Labor Hours']
    df_install['Labor Cost'] = df_install['Labor Cost per Unit'] * df_install['Job Quantity']

    # Normalize total install cost by project size
    install_cost = (
        df_install['Labor Cost'].sum() + df_install['Equipment Cost'].sum()
    ) / project_size

    # Export to CSV
    df_install.to_csv('Results/ldes_ebop_labor_costs.csv')

    # Optional cost breakdown output
    print("Equipment Cost", df_install['Equipment Cost'].sum(), 
          "Labor Cost", df_install['Labor Cost'].sum())

    return install_cost, df_install, df_wage



def create_cost_entry_df(cost_category_name,job_quantity,labor_hours,material_cost,equipment_cost):
    df_out = pd.DataFrame(index=[cost_category_name])
    df_out['Job Quantity']=job_quantity
    df_out['Labor Hours'] = labor_hours
    df_out['Material Cost Per Unit'] = material_cost
    df_out['Equipment Cost Per Unit'] = equipment_cost

    return df_out


def calculate_material_bare_cost(category, df_state, df_utility, state):
    material_location_factor = float(df_state.loc[state, ('Location Factor', 'Material')])/100
    material_bare_no_location = df_utility.loc[category,'Material Bare Cost']
    material_bare_cost = material_location_factor*material_bare_no_location 
    return material_bare_cost

def calculate_equipment_bare_cost(category, df_state, df_utility, state):
    equip_location_factor = float(df_state.loc[state, ('Location Factor', 'Equipment')])/100
    equip_bare_no_location = df_utility.loc[category,'Equipment Bare Cost']
    equip_bare_cost = equip_location_factor*equip_bare_no_location 
    return equip_bare_cost

def calculate_preconstruction_survey_costs(df_utility, df_inputs, df_state, df_plant_measurements, project_size, state, hist_cost_index):
    df_pre_sur = pd.DataFrame(index=['Preconstruction Surveys'])
    # if df_inputs.loc['Tracker?', A]:
    #     #NEED RAN INPUT ON NUMBERS
    #     average = 6.7*(num_modules/(3436*project_size))
    # else:
    #     average = 5.8*(num_modules/(3436*project_size))
        
    # if df_inputs.loc['Fixed Acreage ?', A]:
    #     pre_job = df_inputs.loc['Fixed Acreage ?', B]
    # else:
    #     if df_inputs.loc['Thin Film?', A]:
    #         #NEED RAN INPUT ON THE NUMBERS
    #         pre_job = average*project_size*(295/81.25*0.72/1.94)
    #     else:
    #         pre_job = average*project_size
    
    # if df_inputs.loc['Environment Saving?', A].lower()=='no':
    #     env = 1
    # elif df_inputs.loc['Environment Saving?', A].lower()=='yes - low cast':
    #     env = 1-df_inputs.loc['Environment Land Acquisition', B]
    # else:
    #     env = 1-df_inputs.loc['Environment Land Acquisition', C]
    
    plant_acreage = df_plant_measurements.loc[df_plant_measurements['Property']=='Total plant area (m2)','Value'].values.tolist()[0]*0.000247105 # convert from m2 to acres

    df_pre_sur['Job Quantity'] = plant_acreage
    df_pre_sur['Labor Hours'] = df_utility.loc['Preconstruction Surveys','Labor Hours']
    df_pre_sur['Material Cost Per Unit'] = calculate_material_bare_cost('Preconstruction Surveys', df_state, df_utility, state)*hist_cost_index
    df_pre_sur['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Preconstruction Surveys', df_state, df_utility, state)*hist_cost_index
    return df_pre_sur

def calculate_security_fencing_costs(df_utility, df_pre_sur, df_state, hist_cost_index, state):
    df_sec_fen = pd.DataFrame(index=['Security Fencing'])
    
    preconstruct_job_quant = df_pre_sur.loc['Preconstruction Surveys','Job Quantity']
    
    # Security fencing calculation based on total perimeter
    df_sec_fen['Job Quantity'] = (preconstruct_job_quant*43560.0)**(0.5)*4.0 #43560 is acre to sq ft conversion
    df_sec_fen['Labor Hours'] = df_utility.loc['Security Fencing','Labor Hours']
    df_sec_fen['Material Cost Per Unit'] = calculate_material_bare_cost('Security Fencing', df_state, df_utility, state)*hist_cost_index
    df_sec_fen['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Security Fencing', df_state, df_utility, state)*hist_cost_index
    return df_sec_fen

def calculate_om_building_costs(df_utility, df_state, hist_cost_index, state,project_size):
    om_building_cost_per_kw = 3.7
    df_om_build = pd.DataFrame(index=['O & M Building'])
    df_om_build['Job Quantity'] = 1#float(df_utility.loc['O & M Building','Job Quantity'])
    df_om_build['Labor Hours'] = 0#loat(df_utility.loc['O & M Building','Labor Hours'])
    df_om_build['Material Cost Per Unit'] = om_building_cost_per_kw*project_size#calculate_material_bare_cost('O & M Building', df_state, df_utility, state)*hist_cost_index
    df_om_build['Equipment Cost Per Unit'] = 0#calculate_equipment_bare_cost('O & M Building', df_state, df_utility, state)*hist_cost_index
    return df_om_build

def calculate_instrumentation_and_control_cost(project_size):
    instr_control_cost_per_kw = 20.3
    instr_control_total_cost = instr_control_cost_per_kw*project_size
    df_instr_control = create_cost_entry_df('Instrumentation and Control',1,0,instr_control_total_cost,0)

    return df_instr_control

def calculate_site_prep_NETL_cost(project_size):
    cost_site_prep_per_kW = 31 # Same as NGCC+CCS from NETL https://www.netl.doe.gov/projects/files/CostandPerformanceProjectionsforCoalandNaturalGasFiredPowerPlants_053123.pdf
    cost_site_prep_total = cost_site_prep_per_kW*project_size
    df_site_prep = create_cost_entry_df('Site preparation',1,0,cost_site_prep_total,0)

    return df_site_prep

def calculate_pipe_labor_cost(plant_layout_params,config,pipe_labor_hours,pipe_labor_hours_material_additives,bos_quantities_FCB_pipe,bos_quantities_coolingpad_pipe,pipe_DN,pipe_length):
    shop_field_handling_hours_per_meter = (pipe_labor_hours.loc[pipe_DN,'Shop handling (labor hours per foot)']*pipe_labor_hours_material_additives.loc[pipe_DN,'Shop handling SS additive']\
                                       + pipe_labor_hours.loc[pipe_DN,'Field handling (labor hours per foot)']*helper.m_to_ft(pipe_labor_hours_material_additives.loc[pipe_DN,'Field handling SS additive']))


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



def calculate_valves_fittings_instr_cost(paths,plant_layout_params,config,pipe_DN):

    # Important quantities
    number_of_rows = plant_layout_params['fuelCellBuilding']['pod_grid'][0]
    number_of_pods = plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]
    number_of_stacks_per_pod = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    number_of_stacks = number_of_pods*number_of_stacks_per_pod
    number_of_cooler_rows = plant_layout_params['coolingPad']['grid'][0]
    number_of_coolers = number_of_cooler_rows*plant_layout_params['coolingPad']['grid'][1]

    # Import data
    bos_cost_categories_pipe_sizes_FCB = pd.read_csv(paths['bos_cost_categories_pipe_sizes_FCB'],index_col=0)
    bos_cost_categories_pipe_sizes_coolingpad = pd.read_csv(paths['bos_cost_categories_pipe_sizes_coolingpad'],index_col=0)
    labor_hours = pd.read_csv(paths['pipe_labor_hours'],index_col=1)
    labor_hours_material_additives = pd.read_csv(paths['pipe_labor_hours_material_additives'],index_col=1)
    bos_quantities_FCB = pd.read_csv(paths['bos_quantities_FCB'],index_col=0)
    bos_quantities_coolingpad = pd.read_csv(paths['bos_quantities_coolingpad'],index_col=0)
    costs_valve_fitting_instr = pd.read_csv(paths['valve_fitting_instr'],index_col = 1)

    job_quantity_valve_fitting_instr = {}
    material_costs_valve_fitting_instr = {}
    labor_hours_valve_fitting_instr = {}
    pipe_size_dict = {}
    df_valves_fittings_instr = create_cost_entry_df([],[],[],[],[])
    for cost_category in bos_cost_categories_pipe_sizes_FCB.index.tolist():
        []
        pipe_size_dict[cost_category] = bos_cost_categories_pipe_sizes_FCB.loc[cost_category,'Pipe size']
        pipe_size = bos_cost_categories_pipe_sizes_FCB.loc[cost_category,'Pipe size']

        #job_quantity_valve_fitting_instr[cost_category] = bos_quantities_FCB.loc[cost_category,'Number per stack']*number_of_stacks+bos_quantities_FCB.loc[cost_category,'Number per pod']*number_of_pods + bos_quantities_FCB.loc[cost_category,'Number per row']*number_of_rows
        job_quantity_valve_fitting_instr[cost_category] = bos_cost_categories_pipe_sizes_FCB.loc[cost_category,'Number per stack']*number_of_stacks+bos_cost_categories_pipe_sizes_FCB.loc[cost_category,'Number per pod']*number_of_pods + bos_cost_categories_pipe_sizes_FCB.loc[cost_category,'Number per row']*number_of_rows
        material_costs_valve_fitting_instr[cost_category] = costs_valve_fitting_instr.loc[pipe_DN[pipe_size],cost_category]

        bos_quantities_FCB_component = bos_quantities_FCB.loc[bos_quantities_FCB['Cost category']==cost_category]

        fcb_labor_hours_task_category = 0
        for fcb_task_category in bos_quantities_FCB_component.index.tolist():
            fcb_labor_hours_task_category = fcb_labor_hours_task_category + \
            (bos_quantities_FCB_component.loc[fcb_task_category,'Number per stack']*number_of_stacks + bos_quantities_FCB_component.loc[fcb_task_category,'Number per pod']*number_of_pods + bos_quantities_FCB_component.loc[fcb_task_category,'Number per row']*number_of_rows)\
            *labor_hours.loc[pipe_DN[pipe_size],fcb_task_category]*(1+labor_hours_material_additives.loc[pipe_DN[pipe_size],fcb_task_category])

        labor_hours_valve_fitting_instr[cost_category] = fcb_labor_hours_task_category/(job_quantity_valve_fitting_instr[cost_category]+1e-10)#labor_hours.loc[pipe_DN[pipe_size],bos_quantities_FCB.loc[cost_category,'Task']]*(1+labor_hours_material_additives.loc[pipe_DN[pipe_size],bos_quantities_FCB.loc[cost_category,'Task']])
        df_vfi = create_cost_entry_df(cost_category,job_quantity_valve_fitting_instr[cost_category],labor_hours_valve_fitting_instr[cost_category],material_costs_valve_fitting_instr[cost_category],0)
        df_valves_fittings_instr = pd.concat([df_valves_fittings_instr,df_vfi])

    for cost_category in bos_cost_categories_pipe_sizes_coolingpad.index.tolist():
        pipe_size_dict[cost_category] = bos_cost_categories_pipe_sizes_coolingpad.loc[cost_category,'Pipe size']
        pipe_size = bos_cost_categories_pipe_sizes_coolingpad.loc[cost_category,'Pipe size']
        #job_quantity_valve_fitting_instr[cost_category] = bos_quantities_coolingpad.loc[cost_category,'Number per cooler']*number_of_coolers + bos_quantities_coolingpad.loc[cost_category,'Number per row']*number_of_cooler_rows
        job_quantity_valve_fitting_instr[cost_category] = bos_cost_categories_pipe_sizes_coolingpad.loc[cost_category,'Number per cooler']*number_of_coolers + bos_cost_categories_pipe_sizes_coolingpad.loc[cost_category,'Number per row']*number_of_cooler_rows
        material_costs_valve_fitting_instr[cost_category] = costs_valve_fitting_instr.loc[pipe_DN[pipe_size],cost_category]

        bos_quantities_coolingpad_component = bos_quantities_coolingpad.loc[bos_quantities_coolingpad['Cost category']==cost_category]
        coolingpad_labor_hours_task_category = 0
        for coolingpad_task_category in bos_quantities_coolingpad_component.index.tolist():
            []
            coolingpad_labor_hours_task_category = coolingpad_labor_hours_task_category + \
            (bos_quantities_coolingpad_component.loc[coolingpad_task_category,'Number per cooler']*number_of_coolers + bos_quantities_coolingpad_component.loc[coolingpad_task_category,'Number per row']*number_of_rows)\
            *labor_hours.loc[pipe_DN[pipe_size],coolingpad_task_category]*(1+labor_hours_material_additives.loc[pipe_DN[pipe_size],coolingpad_task_category])

        labor_hours_valve_fitting_instr[cost_category] = coolingpad_labor_hours_task_category/(job_quantity_valve_fitting_instr[cost_category]+1e-10)#labor_hours.loc[pipe_DN[pipe_size],bos_quantities_coolingpad.loc[cost_category,'Task']]*(1+labor_hours_material_additives.loc[pipe_DN[pipe_size],bos_quantities_coolingpad.loc[cost_category,'Task']])
        df_vfi = create_cost_entry_df(cost_category,job_quantity_valve_fitting_instr[cost_category],labor_hours_valve_fitting_instr[cost_category],material_costs_valve_fitting_instr[cost_category],0)
        df_valves_fittings_instr = pd.concat([df_valves_fittings_instr,df_vfi])

    return df_valves_fittings_instr,pipe_size_dict

