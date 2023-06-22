# Evan Reznicek
# June 22, 2023
# Defines scenario for calculating fuel cell system installed costs

import numpy as np
import tomllib
import math

# System sizing and scenario definition
system_rating_kw_ac = 100000
timeframe = 'current'

# System component count
transformer_efficiency = 0.995 # Fuess value for now
inverter_rating_kw_ac = system_rating_kw_ac/transformer_efficiency
inverter_efficiency = 0.98 # Guess value for now
stack_voltagedegradation_endoflife = 0.13
fuelcell_system_inverter_rating_kw_dc = inverter_rating_kw_ac/inverter_efficiency*(1+stack_voltagedegradation_endoflife)

with open("config.toml","rb") as toml:
    config = tomllib.load(toml)

fuelcellstack_unit_rating_kw_dc = config['fuel']['rack']['cell']['power'][timeframe]
inverter_unit_rating_kw_dc = config['inverter']['unit']['rating']['rating']
cooling_unit_rating_kw_dc = config['cooling']['unit']['rating']['rating'] # This is the amount of DC fuel cell power that one cooling unit covers

# Calculate number of each item needed
n_fuelcellstack_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/fuelcellstack_unit_rating_kw_dc)
n_inverter_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/inverter_unit_rating_kw_dc)
n_cooling_units = math.ceil(fuelcell_system_inverter_rating_kw_dc/cooling_unit_rating_kw_dc)

# Andy, these ^^^ are the variables you will use to establish the number of units for each component (remember the transformer pad will just be one big blob)
# We can make some of this a function later if necessary but for now I think it is short and concise enough as is

# (Insert info on control building, refueling station, and security checkpoint, or put that stuff in config.toml)

# (Insert call to geometry generation code)





# Financial analysis
