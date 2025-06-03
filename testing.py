from bop_costs import cable_size_cost_analysis,compute_cable_sizing_and_costs
import json
import numpy as np
import tomllib
import math
import numpy as np
import pandas as pd

plant_layout_params= json.load(open('System_geometry/parameters_pod.json'))
with open("input_data/_system_params.json") as f:
        cost_params = json.load(f)
        
        # System component count
        system_rating_kw_ac = cost_params["system_rating_kw_ac"]["value"]
        transformer_efficiency = cost_params["transformer_efficiency"]["value"]  # Guess value for now
        inverter_rating_kw_ac = system_rating_kw_ac / transformer_efficiency
        inverter_efficiency = cost_params["inverter_efficiency"]["value"]  # Guess value for now
        stack_voltagedegradation_endoflife = cost_params["stack_voltagedegradation_endoflife"]["value"]  # Guess value for now
        fuelcell_system_inverter_rating_kw_dc = (
            inverter_rating_kw_ac / inverter_efficiency *
            (1 + stack_voltagedegradation_endoflife)
        )


timeframe = 'current'

# Stack efficiency
fuelcell_stack_efficiency_ratedpower_EOL_LHV = cost_params["fuelcell_stack_efficiency_ratedpower_EOL_LHV"]["value"]  # Guess value for now

# Open system configuration file
with open("System_geometry/config.toml", "rb") as toml:
    config = tomllib.load(toml)
    print(config)

    # Get equipment ratings - e.g., how much of system net power is covered by each unit
    fuelcellstack_unit_rating_kw_dc = config['fuel']['rack']['stack']['power'][timeframe]
    inverter_unit_rating_kw_dc = config['inverter']['unit']['rating']['rating']
    cooling_unit_rating_kw_dc = config['cooling']['unit']['rating']['rating']  # Amount of DC fuel cell power one cooling unit covers

    # Calculate number of each item needed
    n_fuelcellstack_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/fuelcellstack_unit_rating_kw_dc)
    n_inverter_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/inverter_unit_rating_kw_dc)

    n_cooling_units = np.round(-1333.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**3+2714.3*fuelcell_stack_efficiency_ratedpower_EOL_LHV**2-1903.8*fuelcell_stack_efficiency_ratedpower_EOL_LHV+469.97,0)
    cooling_unit_rating_kw_dc = fuelcell_system_inverter_rating_kw_dc/n_cooling_units

    # Create dataframe of component unit ratings
equipment_ratings = pd.DataFrame(columns = ['Equipment','Unit rating (kW/unit)','Number of units'],\
                    data = [['Fuel cell stack',fuelcellstack_unit_rating_kw_dc,n_fuelcellstack_units],\
                            ['Inverter/MVT',inverter_unit_rating_kw_dc,n_inverter_units],\
                            ['Cooling',cooling_unit_rating_kw_dc,n_cooling_units]])

cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m = compute_cable_sizing_and_costs(
    equipment_ratings,
    plant_layout_params,
    data_dir='input_data/',
    material_lv='Aluminum',
    temp_lv='90 deg C',
    material_mv='Copper',
    temp_mv='90 deg C',
    fuelcell_stack_VDC_min = 500,
    fuelcell_stack_VDC_max = 750,
    inverter_stack_VDC_max = 1500,
    inverter_AC_output_power_MVA = 2.98,
    efficiency_inverter_mvt_system = 0.976,
    inverter_max_current_ADC = 3700,
    mvt_VAC = 34500
)

print(cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m)


cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m = cable_size_cost_analysis(equipment_ratings,plant_layout_params)

print("NEXT",cable_gauge,number_of_cables,conduit_trade_size,number_of_conduit,cost_conductors_per_m,cost_conduit_per_m)
