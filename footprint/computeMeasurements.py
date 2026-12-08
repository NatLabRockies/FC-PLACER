"""
File: computeMeasurements.py
Author: Andy Berres
Date: July 2025
Description: 
    Compute all measurements that are needed as inputs for cost computation code.
"""

import geopandas as gpd
import math
import numpy as np
import pandas as pd

def makeMeasurements(config, geometries):
    """Compute all measurements that are needed as inputs for cost computation code, 
    using geopandas functions to determine areas and lengths.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        df: dataframe containing verbose descriptions of variables, as well as the values corresponding to them
    """
    countX, countY, countZ = config['fuel']['podrack']['grid_per_pod'] # stacks per direction
    stackZ = config['fuel']['rack']['stack']['dimensions_mm'][2]/1000
    stackSpaceX = config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    stackSpaceZ = config['fuel']['rack']['stack']['spacing_mm'][2]/1000
    rackZ = countZ * stackZ + (countZ - 1) * stackSpaceZ
    cols = len(geometries['fuelCellBuilding']['stacks'])# / countX

    properties = []
    values = []
    # add areas
    properties.append('Fuel cell building area (m2)')
    values.append(geometries['fuelCellBuilding']['building'].area.sum())

    properties.append('Control building area (m2)')
    values.append(geometries['controlBuilding'].area)  

    properties.append('Cooling pad area (m2)')
    values.append(geometries['coolingPad']['pad'].area)
    
    properties.append('Total plant area (m2)')
    values.append(geometries['land'].area)

    properties.append('AC cable (big) total length (m)')
    values.append(geometries['cables']['ac']['large'].length.sum())

    properties.append('AC cable (medium) total length (m)')
    values.append(geometries['cables']['ac']['medium'].length.sum())

    properties.append('AC cable (small) total length (m)')
    values.append(geometries['cables']['ac']['small'].length.sum())
    
    properties.append('DC cable (medium) total length (m)')
    values.append(geometries['cables']['dc']['medium'].length.sum())

    # - for each pod:
    #     - for each x-axis pair of stacks, wire left and right stack in series
    #     - run cable up the column to the correct shelf
    #     - do this independently for each column
    #     - each wire is sized to handle current from one pair of stacks in series
    dcCableSm = 0
    for shelf in range(countZ):
        for pair in range(countY):
            dcCableSm += stackSpaceX # connect pair
            dcCableSm += (shelf + 1) * stackZ + (shelf + 0.5) * stackSpaceZ # route cable up the shelf to mid-unit
    dcCableSm *= len(geometries['fuelCellBuilding']['invTrans']) # multiply by number of pods
    properties.append('DC cable (small) total length (m)') # hydrogen, coolant delivery or extraction
    values.append(dcCableSm)

    properties.append('Large pipe for hydrogen supply to system total length (m)')
    values.append(geometries['pipes']['h2']['large'].length.sum())

    properties.append('Large pipe for coolant total length (m)') 
    values.append(2 * geometries['pipes']['mixed']['large'].length.sum())

    properties.append('Cooling pad medium pipe total length (m)') 
    values.append(geometries['pipes']['cold']['medium'].length.sum() + geometries['pipes']['warm']['medium'].length.sum())

    properties.append('FCB medium coolant pipe total length (m)')
    # add 2x the length of rendered mixed pipes (rendering represents cool + warm + h2)
    values.append(2 * geometries['pipes']['mixed']['medium'].length.sum()) 

    properties.append('FCB medium hydrogen pipe total length (m)')
    values.append(geometries['pipes']['mixed']['medium'].length.sum())

    properties.append('Cooling pad small pipe total length (m)') 
    # connect each unit to warm and cool pipes 
    # using an average height as the warm pipe inlet and cold pipe outlet are in different locations w.r.t. the cooling unit
    # adding trench depth to include underground portion of pipe (0 if above ground)
    smallPipeHeight_mm = config['cooling']['pipe']['avg_small_pipe_above_ground_mm'] + config['cooling']['pipe']['trench_depth_mm']
    values.append(len(geometries['coolingPad']['units']) * smallPipeHeight_mm / 1000)

    # One vertical pipe for each pair of fuel cell columns (one column = all stacks that are aligned vertically),
    # so three vertical pipes per pod, and each runs along the entire height of the rack
    fcbSmallPipe = cols * rackZ
    # for each stack add a very small horizontal pipe to connect to the vertical small pipe
    fcbVerySmallPipe = len(geometries['fuelCellBuilding']['stacks']) * countZ * config['cooling']['pipe']['small']['very_small_pipe_length_m']

    properties.append('FCB small coolant pipe total length (m)')
    # for each stack, add 2x the small pipe length (cool + warm)
    values.append(2 * fcbSmallPipe)

    properties.append('FCB small hydrogen pipe total length (m)')
    values.append(fcbSmallPipe)

    properties.append('FCB very small coolant pipe total length (m)')
    # for each stack, add 2x the very small pipe length (cool + warm)
    values.append(2 * fcbVerySmallPipe)

    properties.append('FCB very small hydrogen pipe total length (m)')
    values.append(fcbVerySmallPipe)

    df = pd.DataFrame.from_dict({'Property': properties, 'Value': values})
    print(df)
    # df['Value'] = df['Value'].apply(math.ceil)
    df['Value'] = np.ceil(df['Value'])

    pipes = {
        "h2_supply_pipe_length_m": geometries['pipes']['h2']['large'].length.sum(), # should just be land boundary to FCB
        "fcb_smallpipe_length_onerun_m": rackZ,
        "fcb_medpipe_length_onerun_m": geometries['pipes']['mixed']['medium'].length[0],
        "radpad_smallpipe_length_onerun_m": smallPipeHeight_mm/1000,
        "radpad_medpipe_length_onerun_m": geometries['pipes']['cold']['medium'].length[0],
        "radpad_interpad_fcb_largepipe_length_onerun_m": geometries['pipes']['mixed']['large'].length.sum(),
        "cold_largepipe_length_onerun_m": geometries['pipes']['mixed']['large'].length.sum(),
        "warm_largepipe_length_onerun_m": geometries['pipes']['mixed']['large'].length.sum()
    }

    return df, pipes
