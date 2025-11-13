# Yijin Li,Evan Reznicek
# June 9, 2025
# Cost analysis code rewrite for clean up/generalization
from main import PEM_FC_Cost_Analysis

yaml_path = 'pemfc_cost_analysis_inputs.yaml'
timeframe = 'current'
# Scenario definitions
project_years = list(range(2025,2051,1))
#project_years = list(range(2025,2025,1))
#project_years = [2025]

cost_scenarios = [
                        'low',
                        'mid',
                        'high'
                        ]

# switch to turn map creation on or off
makeMap = False 

for year in project_years:
    for scenario in cost_scenarios:
        batch_run = PEM_FC_Cost_Analysis(yaml_path,timeframe,year,scenario)
        batch_run.load_inputs()        
        batch_run.inputs_processing()
        batch_run.geometry_generation(makeMap)
        batch_run.cost_model()    
        print('Done!')

        