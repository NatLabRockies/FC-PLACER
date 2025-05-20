# Yijin Li, Evan Reznicek
# April 28, 2025
# Cost analysis code rewrite for clean up/generalization
from main_cost_analysis import batch_generator_kernel



timeframe = 'current'

# Scenario definitions
#project_years = list(range(2025,2051,1))
project_years = list(range(2025,2027,1))

deployment_scenarios = [
                        'low',
                        'mid',
                        'high'
                        ]
deployment_scenarios = [
                        'mid',
                        ]


arg_list = []
for year in project_years:
    for scenario in deployment_scenarios:
        arg_list.append([timeframe,year,scenario])


for runs in range(len(arg_list)):
    batch_generator_kernel(arg_list[runs])