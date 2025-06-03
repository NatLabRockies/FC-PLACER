import pandas as pd
import os
import bop_costs as bop
#Create variables for column header strings
A = 'Value A'
B = 'Value B'
C = 'Value C'
D = 'Value D'

def get_local_datasets(labor_data_year = 2021):
    import_path = 'input_data/'
    dataset_path = import_path + 'datasets/'

    labor_data = pd.read_excel(dataset_path + 'bls_labor_database.xlsx' )
    labor_data_nat = pd.read_excel(dataset_path + 'bls_labor_database_national.xlsx' )

    labor_data.set_index(['STATE'],inplace=True)

    spi_data = pd.read_excel(dataset_path + 'WPU101704.xls')

    spi_data = spi_data[9:]
    spi_data.columns = spi_data.iloc[0]
    spi_data.rename(columns={'WPU101704':'spi'}, inplace=True)
    spi_data = spi_data[1:]
    spi_data['year'] = pd.to_datetime(spi_data['observation_date']).dt.year
    spi_data = spi_data[['year','spi']].astype(int)
    spi_data = spi_data.groupby('year').mean()

    cpi_data = pd.read_excel(dataset_path + 'CPIAUCSL.xls')
    
    cpi_data = cpi_data[9:]
    cpi_data.columns = cpi_data.iloc[0]
    cpi_data.rename(columns={'CPIAUCSL': 'cpi'}, inplace=True )
    cpi_data = cpi_data[1:]
    cpi_data['year'] = pd.to_datetime( cpi_data['observation_date'] ).dt.year
    cpi_data['month'] = pd.to_datetime( cpi_data['observation_date'] ).dt.month
    cpi_data = cpi_data[['year', 'cpi']].astype(int)
    cpi_annual_avg = cpi_data.groupby('year').mean()
  
    return cpi_annual_avg, spi_data, labor_data, labor_data_year, labor_data_nat

