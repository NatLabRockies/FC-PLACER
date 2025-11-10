import pandas as pd
import numpy as np
import os

# ---------------------------
# Scenario and year setup
# ---------------------------
scenarios = {'lowcost', 'midcost', 'highcost'}
years = np.arange(2010, 2051)

# Load ReEDS input parameters
inputs = pd.read_csv('Results/ReEDS/ReEDS_inputs.csv', index_col=0)

# Path to results
result_path = "Results/Results for plotting"

# ---------------------------
# Helper functions
# ---------------------------

def TPC_val(results_csv):
    components = [
        'Fuel cell stack cost',
        'Inverter/MVT cost',
        'Cooling cost',
        'Structural BOS',
        'Electrical BOS',
        'Install Labor & Equipment',
        'EPC Costs',
        'Contingency'
    ]
    capacity = float(inputs.loc['Fuel_cell_capacity', 'Amount'])
    total_plant_cost_kW = results_csv.loc[components, 'United States'].sum()
    total_plant_cost = float(total_plant_cost_kW) * capacity
    
    return total_plant_cost,float(total_plant_cost_kW)

def owners_cost_cal(results_csv):
    """
    Compute owner's cost total and per kW from CSV
    """
    TOC_kW = float(results_csv.loc['Total Overnight Cost', 'United States'])
    return TOC_kW

def FOM_cal(results_csv):
    """
    Fixed O&M cost total and per kW
    """
    TPC,TPC_kW = TPC_val(results_csv)
    capacity = float(inputs.loc['Fuel_cell_capacity', 'Amount'])
    FOM_total = (float(inputs.loc['FOM', 'Amount']) * capacity) + \
                (float(inputs.loc['Property Taxes and Insurance_percent', 'Amount']) * TPC)
    FOM_kW = FOM_total / capacity
    return FOM_kW

def VOM_cal():
    """
    Variable O&M cost total and per kW
    """
    capacity = float(inputs.loc['Fuel_cell_capacity', 'Amount'])
    VOM_total = float(inputs.loc['VOM', 'Amount']) * capacity
    VOM_kW = VOM_total / capacity
    return VOM_kW

# ---------------------------
# Loop through scenarios and years
# ---------------------------
for scenario in scenarios:
    scenario_results = pd.DataFrame()
    
    for year in years:
        # Use 2025 data for years < 2025
        file_year = year if year >= 2025 else 2025
        inputfile_path = os.path.join(
            result_path, f'costs_per_kw_{scenario}_{file_year}.csv'
        )
        
        # Read CSV file
        cost_inputs = pd.read_csv(inputfile_path, index_col=0)
        
        # Calculate costs
        owners_cost_kW = owners_cost_cal(cost_inputs)
        FOM_kW = FOM_cal(cost_inputs)
        VOM_kW = VOM_cal()
        
        # Append results as a new row
        new_row = pd.DataFrame({
            'i': ['fuel-cell'],
            't': [year],
            'capcost': [owners_cost_kW],
            'fom': [FOM_kW],
            'vom': [VOM_kW],
            'heatrate': ['9.0268']
        })
        
        scenario_results = pd.concat([scenario_results, new_row], ignore_index=True)
    
    # Save scenario results to CSV
    output_file_path = os.path.join('Results/ReEDS', f'{scenario}.csv')
    scenario_results.to_csv(output_file_path, index=False)
    print(f"Saved results for scenario '{scenario}' to '{scenario}.csv'")


