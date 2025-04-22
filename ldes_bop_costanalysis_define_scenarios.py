# Evan Reznicek
# May 20 2024
# Defines scenario for calculating fuel cell system installed costs

from multiprocessing import Pool

from ldes_bop_costanalysis_run_scenario import batch_generator_kernel

if __name__=='__main__':

    # System sizing and scenario definition
    system_rating_kw_ac = 100000
    timeframe = 'current'

    # Scenario definitions
    project_years = list(range(2025,2051,1))
    #project_years = [2025]

    deployment_scenarios = [
                            'low',
                            'mid',
                            'high'
                            ]

    arg_list = []
    for year in project_years:
        for scenario in deployment_scenarios:
            arg_list.append([system_rating_kw_ac,timeframe,year,scenario])


    for runs in range(len(arg_list)):
        batch_generator_kernel(arg_list[runs])
    []

    with Pool(processes=4,maxtasksperchild=1) as pool:
        pool.map(batch_generator_kernel, arg_list)

    # []

