"""
File: pipes.py
Author: Andy Berres
Date: June 2025
Description: Create geometry for various sizes of pipes required for the plant.
"""


import geopandas as gpd
import shapely
from . import conversions
from . import geometry


def makeLargePipes(config, geometries):
    """_summary_

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        _type_: _description_
    """

    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    forkliftSpace = conversions.x2m(config['fuel']['rack'])['spacing_m']
    coolDims = conversions.x2m(config['cooling']['unit'])['dimensions_m']
    coolSpace = conversions.x2m(config['cooling']['pipe'])['spacing_m']

    # add hydrogen inlet pipe to east end of fuel cell building
    h2Supply = shapely.LineString([ [geometries['land'].total_bounds[0] - 1,                                            geometries['coolingPad']['pad'].total_bounds[3] + 0.5 * roadWidth],
                                    [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['coolingPad']['pad'].total_bounds[3] + 0.5 * roadWidth],
                                    [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace],
                                    [geometries['fuelCellBuilding']['building'].total_bounds[2] - 0.7 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace]])
    
    # # Make large cold pipes from cooling pad to east end of FCB (North)
    # coldPipesLarge = shapely.LineString([   [geometries['coolingPad']['units'].total_bounds[0] + coolDims[0] + 0.3 * coolSpace, geometries['coolingPad']['units'].total_bounds[3] + 0.5 * coolSpace],
    #                                         [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['coolingPad']['units'].total_bounds[3] + 0.5 * coolSpace],
    #                                         [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace],
    #                                         [geometries['fuelCellBuilding']['building'].total_bounds[2] - 0.7 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace]])
    
    # Make large warm pipes from cooling pad to east end of FCB (South)
    warmPipesLarge = shapely.LineString([   [geometries['coolingPad']['units'].total_bounds[0] - 0.3 * coolSpace,               geometries['coolingPad']['units'].total_bounds[1] - 0.5 * coolSpace],
                                            [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['coolingPad']['units'].total_bounds[1] - 0.5 * coolSpace],
                                            [geometries['fuelCellBuilding']['building'].total_bounds[0] + 0.3 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[1] + 0.7 * forkliftSpace],
                                            [geometries['fuelCellBuilding']['building'].total_bounds[2] - 0.7 * forkliftSpace,  geometries['fuelCellBuilding']['building'].total_bounds[1] + 0.7 * forkliftSpace]])
                                            
    return gpd.GeoSeries(h2Supply), gpd.GeoSeries(warmPipesLarge)#, gpd.GeoSeries(coldPipesLarge)


def makeMediumPipes(config, geometries):
    """_summary_

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        _type_: _description_
    """

    forkliftSpace = conversions.x2m(config['fuel']['rack'])['spacing_m']
    coolSpace = conversions.x2m(config['cooling']['pipe'])['spacing_m']
    stackBounds = geometries['fuelCellBuilding']['stacks'].bounds
    coolUnitBounds = geometries['coolingPad']['units'].bounds

    warmPipesMedium = []
    coldPipesMedium = []
    mixedPipesMedium = []

    # Make medium pipes around racks. Each rack has back-to-back stacks in it. We want a pipe to the left and right of each rack.
    # They're called "mixed" here because each line represents a cold, warm, and hydrogen pipe
    for rackLeft in stackBounds['minx'].unique()[::2]: 
        left = shapely.LineString([ [rackLeft - 0.3 * forkliftSpace,    geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace],
                                    [rackLeft - 0.3 * forkliftSpace,    geometries['fuelCellBuilding']['building'].total_bounds[1] + 0.7 * forkliftSpace]])
        mixedPipesMedium.append(left)
        
    for rackRight in stackBounds['maxx'].unique()[1::2]:
        right = shapely.LineString([[rackRight + 0.3 * forkliftSpace,   geometries['fuelCellBuilding']['building'].total_bounds[3] - 0.7 * forkliftSpace],
                                    [rackRight + 0.3 * forkliftSpace,   geometries['fuelCellBuilding']['building'].total_bounds[1] + 0.7 * forkliftSpace]])
        mixedPipesMedium.append(right)

    # Make medium cold and warm pipes around cooling units. We'll have cool on one side and warm on the other.
    # It's sufficient to go to the nearest end of each unit. Since they're very oblong, this saves some pipe length.
    for coolLeft in coolUnitBounds['minx'].unique():
        left = shapely.LineString([ [coolLeft - 0.3 * coolSpace,    geometries['coolingPad']['units'].total_bounds[1] - 0.5 * coolSpace],
                                    [coolLeft - 0.3 * coolSpace,    coolUnitBounds['miny'].max() + 0.5 * coolSpace]])
        warmPipesMedium.append(left)
        
    for coolRight in coolUnitBounds['maxx'].unique():
        right = shapely.LineString([[coolRight + 0.3 * coolSpace,   geometries['coolingPad']['units'].total_bounds[1] - 0.5 * coolSpace],
                                    [coolRight + 0.3 * coolSpace,   coolUnitBounds['miny'].max() + 0.5 * coolSpace]])
        coldPipesMedium.append(right)
        
    return gpd.GeoSeries(warmPipesMedium), gpd.GeoSeries(coldPipesMedium), gpd.GeoSeries(mixedPipesMedium)


def appendPipes(geometries, warmPipesMGeo, coldPipesMGeo, mixedPipesMGeo, h2PipeGeo, mixedPipesLGeo):
    geometries['pipes'] = {
        'warm': {
            'medium': warmPipesMGeo,
        },
        'cold': {
            'medium': coldPipesMGeo,
        },
        'mixed': {
            'large': mixedPipesLGeo,
            'medium': mixedPipesMGeo
        },
        'h2': {
            'large': h2PipeGeo
        }
    }
    return geometries