def calculate_oh_p_cost(df_inputs, df_install, df_utility, df_state, state, inflation, hist_cost_index, project_size, poi, df_labor_weight, df_wage, df_epc, df_trans):

    epc_min = df_epc.index[0]
    epc_max = df_epc.index[1]
    # Setting to zero while total EPC is overridden in main script
    overhead_profit_markup = 0#(project_size/1000-epc_min)*(df_epc.loc[epc_max,'Percent']-df_epc.loc[epc_min,'Percent'])/(epc_max-epc_min)+df_epc.loc[epc_min,'Percent']
    
    df_site_prep_trans, transmission_len, transmission_line_factor = site_prep_transmission(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, poi, df_trans)
    df_site_prep_trans['Material Cost'] = df_site_prep_trans['Material Cost Per Unit']*df_site_prep_trans['Job Quantity']
    df_site_prep_trans['Equipment Cost'] = df_site_prep_trans['Equipment Cost Per Unit']*df_site_prep_trans['Job Quantity']
    df_tower_found = tower_foundation_installation(transmission_len, df_inputs, transmission_line_factor)
    df_tower_struct = tower_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_tower_top = tower_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_cond_trans = conductor_cable_transmission(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_misc_trans = misc_assembly_transmission(df_utility)
    df_site_prep_dist = site_prep_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_wood_found = wood_pole_foundation_installation(df_tower_found, transmission_len)
    df_wood_struct = wood_pole_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_wood_top = wood_pole_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor)
    df_cond_dist = conductor_cable_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index)
    df_misc_dist = misc_assembly_dist(df_utility)
    df_intercon_fee = interconnection_fee(df_inputs,df_utility, df_state, state, inflation, project_size, poi)
    
    df_list = [
        df_site_prep_trans,
        df_tower_found, 
        df_tower_struct, 
        df_tower_top, 
        df_cond_trans, 
        df_misc_trans, 
        df_site_prep_dist, 
        df_wood_found, 
        df_wood_struct,
        df_wood_top,
        df_cond_dist,
        df_misc_dist,
        df_intercon_fee
    ]
    
    df_temp = pd.concat(df_list, sort=False)

    df_temp['ID'] = df_temp.apply(lambda x:df_utility.loc[x.name,'ID'], axis=1)
    df_temp['Labor Cost per Unit per Hour'] = df_temp['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Base Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Base Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Base Hourly'])/df_labor_weight[x].sum())  
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost']= df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Labor Cost per Unit per Hour']*df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Job Quantity']*df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission','Labor Hours']
    df_temp.loc['Tower: Foundation Installation', 'Labor Cost'] = 2*df_temp.loc['Tower: Foundation Installation','Labor Cost per Unit per Hour']*df_temp.loc['Tower: Foundation Installation','Job Quantity']
    df_temp.loc['Tower: Top Assembly', 'Labor Cost'] = df_temp.loc['Tower: Top Assembly','Labor Cost per Unit per Hour']*df_temp.loc['Tower: Top Assembly','Job Quantity']
    df_temp.loc['Conductor and Cable Transmission', 'Labor Cost'] = df_temp.loc['Conductor and Cable Transmission','Labor Cost per Unit per Hour']*df_temp.loc['Conductor and Cable Transmission','Job Quantity']*df_temp.loc['Conductor and Cable Transmission','Labor Hours']                                                                 
    df_temp.loc['Misc. Assembly Units Transmission', 'Labor Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Labor Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Labor Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Labor Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost'])                                                                  
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost']= df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Labor Cost per Unit per Hour']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Job Quantity']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution','Labor Hours']
    df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost'] = 2*df_temp.loc['Wood Pole: Foundation Installation','Labor Cost per Unit per Hour']*df_temp.loc['Wood Pole: Foundation Installation','Job Quantity']
    df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost'] = df_temp.loc['Wood Pole: Top Assembly','Labor Cost per Unit per Hour']*df_temp.loc['Wood Pole: Top Assembly','Job Quantity']
    df_temp.loc['Conductor and Cable Distribution', 'Labor Cost'] = df_temp.loc['Conductor and Cable Distribution','Labor Cost per Unit per Hour']*df_temp.loc['Conductor and Cable Distribution','Job Quantity']*df_temp.loc['Conductor and Cable Distribution','Labor Hours']                                                                 
    df_temp.loc['Misc. Assembly Units Distribution', 'Labor Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Labor Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost'])                                                                  
    
    
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost'] = df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost Per Unit']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Job Quantity']
    df_temp.loc['Tower: Structure Costs', 'Material Cost']= df_temp.loc['Tower: Structure Costs', 'Job Quantity']*20000
    df_temp.loc['Tower: Foundation Installation', 'Material Cost'] = df_temp.loc['Tower: Foundation Installation', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Tower: Top Assembly', 'Material Cost'] = df_temp.loc['Tower: Top Assembly', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Conductor and Cable Transmission', 'Material Cost'] = df_temp.loc['Conductor and Cable Transmission', 'Material Cost Per Unit']*df_temp.loc['Conductor and Cable Transmission', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Transmission', 'Material Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Structure Costs', 'Material Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Material Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Material Cost'])                                                                  
    
    df_temp.loc['Wood Pole: Structure Costs', 'Material Cost']= df_temp.loc['Wood Pole: Structure Costs', 'Job Quantity']*20000 
    df_temp.loc['Wood Pole: Foundation Installation', 'Material Cost'] = df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Wood Pole: Top Assembly', 'Material Cost'] = df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']*(0.5/0.11)
    df_temp.loc['Conductor and Cable Distribution', 'Material Cost'] =  df_temp.loc['Conductor and Cable Distribution', 'Material Cost Per Unit']*df_temp.loc['Conductor and Cable Distribution', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Distribution', 'Material Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Structure Costs', 'Material Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Material Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Material Cost'])                                                                  
    
    df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost'] = df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost Per Unit']*df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Job Quantity']
    df_temp.loc['Tower: Foundation Installation', 'Equipment Cost'] = df_temp.loc['Tower: Foundation Installation', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Tower: Top Assembly', 'Equipment Cost'] = df_temp.loc['Tower: Top Assembly', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost'] = df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost Per Unit']*df_temp.loc['Conductor and Cable Transmission', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Transmission', 'Equipment Cost'] = df_temp.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Transmission', 'Equipment Cost']\
                                                                     +df_temp.loc['Tower: Top Assembly', 'Equipment Cost']\
                                                                     +df_temp.loc['Tower: Foundation Installation', 'Equipment Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Equipment Cost'])                                                                  
    
    df_temp.loc['Wood Pole: Foundation Installation', 'Equipment Cost'] = df_temp.loc['Wood Pole: Foundation Installation', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Wood Pole: Top Assembly', 'Equipment Cost'] = df_temp.loc['Wood Pole: Top Assembly', 'Labor Cost']*(0.28/0.11)
    df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost'] =  df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost Per Unit']*df_temp.loc['Conductor and Cable Distribution', 'Job Quantity']
    df_temp.loc['Misc. Assembly Units Distribution', 'Equipment Cost'] = df_temp.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_temp.loc['Conductor and Cable Distribution', 'Equipment Cost']\
                                                                     +df_temp.loc['Wood Pole: Top Assembly', 'Equipment Cost']\
                                                                     +df_temp.loc['Wood Pole: Foundation Installation', 'Equipment Cost']\
                                                                     +df_temp.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Equipment Cost'])                                                                     
    df_temp['Material Cost Incl OH&P'] = df_temp['Material Cost']
    df_temp['Equipment Cost Incl OH&P'] = df_temp['Equipment Cost']
    
    df_temp.loc['Interconnection Fee Per MW', 'Material Cost'] = df_temp.loc['Interconnection Fee Per MW', 'Material Cost Per Unit']*df_temp.loc['Interconnection Fee Per MW', 'Job Quantity']
    df_temp.loc['Interconnection Fee Per MW', 'Material Cost Incl OH&P'] = (1+overhead_profit_markup)*df_temp.loc['Interconnection Fee Per MW', 'Material Cost']
    
    df_install['Material Cost Incl OH&P'] = (1+overhead_profit_markup)*df_install['Material Cost']
    df_install['Equipment Cost Incl OH&P'] = (1+overhead_profit_markup)*df_install['Equipment Cost']
    df_total_installed_cost=pd.concat([df_temp, df_install], axis=0, sort = False)
    
    df_total_installed_cost['Labor Cost Incl OH&P'] = df_total_installed_cost['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Total Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Total Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Total Hourly'])/df_labor_weight[x].sum())  

    df_total_installed_cost=df_total_installed_cost.fillna(0)
    df_total_installed_cost['Labor Cost Incl OH&P'] = df_total_installed_cost['Labor Cost Incl OH&P']*df_total_installed_cost['Job Quantity']*df_total_installed_cost['Labor Hours']
    
    df_total_installed_cost.loc['Tower: Structure Costs','Labor Cost Incl OH&P'] = (1+.33)*df_total_installed_cost.loc['Tower: Structure Costs','Labor Cost']
    df_total_installed_cost.loc['Tower: Foundation Installation','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Tower: Foundation Installation','Labor Cost']
    df_total_installed_cost.loc['Tower: Top Assembly','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Tower: Top Assembly','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Structure Costs','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Wood Pole: Structure Costs','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Foundation Installation','Labor Cost Incl OH&P'] =(1+.33)*df_total_installed_cost.loc['Wood Pole: Foundation Installation','Labor Cost']
    df_total_installed_cost.loc['Wood Pole: Top Assembly','Labor Cost Incl OH&P'] = (1+.33)*df_total_installed_cost.loc['Wood Pole: Top Assembly','Labor Cost']
    df_total_installed_cost.loc['Misc. Assembly Units Transmission', 'Labor Cost Incl OH&P'] = df_total_installed_cost.loc['Misc. Assembly Units Transmission','Job Quantity']*\
                                                                    (df_total_installed_cost.loc['Conductor and Cable Transmission', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Tower: Top Assembly', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Tower: Foundation Installation', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Cost Incl OH&P'])                                                                  
    df_total_installed_cost.loc['Misc. Assembly Units Distribution', 'Labor Cost Incl OH&P'] = df_total_installed_cost.loc['Misc. Assembly Units Distribution','Job Quantity']*\
                                                                    (df_total_installed_cost.loc['Conductor and Cable Distribution', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Wood Pole: Top Assembly', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Wood Pole: Foundation Installation', 'Labor Cost Incl OH&P']\
                                                                     +df_total_installed_cost.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Cost Incl OH&P'])                                                                  
    df_bare_cost = pd.concat([df_total_installed_cost['Material Cost'],df_total_installed_cost['Equipment Cost'],df_total_installed_cost['Labor Cost']],axis=1, sort = False)
    
    trans_dist_list = ['Site Preparation (Clearing and Grubbing) Transmission',
                       'Tower: Foundation Installation',
                       'Tower: Structure Costs',
                       'Tower: Top Assembly',
                       'Conductor and Cable Transmission',
                       'Misc. Assembly Units Transmission',
                       'Site Preparation (Clearing and Grubbing) Distribution',
                       'Wood Pole: Foundation Installation',
                       'Wood Pole: Structure Costs',
                       'Wood Pole: Top Assembly',
                       'Conductor and Cable Distribution',
                       'Misc. Assembly Units Distribution'
                      ]
    
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost'] = sum([df_bare_cost.loc[x].sum() for x in trans_dist_list])*(.1/.9)
      
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost Incl OH&P'] = (1+0.33)*df_total_installed_cost.loc['Others: engineering and commissioning', 'Labor Cost']
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Material Cost Incl OH&P']=0
    df_total_installed_cost.loc['Others: engineering and commissioning', 'Equipment Cost Incl OH&P']=0
    epc_overhead = ((df_total_installed_cost['Equipment Cost Incl OH&P'].sum()+df_total_installed_cost['Labor Cost Incl OH&P'].sum()+df_total_installed_cost['Material Cost Incl OH&P'].sum())-\
                (df_total_installed_cost['Equipment Cost'].sum()+df_total_installed_cost['Labor Cost'].sum()+df_total_installed_cost['Material Cost'].sum()))/(project_size)

    df_total_installed_cost['Total Cost (Without OH&P)'] = df_total_installed_cost['Labor Cost'] + df_total_installed_cost['Material Cost'] + df_total_installed_cost['Equipment Cost']
    df_total_installed_cost['Total Cost Incl OH&P'] = df_total_installed_cost['Labor Cost Incl OH&P'] + df_total_installed_cost['Material Cost Incl OH&P'] + df_total_installed_cost['Equipment Cost Incl OH&P']
    
    return epc_overhead, df_total_installed_cost, df_bare_cost, trans_dist_list

def calculate_install_cost(df_electrical_bos, df_structural_bos, df_utility, df_labor, df_labor_weight, df_state, state, project_size, df_inputs, df_labor_table):
    
    df_wage = calculate_average_wage_by_state(df_inputs, state, df_labor_table, df_labor, project_size, df_state)
    df_install = pd.concat([df_electrical_bos, df_structural_bos], axis=0, sort=False)
    
    df_install['ID'] = df_install.apply(lambda x:df_utility.loc[x.name,'ID'], axis=1)
    df_install['Labor Cost per Unit per Hour'] = df_install['ID'].apply(lambda x:(df_labor_weight.loc['Common Laborers', x]*df_wage.loc['Common Laborers','Base Hourly'] +\
        df_labor_weight.loc['Electricians', x]*df_wage.loc['Electricians','Base Hourly']+ \
        df_labor_weight.loc['Equipment Operators', x]*df_wage.loc['Equipment Operators','Base Hourly'])/df_labor_weight[x].sum())
        
    df_install['Labor Cost per Unit'] = df_install['Labor Cost per Unit per Hour']*df_install['Labor Hours']
    df_install['Labor Cost'] = df_install['Labor Cost per Unit']*df_install['Job Quantity']    
    
    install_cost= (df_install['Labor Cost'].sum() + df_install['Equipment Cost'].sum())/(project_size)

    df_install.to_csv('Results/ldes_bop_labor_costs.csv')
   

    # print("Project Size", project_size)
    # print("Labor Only Cost", df_install['Labor Cost'].sum()/(project_size*1000000))
    # print ("Equipment Only Cost", df_install['Equipment Cost'].sum()/(project_size*1000000))
    # print("Install Labor & Equipment", install_cost,'\n')
    print("Equipment Cost", df_install['Equipment Cost'].sum(), "Labor Cost", df_install['Labor Cost'].sum())
    return install_cost, df_install, df_wage


def calculate_average_wage_by_state(df_inputs, state, df_labor_table, df_labor, project_size, df_state):
    
    df_wage = pd.DataFrame(index=['Common Laborers', 'Electricians', 'Equipment Operators'])
    
    # Hard  coding labor base hours for now until we can update BLS data
    df_wage.loc['Common Laborers','BLS Survey']= 24#df_labor_table.loc[state, 'Construction Laborers - 50']
    df_wage.loc['Electricians','BLS Survey']= 33#df_labor_table.loc[state, 'Electricians - 50']
    df_wage.loc['Equipment Operators','BLS Survey']= 24#df_labor_table.loc[state, 'Operating Engineers and Other Construction Equipment Operators - 50']
    
    if df_inputs.loc['Improved Logistics', 'Value A']:
        save = 0.2
    else:
        save = 0
        
    #if project_size/1000<5:
    df_wage['Base Hourly'] = df_wage['BLS Survey']*(1-save)
    #elif project_size/1000>100:
    #    df_wage['Base Hourly'] = df_wage['BLS Survey']*(1-save)*0.8
    #else:
     #   df_wage['Base Hourly'] = df_wage['BLS Survey']*(1-save)*((100-project_size/1000)*(0.2/95)+0.8)
    ""
    df_wage['Overhead & Profit %'] = float(df_state.loc[state, ('Labor','Workers Compensation Insurance Rates')].strip('%'))/100 + float(df_labor.loc['Federal and State Unemployment Cost','Value']) +\
    float(df_labor.loc['Social Security Taxes (FICA)','Value']) + float(df_labor.loc["Builder's Risk Insurance Cost",'Value']) + \
    float(df_labor.loc['Public Liability Cost','Value']) + float(df_labor.loc['Profit','Value'])
    
    df_wage.loc['Common Laborers','Overhead & Profit %']= df_wage.loc['Common Laborers','Overhead & Profit %'] + float(df_labor.loc['Common Laborers Overhead','Value'])
    df_wage.loc['Electricians','Overhead & Profit %']= df_wage.loc['Electricians','Overhead & Profit %']+float(df_labor.loc['Electricians Overhead','Value'])
    df_wage.loc['Equipment Operators','Overhead & Profit %']= df_wage.loc['Equipment Operators','Overhead & Profit %'] + +float(df_labor.loc['Equipment Operators Overhead','Value'])
    
    df_wage['Total Hourly']=df_wage['Base Hourly']*(1+df_wage['Overhead & Profit %'])
    
    return df_wage


def create_cost_entry_df(cost_category_name,job_quantity,labor_hours,material_cost,equipment_cost):
    df_out = pd.DataFrame(index=[cost_category_name])
    df_out['Job Quantity']=job_quantity
    df_out['Labor Hours'] = labor_hours
    df_out['Material Cost Per Unit'] = material_cost
    df_out['Equipment Cost Per Unit'] = equipment_cost

    return df_out

def calculate_fuelcellbuilding_costs(df_plant_measurements,equipment_ratings,plant_layout_params,config):

    fuelcellbuilding_area_sqft = df_plant_measurements.loc[df_plant_measurements['Property']=='Fuel cell building area (m2)','Value'].values.tolist()[0]*10.7639
    controlbuilding_area_sqft = df_plant_measurements.loc[df_plant_measurements['Property']=='Control building area (m2)','Value'].values.tolist()[0]*10.7639



    num_stacks = equipment_ratings.loc[equipment_ratings['Equipment']=='Fuel cell stack','Number of units'].values.tolist()[0]
    n_racks = num_stacks

    df_fuelcellbuilding_foundstruc = create_cost_entry_df('Fuel cell building foundation and structure',fuelcellbuilding_area_sqft,0,200,0)
    df_fuelcellbuilding_racks = create_cost_entry_df('Fuel cell building stack racks',n_racks,0.25,300,0)
    #df_maintenance_control_building = create_cost_entry_df('Maintenance and control building',controlbuilding_area_sqft,0,200,0)
    df_h2_storage_tank = create_cost_entry_df('Forklift H2 storage tank',0,0,0,0)
    df_forklift = create_cost_entry_df('Forklift',1,0,55000,0)

    df_fuelcellbuilding = pd.concat([df_fuelcellbuilding_foundstruc,df_fuelcellbuilding_racks,df_h2_storage_tank,df_forklift],axis=0)

    return df_fuelcellbuilding

def calculate_material_bare_cost(description, df_state, df_utility, state):
    material_location_factor = float(df_state.loc[state, ('Location Factor', 'Material')])/100
    material_bare_no_location = df_utility.loc[description,'Material Bare Cost']
    material_bare_cost = material_location_factor*material_bare_no_location 
    return material_bare_cost

def calculate_equipment_bare_cost(description, df_state, df_utility, state):
    equip_location_factor = float(df_state.loc[state, ('Location Factor', 'Equipment')])/100
    equip_bare_no_location = df_utility.loc[description,'Equipment Bare Cost']
    equip_bare_cost = equip_location_factor*equip_bare_no_location 
    return equip_bare_cost

def generate_preconstruction_survey_costs(df_utility, df_inputs, df_state, df_plant_measurements, project_size, state, hist_cost_index):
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

def generate_access_roads_and_parking_costs(df_utility, df_state, project_size, state, hist_cost_index, df_pre_sur):
    df_acc_roa = pd.DataFrame(index=['Access Roads and Parking'])
    # Assumes a certain percentage dedicated to access roads and parking; could refine further in the future. Probalby would be appropriate for fuel cell system
    # becaue fuel cell system does not take up as much land
    #if project_size<5:
    average = 0.05
    #elif project_size>100:
    #    average = 0.01
    #else:
    #    average = (100.0-project_size)*0.04/95+0.01
    
    preconstruct_job_quant = df_pre_sur.loc['Preconstruction Surveys','Job Quantity']
    
    #NEED RAN INPUT ON NUMBER
    df_acc_roa['Job Quantity'] = preconstruct_job_quant*average*4840.0 # Acres to square yards conversion
    df_acc_roa['Labor Hours'] = df_utility.loc['Access Roads and Parking','Labor Hours']
    df_acc_roa['Material Cost Per Unit'] = calculate_material_bare_cost('Access Roads and Parking', df_state, df_utility, state)*hist_cost_index
    df_acc_roa['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Access Roads and Parking', df_state, df_utility, state)*hist_cost_index
    
    return df_acc_roa

def generate_security_fencing_costs(df_utility, df_pre_sur, df_state, hist_cost_index, state):
    df_sec_fen = pd.DataFrame(index=['Security Fencing'])
    
    preconstruct_job_quant = df_pre_sur.loc['Preconstruction Surveys','Job Quantity']
    
    # Security fencing calculation based on total perimeter
    df_sec_fen['Job Quantity'] = (preconstruct_job_quant*43560.0)**(0.5)*4.0 #43560 is acre to sq ft conversion
    df_sec_fen['Labor Hours'] = df_utility.loc['Security Fencing','Labor Hours']
    df_sec_fen['Material Cost Per Unit'] = calculate_material_bare_cost('Security Fencing', df_state, df_utility, state)*hist_cost_index
    df_sec_fen['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Security Fencing', df_state, df_utility, state)*hist_cost_index
    return df_sec_fen

def generate_temp_office_costs(df_utility, df_state, hist_cost_index, state):
    df_tem_off = pd.DataFrame(index=['Temporary Office'])
    df_tem_off['Job Quantity'] = float(df_utility.loc['Temporary Office','Job Quantity'])
    df_tem_off['Labor Hours'] = float(df_utility.loc['Temporary Office','Labor Hours'])
    df_tem_off['Material Cost Per Unit'] = calculate_material_bare_cost('Temporary Office', df_state, df_utility, state)*hist_cost_index
    df_tem_off['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Temporary Office', df_state, df_utility, state)*hist_cost_index
    return df_tem_off

def generate_storage_box_costs(df_utility, df_state, hist_cost_index, state, project_size):
    df_sto_box = pd.DataFrame(index=['Storage Box'])
    #if project_size<5:
    average = 3.0
    #elif project_size>100:
    #    average = 1.0
    #else:
    #    average = (100.0-project_size)*2.0/95.0+1.0
        
    #Need to revise for fuel cells   
    df_sto_box['Job Quantity'] = 100#(num_modules/3436.43)*average
    df_sto_box['Labor Hours'] = df_utility.loc['Storage Box','Labor Hours']
    df_sto_box['Material Cost Per Unit'] = calculate_material_bare_cost('Storage Box', df_state, df_utility, state)*hist_cost_index
    df_sto_box['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Storage Box', df_state, df_utility, state)*hist_cost_index
    return df_sto_box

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

def calculate_site_prep_cost(df_inputs, df_utility, df_state, hist_cost_index, state, df_pre_sur):
    #### STILL NEEDS WORK WITH THE 600,1500 V thing
    df_site_prep = pd.DataFrame(index=['Site Preparation (Geotechnical Investigation)','Site Preparation (Clearing and Grubbing)',
                                      'Site Preparation (Soil Stripping and stockpiling)', 'Site Preparation (Grading)','Site Preparation (Compaction)'])
    acre = df_pre_sur.loc['Preconstruction Surveys','Job Quantity']
    avg = 1.0
    if df_inputs.loc['Environment Saving?', A].lower()=='no':
        env = acre*avg
    elif df_inputs.loc['Environment Saving?', A].lower()=='yes - low cast':
        env = acre*avg*(1.0-df_inputs.loc['Environment Land Acquisition', B])
    else:
        env = acre*avg*(1.0-df_inputs.loc['Environment Land Acquisition', C])
        
    # Can probably remove a lot of this stuff eventually
    combiner_box = 0#df_inv_calc.loc[('Combiner Box', 'Combiner box #'),'SC 2500']/df_inv_calc.loc[('Combiner Box', 'Combiner box #'),'720CP-US']-1


    if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?',A]=="TRUE":
        df_site_prep.loc['Site Preparation (Geotechnical Investigation)','Job Quantity'] = env*(df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B])
        df_site_prep.loc['Site Preparation (Clearing and Grubbing)','Job Quantity'] = env*(df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B])
        if df_inputs.loc['System VDC',A] == 1000.0:
            df_site_prep.loc['Site Preparation (Soil Stripping and stockpiling)','Job Quantity'] = env*0.2*4840.0*1
            df_site_prep.loc['Site Preparation (Grading)','Job Quantity'] = env*4840
            df_site_prep.loc['Site Preparation (Compaction)','Job Quantity'] = env*0.23*4840
        else:
            df_site_prep.loc['Site Preparation (Soil Stripping and stockpiling)','Job Quantity'] = env*0.2*4840.0*(df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B])
            df_site_prep.loc['Site Preparation (Grading)','Job Quantity'] = env*4840.0*(df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B])
            df_site_prep.loc['Site Preparation (Compaction)','Job Quantity'] = env*0.23*4840.0*(df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', B])
    else:
        df_site_prep.loc['Site Preparation (Geotechnical Investigation)','Job Quantity'] = env
        df_site_prep.loc['Site Preparation (Clearing and Grubbing)','Job Quantity'] = env
        if df_inputs.loc['System VDC',A] == 1000.0:
            df_site_prep.loc['Site Preparation (Soil Stripping and stockpiling)','Job Quantity'] = env*0.2*4840.0
            df_site_prep.loc['Site Preparation (Grading)','Job Quantity'] = env*4840.0
            df_site_prep.loc['Site Preparation (Compaction)','Job Quantity'] = env*0.23*4840
        else:
            df_site_prep.loc['Site Preparation (Soil Stripping and stockpiling)','Job Quantity'] = env*0.2*4840.0*(1+combiner_box)
            df_site_prep.loc['Site Preparation (Grading)','Job Quantity'] = env*4840.0*(1+combiner_box)
            df_site_prep.loc['Site Preparation (Compaction)','Job Quantity'] = env*0.23*4840.0*(1+combiner_box)
    
    df_site_prep['Labor Hours'] = df_site_prep.apply(lambda x:df_utility.loc[x.name,'Labor Hours'], axis=1)
    df_site_prep['Material Cost Per Unit'] = df_site_prep.apply(lambda x:calculate_material_bare_cost(x.name, df_state, df_utility, state)*hist_cost_index, axis=1)
    df_site_prep['Equipment Cost Per Unit'] = df_site_prep.apply(lambda x:calculate_equipment_bare_cost(x.name, df_state, df_utility, state)*hist_cost_index, axis=1)
    
    return df_site_prep

def calculate_site_prep_NETL_cost(project_size):
    cost_site_prep_per_kW = 31 # Same as NGCC+CCS from NETL https://www.netl.doe.gov/projects/files/CostandPerformanceProjectionsforCoalandNaturalGasFiredPowerPlants_053123.pdf
    cost_site_prep_total = cost_site_prep_per_kW*project_size
    df_site_prep = create_cost_entry_df('Site preparation',1,0,cost_site_prep_total,0)

    return df_site_prep

def foundation_inverter_cooling(df_utility, project_size, df_inputs, df_plant_measurements, df_state, hist_cost_index, state):
    #inverter_1000 = df_inv_calc.loc[('Inverter', 'Inverter #'),'720CP-US']/df_inv_calc.loc[('Inverter', 'Inverter #'),'500CP-US 600V']-1
    #inverter_1500 = df_inv_calc.loc[('Inverter', 'Inverter #'),'SC 2500']/df_inv_calc.loc[('Inverter', 'Inverter #'),'500CP-US 600V']-1

    #inverter_pad_area_sqft = df_plant_measurements.loc[df_plant_measurements['Property']=='Inverter pad area (m2)','Value'].values.tolist()[0]*10.7639 # Conversion from sqm to sqft
    cooling_pad_area_sqft = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad area (m2)','Value'].values.tolist()[0]*10.7639 # Converesion from sqm to sqft

    df_fou_inv = pd.DataFrame(index=['Foundation for inverters and coolers'])
    # if df_inputs.loc['System VDC',A] == 600.0:
    #     df_fou_inv['Job Quantity'] = project_size/1.2*100+1000
    # elif df_inputs.loc['System VDC',A] == 1000.0:
    #     df_fou_inv['Job Quantity'] = project_size/1.2*100*(1.0+inverter_1000)+1000.0
    # else:
    #     df_fou_inv['Job Quantity'] = project_size/1.2*100*(1.0+inverter_1500)+1000.0

    df_fou_inv['Job Quantity'] = cooling_pad_area_sqft
    df_fou_inv['Labor Hours'] = df_utility.loc['Foundation for inverters and coolers','Labor Hours']
    df_fou_inv['Material Cost Per Unit'] = calculate_material_bare_cost('Foundation for inverters and coolers', df_state, df_utility, state)*hist_cost_index
    df_fou_inv['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Foundation for inverters and coolers', df_state, df_utility, state)*hist_cost_index
    
    return df_fou_inv
def pipe_labor_cost(project_size,df_plant_measurements,plant_layout_params,config,pipe_labor_hours,pipe_labor_hours_material_additives,bos_quantities_FCB_pipe,bos_quantities_coolingpad_pipe,pipe_name,pipe_DN,pipe_schedule,pipe_length):


    q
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

def trenches(df_utility,project_size, df_inputs, df_plant_measurements, plant_layout_params, df_state, hist_cost_index, state):
    # string_1000 = df_inv_calc.loc[('Strings', 'String #'),'720CP-US']/df_inv_calc.loc[('Strings', 'String #'),'500CP-US 600V']-1
    # string_1500 = df_inv_calc.loc[('Strings', 'String #'),'SC 2500']/df_inv_calc.loc[('Strings', 'String #'),'500CP-US 600V']-1
    df_trenches = pd.DataFrame(index=['Trenches'])
    
    # if project_size<5:
    #     average = 5000.0
    # elif project_size>100:
    #     average = 2000.0
    # else:
    #     average = (100.0-project_size)*3000.0/95.0+2000.0
    
    # if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?',A]:        
    #     if df_inputs.loc['System VDC',A] == 600.0:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43*(0.25/0.67)
    #     elif df_inputs.loc['System VDC',A] == 1000.0:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43*(0.25/0.67)*(1+string_1000)
    #     else:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43*(0.25/0.67)*(1+string_1500)
    # else:
    #     if df_inputs.loc['System VDC',A] == 600.0:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43
    #     elif df_inputs.loc['System VDC',A] == 1000.0:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43*(1+string_1000)
    #     else:
    #         df_trenches['Job Quantity'] = average*num_modules/3426.43*(1+string_1500)
    
    # Only AC cables are buried
    cable_trench_length_ft = df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (big) total length (m)','Value'].values.tolist()[0]*3.28084\
                                 + df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (medium) total length (m)','Value'].values.tolist()[0]*3.28084\
                                 + df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable (small) total length (m)','Value'].values.tolist()[0]*3.28084\
                                 #+ df_plant_measurements.loc[df_plant_measurements['Property']=='AC cable length (big) between inverter pad and substation (m)','Value'].values.tolist()[0]*3.28084
    
    cooling_pad_pipe_trench_length_ft = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad medium pipe total length (m)','Value'].values.tolist()[0]*3.28084\
                               +  2*df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad large pipe length (one side) (m)','Value'].values.tolist()[0]*3.28084\
                               +  2*plant_layout_params['general']['pad']['spacing_mm']/1000*3.28084


    FCB_pipe_trench_length_ft = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0]*3.28084\
                              + 2*df_plant_measurements.loc[df_plant_measurements['Property']=='FCB large pipe length (one side) (m)','Value'].values.tolist()[0]*3.28084\

    # Hydrogen delivery pipe
    h2_delivery_pipe_trench_length_ft = df_plant_measurements.loc[df_plant_measurements['Property']=='Large pipe for hydrogen supply to system total length (m)','Value'].values.tolist()[0]*3.28084\

    # Probably need to add other trenches as well

    df_trenches['Job Quantity']=cable_trench_length_ft + cooling_pad_pipe_trench_length_ft + h2_delivery_pipe_trench_length_ft+ FCB_pipe_trench_length_ft
    df_trenches['Labor Hours'] = df_utility.loc['Trenches','Labor Hours']
    df_trenches['Material Cost Per Unit'] = calculate_material_bare_cost('Trenches', df_state, df_utility, state)*hist_cost_index
    df_trenches['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Trenches', df_state, df_utility, state)*hist_cost_index
    
    return df_trenches

