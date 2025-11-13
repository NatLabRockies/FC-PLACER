"""
File: cables.py
Author: Andy Berres
Date: June 2025
Description: Create geometry for various sizes of cables required for the plant.
"""


import geopandas as gpd
import shapely
from . import conversions


def makeLargeCables(config, geometries):
    """Create geometry for large cables required for the plant.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        acLargeCables (GeoSeries): geometries for large AC cables (transformer pad to West-most fuel cell building)
    """

    transSpace = conversions.x2m(config['transformer']['unit'])['spacing_m']

    acLargeCables = []
    # add AC cable from substation to outside boundaries
    acOut = shapely.LineString([[geometries['land'].total_bounds[2] + 1,                geometries['transformerPad']['units'].total_bounds[3] - transSpace[1] + 0.25],
                                [geometries['transformerPad']['units'].total_bounds[2], geometries['transformerPad']['units'].total_bounds[3] - transSpace[1] + 0.25]])
    acLargeCables.append(acOut)
    
    # add AC cable from substation to fuel cell building
    # go to the midpoint of the leftmost fork towards invertertransformers
    invTransBounds = geometries['fuelCellBuilding']['invTrans'].bounds
    leftEnd = invTransBounds['maxx'].min() + 0.5 * (invTransBounds['minx'].unique()[1] - invTransBounds['maxx'].min())
    ac2fcb = shapely.LineString([   [geometries['transformerPad']['units'].total_bounds[0], geometries['transformerPad']['units'].total_bounds[3] - transSpace[1] + 0.25],
                                    [leftEnd,                                               geometries['transformerPad']['units'].total_bounds[3] - transSpace[1] + 0.25]]) 
    acLargeCables.append(ac2fcb)

    # TODO: invTransSpace is bigger than it should be, as can be seen when rendering this line:
    # spaceInvTrans = conversions.x2m(config['invertertransformer']['unit'])['spacing_m']
    # test = shapely.LineString([[invTransBounds['maxx'].min() + spaceInvTrans[0],    parameters['transformerPad']['units'].total_bounds[1]],
    #                            [invTransBounds['maxx'].min(),                       parameters['transformerPad']['units'].total_bounds[1]]])
    # acLargeCables.append(test)

    return gpd.GeoSeries(acLargeCables)


def makeMediumCables(config, geometries):
    """Create geometry for medium cables required for the plant.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        acMediumCables (GeoSeries): geometries for medium AC cables (large AC cable to North-most inverter-transformer, shared pair-wise by inverter-transformers)
        dcMediumCables (GeoSeries): geometries for medium DC cables (inverter-transformer to nearest stack in pod)
    """

    invTransMeters = conversions.x2m(config['invertertransformer']['unit'])
    sizeInvTrans = invTransMeters['dimensions_m']
    spaceToFCB = invTransMeters['spacing_to_building_m']
    spaceToFCB = invTransMeters['spacing_to_building_m']
    forkliftSpace = conversions.x2m(config['fuel']['rack'])['spacing_m']
    transSpace = conversions.x2m(config['transformer']['unit'])['spacing_m']
    invTransBounds = geometries['fuelCellBuilding']['invTrans'].bounds

    # add medium AC cables between invertertransformers and large supply line
    # go to the midpoint of the leftmost fork towards invertertransformers
    acMediumCables = []
    invTransBounds = geometries['fuelCellBuilding']['invTrans'].bounds
    for i in range(len(invTransBounds['maxx'].unique()))[::2]:
        midpointX = invTransBounds['maxx'].unique()[i] + 0.5 * (invTransBounds['minx'].unique()[i+1] - invTransBounds['maxx'].unique()[i])
        # midPointYMax = invTransBounds['maxy'].unique()[-1] - 0.5 * sizeInvTrans[1]
        midPointYMin = invTransBounds['miny'].unique()[0] + 0.5 * sizeInvTrans[1]
        cable = shapely.LineString([[midpointX,    geometries['transformerPad']['units'].total_bounds[3] - transSpace[1]],
                                    [midpointX,    midPointYMin]])
        acMediumCables.append(cable)

    # add small DC cables between invertertransformers and nearest stack
    dcMediumCables = []
    for x in invTransBounds['minx'].unique()[::2]:
        for y in invTransBounds['maxy'].unique():
            cable = shapely.LineString([[x - forkliftSpace - spaceToFCB,    y - 0.5 * sizeInvTrans[1]],
                                        [x,                                 y - 0.5 * sizeInvTrans[1]]])
            dcMediumCables.append(cable)
    for x in invTransBounds['maxx'].unique()[1::2]:
        for y in invTransBounds['maxy'].unique():
            cable = shapely.LineString([[x + forkliftSpace + spaceToFCB,    y - 0.5 * sizeInvTrans[1]],
                                        [x,                                 y - 0.5 * sizeInvTrans[1]]])
            dcMediumCables.append(cable)
            
    return gpd.GeoSeries(acMediumCables), gpd.GeoSeries(dcMediumCables)


def makeSmallCables(config, geometries):
    """Create geometry for small cables required for the plant.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        acSmallCables(GeoSeries): geometries for small AC cables (medium AC cables to inverter-transformers)
    """

    invTransMeters = conversions.x2m(config['invertertransformer']['unit'])
    sizeInvTrans = invTransMeters['dimensions_m']
    invTransBounds = geometries['fuelCellBuilding']['invTrans'].bounds
        
    # add small AC cables between invertertransformers and supply line
    acSmallCables = []
    for i in range(len(invTransBounds['maxx'].unique()))[::2]:
        for y in invTransBounds['maxy'].unique():
            cable = shapely.LineString([[invTransBounds['maxx'].unique()[i],    y - 0.5 * sizeInvTrans[1]],
                                        [invTransBounds['minx'].unique()[i+1],  y - 0.5 * sizeInvTrans[1]]])
            acSmallCables.append(cable)

    return gpd.GeoSeries(acSmallCables)


def appendCables(geometries, acLCableGeo, acMCableGeo, dcMCableGeo, acSCableGeo):
    geometries['cables'] = {
            'ac': {
                'large': acLCableGeo,
                'medium': acMCableGeo,
                'small': acSCableGeo
            },
            'dc': {
                'medium': dcMCableGeo
            }
    }
    return geometries