def piping(df_utility,project_size, df_inputs, df_plant_measurements,plant_layout_params, config,df_state, hist_cost_index, state,stack_efficiency_LHV):

    # Hydrogen piping costs
    hydrogen_pipe_names = ['Hydrogen pipe (very small)','Hydrogen pipe (small)','Hydrogen pipe (medium)','Hydrogen pipe (large)']

    h2_intermediate_pressure_bar_mincost,hydrogen_pipe_dn,hydrogen_pipe_schedule,hydrogen_pipe_cost_per_meter = bop.hydrogen_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config,stack_efficiency_LHV)

    small_pipe_length_m = 0.5

    hydrogen_pipe_lengths_by_size_m = {}
    #hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)'] = small_pipe_length_m*plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)'] = small_pipe_length_m*plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (small)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small hydrogen pipe total length (m)','Value'].values.tolist()[0]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (medium)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium hydrogen pipe total length (m)','Value'].values.tolist()[0]
    hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (large)'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB large pipe length (one side) (m)','Value'].values.tolist()[0]

    # Water extraction piping
    water_air_pipe_names = ['Water pipe (medium)','Air pipe (small)','Air duct']
   
    water_air_pipe_dn,water_air_pipe_schedule,water_air_pipe_cost_per_m = bop.water_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config)

    water_air_pipe_lengths_by_size_m = {}
    water_air_pipe_lengths_by_size_m['Air pipe (small)'] = hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (very small)']
    water_air_pipe_lengths_by_size_m['Air duct'] = (plant_layout_params['pipes']['fcb_smallpipe_length_onerun_m']+2)*plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*3
    water_air_pipe_lengths_by_size_m['Water pipe (medium)'] = hydrogen_pipe_lengths_by_size_m['Hydrogen pipe (medium)']


    # Coolant piping costs
    coolant_pipe_names = ['Coolant interpad-FCB large','Coolant FCB medium','Coolant FCB small','Coolant FCB very small','Coolant radpad-interpad-FCB large','Coolant radpad medium','Coolant radpad small']
    coolant_pipe_lengths = {}

    coolant_pipe_lengths['Coolant radpad-interpad-FCB large'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB large pipe length (one side) (m)','Value'].values.tolist()[0]\
                                + df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad large pipe length (one side) (m)','Value'].values.tolist()[0]\
                                #+ plant_layout_params['general']['pad']['spacing_mm']/1000 # Not needed because cooling pad pipe includes this spacing
    coolant_pipe_lengths['Coolant FCB medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB medium coolant pipe total length (m)','Value'].values.tolist()[0]
    coolant_pipe_lengths['Coolant FCB small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='FCB small coolant pipe total length (m)','Value'].values.tolist()[0] # x 2 to account for both hot and cold
    coolant_pipe_lengths['Coolant FCB very small'] = 2*small_pipe_length_m*plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]*config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2] # x 2 to account for both hot and cold
    coolant_pipe_lengths['Coolant interpad-FCB large'] = coolant_pipe_lengths['Coolant radpad-interpad-FCB large']
    coolant_pipe_lengths['Coolant radpad medium'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad medium pipe total length (m)','Value'].values.tolist()[0]
    coolant_pipe_lengths['Coolant radpad small'] = df_plant_measurements.loc[df_plant_measurements['Property']=='Cooling pad small pipe total length (m)','Value'].values.tolist()[0]

    coolant_pipe_dn,coolant_pipe_schedule,coolant_pipe_cost_per_m = bop.coolant_steel_pipeline_cost_analysis(project_size,df_plant_measurements,plant_layout_params,config,coolant_pipe_names,stack_efficiency_LHV)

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

    pipe_labor_hours = pd.read_csv('input_data/labor_hours/labor_hours.csv',index_col=1)
    pipe_labor_hours_material_additives = pd.read_csv('input_data/labor_hours/labor_hours_material_additives.csv',index_col=1)
    bos_quantities_FCB = pd.read_csv('input_data/labor_hours/bos_quantities_FCB.csv',index_col=0)
    bos_quantities_coolingpad = pd.read_csv('input_data/labor_hours/bos_quantities_coolingpad.csv',index_col=0)

    pipe_labor_hours_per_m = {}
    df_piping = create_cost_entry_df([],[],[],[],[])
    for pipe_name in pipe_names:
        bos_quantities_FCB_pipe = bos_quantities_FCB.loc[bos_quantities_FCB['Cost category']==pipe_name]
        bos_quantities_coolingpad_pipe = bos_quantities_coolingpad.loc[bos_quantities_coolingpad['Cost category']==pipe_name]

        pipe_labor_hours_per_m[pipe_name] = bop.pipe_labor_cost(project_size,df_plant_measurements,plant_layout_params,config,\
            pipe_labor_hours,pipe_labor_hours_material_additives,bos_quantities_FCB_pipe,bos_quantities_coolingpad_pipe,pipe_name,pipe_dn[pipe_name],pipe_schedule[pipe_name],pipe_lengths_m[pipe_name])

        pipe_df_pipe = create_cost_entry_df(pipe_name,pipe_lengths_m[pipe_name],pipe_labor_hours_per_m[pipe_name],pipe_cost_per_m[pipe_name],calculate_equipment_bare_cost(pipe_name, df_state, df_utility, state)*hist_cost_index)
        df_piping = pd.concat([df_piping,pipe_df_pipe])
    
    return df_piping,pipe_dn,pipe_schedule,pipe_lengths_m,pipe_cost_per_m

def valves_fittings_instr(df_plant_measurements,equipment_ratings,plant_layout_params,config,pipe_DN,df_utility,df_state, hist_cost_index, state):

    # Important quantities
    number_of_rows = plant_layout_params['fuelCellBuilding']['pod_grid'][0]
    number_of_pods = plant_layout_params['fuelCellBuilding']['pod_grid'][0]*plant_layout_params['fuelCellBuilding']['pod_grid'][1]
    number_of_stacks_per_pod = config['fuel']['podrack']['grid_per_pod'][0]*config['fuel']['podrack']['grid_per_pod'][1]*config['fuel']['podrack']['grid_per_pod'][2]
    number_of_stacks = number_of_pods*number_of_stacks_per_pod
    number_of_cooler_rows = plant_layout_params['coolingPad']['grid'][0]
    number_of_coolers = number_of_cooler_rows*plant_layout_params['coolingPad']['grid'][1]

    # Import data
    bos_cost_categories_pipe_sizes_FCB = pd.read_csv('input_data/labor_hours/bos_cost_categories_pipe_size_FCB.csv',index_col=0)
    bos_cost_categories_pipe_sizes_coolingpad = pd.read_csv('input_data/labor_hours/bos_cost_categories_pipe_size_coolingpad.csv',index_col=0)
    labor_hours = pd.read_csv('input_data/labor_hours/labor_hours.csv',index_col=1)
    labor_hours_material_additives = pd.read_csv('input_data/labor_hours/labor_hours_material_additives.csv',index_col=1)
    bos_quantities_FCB = pd.read_csv('input_data/labor_hours/bos_quantities_FCB.csv',index_col=0)
    bos_quantities_coolingpad = pd.read_csv('input_data/labor_hours/bos_quantities_coolingpad.csv',index_col=0)
    costs_valve_fitting_instr = pd.read_csv('input_data/valve_fitting_instr_costs_bypipesize.csv',index_col = 1)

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

############ ELECTRICAL ############

def conduit_wiring(df_plant_measurements, plant_layout_params, project_size,equipment_ratings,df_utility, hist_cost_index, df_state, state, size_factor):
        
    cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m = bop.compute_cable_sizing_and_costs(project_size,equipment_ratings,df_plant_measurements,plant_layout_params)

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
    df_FCB_cabling_dc_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC cabling (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium cables
    df_FCB_cabling_dc_medium = pd.DataFrame(index=['Fuel cell building DC cabling (medium)'])
    df_FCB_cabling_dc_medium['Job Quantity'] = cabling_lengths['DC Medium'] # meters
    df_FCB_cabling_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC cabling (medium)', 'Labor Hours']
    df_FCB_cabling_dc_medium['Material Cost Per Unit'] = cost_conductors_per_m['DC Medium']
    df_FCB_cabling_dc_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC cabling (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC small cables
    df_FCB_cabling_ac_small = pd.DataFrame(index=['Fuel cell building AC cabling (small)'])
    df_FCB_cabling_ac_small['Job Quantity'] = cabling_lengths['AC Small'] # meters
    df_FCB_cabling_ac_small['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (small)', 'Labor Hours']
    df_FCB_cabling_ac_small['Material Cost Per Unit'] = cost_conductors_per_m['AC Small']
    df_FCB_cabling_ac_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC cabling (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC medium cables
    df_FCB_cabling_ac_medium = pd.DataFrame(index=['Fuel cell building AC cabling (medium)'])
    df_FCB_cabling_ac_medium['Job Quantity'] = cabling_lengths['AC Medium'] # meters
    df_FCB_cabling_ac_medium['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (medium)', 'Labor Hours']
    df_FCB_cabling_ac_medium['Material Cost Per Unit'] = cost_conductors_per_m['AC Medium']
    df_FCB_cabling_ac_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC cabling (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC large cables
    df_FCB_cabling_ac_large = pd.DataFrame(index=['Fuel cell building AC cabling (large)'])
    df_FCB_cabling_ac_large['Job Quantity'] = cabling_lengths['AC Large'] # meters
    df_FCB_cabling_ac_large['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (large)', 'Labor Hours']
    df_FCB_cabling_ac_large['Material Cost Per Unit'] = cost_conductors_per_m['AC Large']
    df_FCB_cabling_ac_large['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC cabling (large)', df_state, df_utility, state)*hist_cost_index

    # Bulk cabling between FCB and inverterpad and between inverterpad and substation. Weighted average cost
    df_AC_cabling_FCB_substation = pd.DataFrame(index=['FCB-substation bulk cabling'])
    df_AC_cabling_FCB_substation['Job Quantity'] = 8 # meters
    df_AC_cabling_FCB_substation['Labor Hours'] = df_utility.loc['FCB-substation bulk cabling', 'Labor Hours']
    df_AC_cabling_FCB_substation['Material Cost Per Unit'] = cost_conductors_per_m['AC Large']
    df_AC_cabling_FCB_substation['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('FCB-substation bulk cabling', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small conduit
    df_FCB_conduit_dc_small = pd.DataFrame(index=['Fuel cell building DC conduit (small)'])
    df_FCB_conduit_dc_small['Job Quantity'] = conduit_lengths['DC Small'] # meters
    df_FCB_conduit_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC conduit (small)', 'Labor Hours']
    df_FCB_conduit_dc_small['Material Cost Per Unit'] = cost_conduit_per_m['DC Small']
    df_FCB_conduit_dc_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC conduit (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small conduit
    df_FCB_conduit_dc_medium = pd.DataFrame(index=['Fuel cell building DC conduit (medium)'])
    df_FCB_conduit_dc_medium['Job Quantity'] = conduit_lengths['DC Medium'] # meters
    df_FCB_conduit_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC conduit (medium)', 'Labor Hours']
    df_FCB_conduit_dc_medium['Material Cost Per Unit'] = cost_conduit_per_m['DC Medium']
    df_FCB_conduit_dc_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC conduit (medium)', df_state, df_utility, state)*hist_cost_index

    df_cond_wire = pd.concat([df_FCB_cabling_dc_small,df_FCB_cabling_dc_medium,df_FCB_cabling_ac_small,df_FCB_cabling_ac_medium,df_FCB_cabling_ac_large,df_AC_cabling_FCB_substation,df_FCB_conduit_dc_small,df_FCB_conduit_dc_medium],axis=0)
    
    return df_cond_wire,df_cable_design

def grounding_cable(df_plant_measurements, plant_layout_params, project_size,equipment_ratings,df_utility, hist_cost_index, df_state, state, size_factor):
    #df_ground = df_cond_wire#['Job Quantity']

    # Use same code as cable size cost analysis primarily to get ground cable gauge; lengths are slightly different
    ground_cable_gauge,ground_number_of_cables,ground_conduit_trade_size,ground_number_of_conduit,ground_cost_conductors_per_m,ground_cost_conduit_per_m = bop.compute_cable_sizing_and_costs(project_size,equipment_ratings,df_plant_measurements,plant_layout_params)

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
    df_FCB_grounding_dc_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC grounding (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium cables
    df_FCB_grounding_dc_medium = pd.DataFrame(index=['Fuel cell building DC grounding (medium)'])
    df_FCB_grounding_dc_medium['Job Quantity'] = ground_cabling_lengths['DC Medium'] # meters
    df_FCB_grounding_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC cabling (medium)', 'Labor Hours']
    df_FCB_grounding_dc_medium['Material Cost Per Unit'] = ground_cost_conductors_per_m['DC Medium']
    df_FCB_grounding_dc_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC grounding (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC small cables
    df_FCB_grounding_ac_small = pd.DataFrame(index=['Fuel cell building AC grounding (small)'])
    df_FCB_grounding_ac_small['Job Quantity'] = ground_cabling_lengths['AC Small']  # meters
    df_FCB_grounding_ac_small['Labor Hours'] = df_utility.loc['Fuel cell building AC grounding (small)', 'Labor Hours']
    df_FCB_grounding_ac_small['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Small']
    df_FCB_grounding_ac_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC grounding (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC medium cables
    df_FCB_grounding_ac_medium = pd.DataFrame(index=['Fuel cell building AC grounding (medium)'])
    df_FCB_grounding_ac_medium['Job Quantity'] = ground_cabling_lengths['AC Medium'] # meters
    df_FCB_grounding_ac_medium['Labor Hours'] = df_utility.loc['Fuel cell building AC grounding (medium)', 'Labor Hours']
    df_FCB_grounding_ac_medium['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Medium']
    df_FCB_grounding_ac_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC grounding (medium)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building AC large cables
    df_FCB_grounding_ac_large = pd.DataFrame(index=['Fuel cell building AC grounding (large)'])
    df_FCB_grounding_ac_large['Job Quantity'] = ground_cabling_lengths['AC Large']  # meters
    df_FCB_grounding_ac_large['Labor Hours'] = df_utility.loc['Fuel cell building AC cabling (large)', 'Labor Hours']
    df_FCB_grounding_ac_large['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Large']
    df_FCB_grounding_ac_large['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building AC grounding (large)', df_state, df_utility, state)*hist_cost_index

    # Bulk cabling between FCB and inverterpad and between inverterpad and substation. Weighted average cost
    df_AC_grounding_FCB_substation = pd.DataFrame(index=['FCB-substation bulk grounding'])
    df_AC_grounding_FCB_substation['Job Quantity'] = 8 # meters
    df_AC_grounding_FCB_substation['Labor Hours'] = df_utility.loc['FCB-substation bulk grounding', 'Labor Hours']
    df_AC_grounding_FCB_substation['Material Cost Per Unit'] = ground_cost_conductors_per_m['AC Large']
    df_AC_grounding_FCB_substation['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('FCB-substation bulk grounding', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC small ground conduit
    df_FCB_grounding_conduit_dc_small = pd.DataFrame(index=['Fuel cell building DC grounding conduit (small)'])
    df_FCB_grounding_conduit_dc_small['Job Quantity'] = ground_conduit_lengths['DC Small'] # meters
    df_FCB_grounding_conduit_dc_small['Labor Hours'] = df_utility.loc['Fuel cell building DC grounding conduit (small)', 'Labor Hours']
    df_FCB_grounding_conduit_dc_small['Material Cost Per Unit'] = ground_cost_conduit_per_m['DC Small']
    df_FCB_grounding_conduit_dc_small['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC grounding conduit (small)', df_state, df_utility, state)*hist_cost_index

    # Fuel cell building DC medium ground conduit
    df_FCB_grounding_conduit_dc_medium = pd.DataFrame(index=['Fuel cell building DC grounding conduit (medium)'])
    df_FCB_grounding_conduit_dc_medium['Job Quantity'] =ground_conduit_lengths['DC Medium'] # meters
    df_FCB_grounding_conduit_dc_medium['Labor Hours'] = df_utility.loc['Fuel cell building DC grounding conduit (medium)', 'Labor Hours']
    df_FCB_grounding_conduit_dc_medium['Material Cost Per Unit'] = ground_cost_conduit_per_m['DC Medium']
    df_FCB_grounding_conduit_dc_medium['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Fuel cell building DC grounding conduit (medium)', df_state, df_utility, state)*hist_cost_index

    #df_ground = pd.concat([df_FCB_grounding_dc_small,df_FCB_grounding_dc_medium,df_FCB_grounding_ac_small,df_FCB_grounding_ac_medium,df_FCB_grounding_ac_large,df_AC_grounding_FCB_substation],axis=0)
    df_ground = pd.concat([df_FCB_grounding_dc_small,df_FCB_grounding_dc_medium,df_FCB_grounding_conduit_dc_small,df_FCB_grounding_conduit_dc_medium],axis=0)

    return df_ground,df_ground_cable_design

def junction_box(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, size_factor):
    df_junc = pd.DataFrame(index=['Junction/Combiner Boxes'])

    # inverter_1000 = df_inv_calc.loc[('Combiner Box','Combiner box #'),'720CP-US']/df_inv_calc.loc[('Combiner Box','Combiner box #'),'500CP-US 600V']-1
    # inverter_1500 = df_inv_calc.loc[('Combiner Box','Combiner box #'),'SC 2500']/df_inv_calc.loc[('Combiner Box','Combiner box #'),'500CP-US 600V']-1
    # if df_inputs.loc['System VDC',A] == 600.0:
    #     inverter_factor = 1
    # elif df_inputs.loc['System VDC',A] == 1000.0:
    #     inverter_factor = 1+inverter_1000
    # else:
    #     inverter_factor = 1+inverter_1500

    num_stacks = equipment_ratings.loc[equipment_ratings['Equipment']=='Fuel cell stack','Number of units'].values.tolist()[0]
    
    # Need to make this calculation more intelligent
    df_junc['Job Quantity'] = num_stacks/12/12
    df_junc['Labor Hours'] = df_utility.loc['Junction/Combiner Boxes', 'Labor Hours']
    df_junc['Material Cost Per Unit'] = calculate_material_bare_cost('Junction/Combiner Boxes', df_state, df_utility, state)*hist_cost_index*size_factor
    df_junc['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Junction/Combiner Boxes', df_state, df_utility, state)*hist_cost_index
    
    return df_junc

def inverter_house(equipment_ratings, df_inputs, df_utility, df_state, state, hist_cost_index, project_size):
    df_inv_house = pd.DataFrame(index=['Inverter House'])
    # inverter_1000 = df_inv_calc.loc[('Inverter','Inverter #'),'720CP-US']/df_inv_calc.loc[('Inverter','Inverter #'),'500CP-US 600V']-1
    # inverter_1500 = df_inv_calc.loc[('Inverter','Inverter #'),'SC 2500']/df_inv_calc.loc[('Inverter','Inverter #'),'500CP-US 600V']-1
    # if df_inputs.loc['System VDC',A] == 600.0:
    #     inverter_factor = 1
    # elif df_inputs.loc['System VDC',A] == 1000.0:
    #     inverter_factor = 1+inverter_1000
    # else:
    #     inverter_factor = 1+inverter_1500
    
    # if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', A]:
    #     df_inv_house['Job Quantity'] = 1
    # else:
    #     #NEED RAN INPUT ON NUMBER
    #     df_inv_house['Job Quantity'] = project_size/1.1*inverter_factor

    num_inverters = equipment_ratings.loc[equipment_ratings['Equipment']=='Inverter/MVT','Number of units'].values.tolist()[0]
    # Need to check this calculation in the future
    df_inv_house['Job Quantity'] = num_inverters
    df_inv_house['Labor Hours'] = df_utility.loc['Inverter House', 'Labor Hours']
    df_inv_house['Material Cost Per Unit'] = calculate_material_bare_cost('Inverter House', df_state, df_utility, state)*hist_cost_index
    df_inv_house['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Inverter House', df_state, df_utility, state)*hist_cost_index
    
    return df_inv_house

def onsite_transmission(df_inv_house, df_utility, df_state, state, hist_cost_index):
    df_onsite_trans = pd.DataFrame(index=['On-site Transmission'])
    df_onsite_trans['Job Quantity'] = df_inv_house.loc[df_inv_house.index[0],'Job Quantity']
    df_onsite_trans['Labor Hours'] = df_utility.loc['On-site Transmission', 'Labor Hours']
    df_onsite_trans['Material Cost Per Unit'] = calculate_material_bare_cost('On-site Transmission', df_state, df_utility, state)*hist_cost_index
    df_onsite_trans['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('On-site Transmission', df_state, df_utility, state)*hist_cost_index
    
    return df_onsite_trans

def pv_combining_switchgear(df_inputs, df_utility, df_state, state, hist_cost_index):
    df_pvcs=pd.DataFrame(index=['PV Combining Switchgear (PVCS)'])
    
    if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', A]:
        df_pvcs['Job Quantity'] = 0
    else:
        #NEED RAN INPUT ON NUMBER
        df_pvcs['Job Quantity'] = 1
    
    df_pvcs['Labor Hours'] = df_utility.loc['PV Combining Switchgear (PVCS)', 'Labor Hours']
    df_pvcs['Material Cost Per Unit'] = calculate_material_bare_cost('PV Combining Switchgear (PVCS)', df_state, df_utility, state)*hist_cost_index
    df_pvcs['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('PV Combining Switchgear (PVCS)', df_state, df_utility, state)*hist_cost_index
    
    return df_pvcs

def onsite_transformer_substation(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, size_factor):
    df_onsite_subs =pd.DataFrame(index=['On-site transformer & Substation'])
    #NEED RAN INPUT ON NUMBER
    # if df_inputs.loc['System VDC', A]==1500:
    #     if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', A]:
    #         df_onsite_subs['Job Quantity'] = 0.3*0 + 0.7*0.75
    #     else:
    #         df_onsite_subs['Job Quantity'] = 0.3*(df_inv_calc.loc[('Inverter','Inverter #'),'SC 2500']/df_inv_calc.loc[('Inverter','Inverter #'),'720CP-US']) + 0.7*1
    # else:
    #     if df_inputs.loc['Medium Voltage DC Plant (MWDC) ?', A]:
    #         df_onsite_subs['Job Quantity'] = 0.3*1 + 0.7*0.75
    #     else:
    df_onsite_subs['Job Quantity'] = 0.3*1 + 0.7*1
            
    df_onsite_subs['Labor Hours'] = df_utility.loc['On-site transformer & Substation', 'Labor Hours']
    #NEED RAN INPUT ON NUMBER
#     substation_cost_factor = stat.mean([df_inputs.loc['Substation Cost', A], df_inputs.loc['Substation Cost', B], df_inputs.loc['Substation Cost', C]])
    substation_cost_factor = df_inputs.loc['Substation Cost', D]

    df_onsite_subs['Material Cost Per Unit'] = 42.49*project_size
    # df_onsite_subs['Material Cost Per Unit'] = ((1240674.0-247620.0)/19.0+2540000.0/27.0)/2.0*project_size/1000*size_factor*hist_cost_index* \
    #                                     substation_cost_factor* \
    #                                     float(df_state.loc[state, ('Location Factor', 'Material')])/100
    
    df_onsite_subs['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('On-site transformer & Substation', df_state, df_utility, state)*hist_cost_index
    
    return df_onsite_subs

def site_prep_transmission(df_inputs, df_utility, df_state, state, hist_cost_index, project_size, poi, df_trans):
    df_site_prep_trans =pd.DataFrame(index=['Site Preparation (Clearing and Grubbing) Transmission'])
    trans_min = df_trans.index[0]
    trans_max = df_trans.index[1]
    if poi<trans_min:
        transmission_len = df_trans.loc[trans_min,'Mile']
    elif poi>trans_max:
        transmission_len = df_trans.loc[trans_max,'Mile']
    else:
        transmission_len = (poi-trans_min)*(df_trans.loc[trans_max,'Mile']-df_trans.loc[trans_min,'Mile'])/(trans_max-trans_min)+df_trans.loc[trans_min,'Mile']
    
#     transmission_line_factor = stat.mean([df_inputs.loc['Transmission line distance (mode=0.5 mile)', A], df_inputs.loc['Transmission line distance (mode=0.5 mile)', B], df_inputs.loc['Transmission line distance (mode=0.5 mile)', C]])
    transmission_line_factor = df_inputs.loc['Transmission line distance (mode=0.5 mile)', D]
    
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_site_prep_trans['Job Quantity']=68.33*4/5*transmission_len/5*transmission_line_factor                                        
    else:
        df_site_prep_trans['Job Quantity']=0*transmission_len/5
        
    df_site_prep_trans['Labor Hours'] = df_utility.loc['Site Preparation (Clearing and Grubbing) Transmission', 'Labor Hours']
    df_site_prep_trans['Material Cost Per Unit'] = calculate_material_bare_cost('Site Preparation (Clearing and Grubbing) Transmission', df_state, df_utility, state)*hist_cost_index
    df_site_prep_trans['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Site Preparation (Clearing and Grubbing) Transmission', df_state, df_utility, state)*hist_cost_index
    
    # print("transmission length", transmission_len)
    
    return df_site_prep_trans, transmission_len, transmission_line_factor

def tower_foundation_installation(transmission_len, df_inputs, transmission_line_factor):
    df_tower_found =pd.DataFrame(index=['Tower: Foundation Installation'])
    
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_found['Job Quantity']=60*8*transmission_len/5*transmission_line_factor
    else:
        df_tower_found['Job Quantity']=0*transmission_len/5
    
    df_tower_found['Labor Hours'] = float('nan')
    df_tower_found['Material Cost Per Unit'] = float('nan')
    df_tower_found['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_found

def tower_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_tower_struct =pd.DataFrame(index=['Tower: Structure Costs'])
    
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_struct['Job Quantity']=4*10*transmission_len/5*transmission_line_factor
    else:
        df_tower_struct['Job Quantity']=0*transmission_len/5
    
    df_tower_struct['Labor Hours'] = df_utility.loc['Tower: Structure Costs', 'Labor Hours']
    df_tower_struct['Material Cost Per Unit'] = float('nan')
    df_tower_struct['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_struct

def tower_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_tower_top =pd.DataFrame(index=['Tower: Top Assembly'])
      
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_tower_top['Job Quantity']=200*8*transmission_len/5*transmission_line_factor
    else:
        df_tower_top['Job Quantity']=0*transmission_len/5
    
    df_tower_top['Labor Hours'] = df_utility.loc['Tower: Top Assembly', 'Labor Hours']
    df_tower_top['Material Cost Per Unit'] = float('nan')
    df_tower_top['Equipment Cost Per Unit'] = float('nan')
    
    return df_tower_top

def conductor_cable_transmission(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_cond_trans =pd.DataFrame(index=['Conductor and Cable Transmission'])
  
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_cond_trans['Job Quantity']=4*5280*transmission_len/5*0.5*transmission_line_factor
    else:
        df_cond_trans['Job Quantity']=0*transmission_len/5
    
    df_cond_trans['Labor Hours'] = df_utility.loc['Conductor and Cable Transmission', 'Labor Hours']
    df_cond_trans['Material Cost Per Unit'] = calculate_material_bare_cost('Conductor and Cable Transmission', df_state, df_utility, state)*hist_cost_index
    df_cond_trans['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Conductor and Cable Transmission', df_state, df_utility, state)*hist_cost_index
    
    return df_cond_trans

def misc_assembly_transmission(df_utility):
    df_misc_trans =pd.DataFrame(index=['Misc. Assembly Units Transmission'])
    
    df_misc_trans['Job Quantity']=float(df_utility.loc['Misc. Assembly Units Transmission', 'Job Quantity'].strip('%'))/100
    df_misc_trans['Labor Hours'] = float('nan')
    df_misc_trans['Material Cost Per Unit'] = float('nan')
    df_misc_trans['Equipment Cost Per Unit'] = float('nan')
    
    return df_misc_trans

def site_prep_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_site_prep_dist =pd.DataFrame(index=['Site Preparation (Clearing and Grubbing) Distribution'])

    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_site_prep_dist['Job Quantity']=68.33*1/5*transmission_len/5*transmission_line_factor
    else:
        df_site_prep_dist['Job Quantity']=0*transmission_len/5
    
    df_site_prep_dist['Labor Hours'] = df_utility.loc['Site Preparation (Clearing and Grubbing) Distribution', 'Labor Hours']
    df_site_prep_dist['Material Cost Per Unit'] = calculate_material_bare_cost('Site Preparation (Clearing and Grubbing) Distribution', df_state, df_utility, state)*hist_cost_index
    df_site_prep_dist['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Site Preparation (Clearing and Grubbing) Distribution', df_state, df_utility, state)*hist_cost_index
    
    return df_site_prep_dist

def wood_pole_foundation_installation(df_tower_found, transmission_len):
    df_wood_found =pd.DataFrame(index=['Wood Pole: Foundation Installation'])
    
    df_wood_found['Job Quantity']=df_tower_found.loc[df_tower_found.index[0], 'Job Quantity']*(1/5)*transmission_len/5
    df_wood_found['Labor Hours'] = float('nan')
    df_wood_found['Material Cost Per Unit'] = float('nan')
    df_wood_found['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_found

def wood_pole_structure_costs(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_wood_struct =pd.DataFrame(index=['Wood Pole: Structure Costs'])

    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_wood_struct['Job Quantity']=1*10*transmission_len/5*transmission_line_factor
    else:
        df_wood_struct['Job Quantity']=0*transmission_len/5
    
    df_wood_struct['Labor Hours'] = df_utility.loc['Wood Pole: Structure Costs', 'Labor Hours']
    df_wood_struct['Material Cost Per Unit'] = float('nan')
    df_wood_struct['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_struct

def wood_pole_top_assembly(transmission_len, df_inputs, df_utility, transmission_line_factor):
    df_wood_top =pd.DataFrame(index=['Wood Pole: Top Assembly'])
  
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_wood_top['Job Quantity']=8*100*transmission_len/5*transmission_line_factor
    else:
        df_wood_top['Job Quantity']=0*transmission_len/5
    
    df_wood_top['Labor Hours'] = df_utility.loc['Wood Pole: Top Assembly', 'Labor Hours']
    df_wood_top['Material Cost Per Unit'] = float('nan')
    df_wood_top['Equipment Cost Per Unit'] = float('nan')
    
    return df_wood_top

def conductor_cable_distribution(transmission_len, df_inputs, df_utility, transmission_line_factor, df_state, state, hist_cost_index):
    df_cond_dist =pd.DataFrame(index=['Conductor and Cable Distribution'])
  
    if df_inputs.loc['Transmission?', A]:
        #NEED RAN INPUT ON NUMBERS AND MEAN OF UNCERTAINTY ANALYSIS
        df_cond_dist['Job Quantity']=1*5280*transmission_len/5*transmission_line_factor
    else:
        df_cond_dist['Job Quantity']=0*transmission_len/5
    
    df_cond_dist['Labor Hours'] = df_utility.loc['Conductor and Cable Distribution', 'Labor Hours']
    df_cond_dist['Material Cost Per Unit'] = calculate_material_bare_cost('Conductor and Cable Distribution', df_state, df_utility, state)*hist_cost_index
    df_cond_dist['Equipment Cost Per Unit'] = calculate_equipment_bare_cost('Conductor and Cable Distribution', df_state, df_utility, state)*hist_cost_index
    
    return df_cond_dist

def misc_assembly_dist(df_utility):
    df_misc_dist =pd.DataFrame(index=['Misc. Assembly Units Distribution'])
    
    df_misc_dist['Job Quantity']=float(df_utility.loc['Misc. Assembly Units Distribution', 'Job Quantity'].strip('%'))/100
    df_misc_dist['Labor Hours'] = float('nan')
    df_misc_dist['Material Cost Per Unit'] = float('nan')
    df_misc_dist['Equipment Cost Per Unit'] = float('nan')
    
    return df_misc_dist

def interconnection_fee(df_inputs, df_utility, df_state, state, other_inflation, project_size,poi):
    df_intercon_fee = pd.DataFrame(index=['Interconnection Fee Per MW'])
    df_intercon_fee['Job Quantity'] = 0#float(df_utility.loc['Interconnection Fee Per MW','Job Quantity'])
    df_intercon_fee['Labor Hours'] = 0#float(df_utility.loc['Interconnection Fee Per MW','Labor Hours'])
    
    # intercon_cost_factor = stat.mean([df_inputs.loc['Interconnection Fee Factor', A], df_inputs.loc['Interconnection Fee Factor', B], df_inputs.loc['Interconnection Fee Factor', C]])
    intercon_cost_factor = df_inputs.loc['Interconnection Fee Factor', D]
    
    df_intercon_fee['Material Cost Per Unit'] = 0#calculate_material_bare_cost('Interconnection Fee Per MW', df_state, df_utility, state)*other_inflation*poi*df_inputs.loc['Interconnection Fee Factor', D] \
                                            #*stat.mean([float(df_inputs.loc['Interconnection Fee Factor', A]), float(df_inputs.loc['Interconnection Fee Factor', B]), float(df_inputs.loc['Interconnection Fee Factor', C])])
    
    df_intercon_fee['Equipment Cost Per Unit'] = 0#calculate_equipment_bare_cost('Interconnection Fee Per MW', df_state, df_utility, state)*other_inflation
    return df_intercon_fee