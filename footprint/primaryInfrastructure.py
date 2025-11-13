"""
File: primaryInfrastructure.py
Author: Andy Berres
Date: June 2025
Description: Create geometry for all the primary components for the plant, i.e. fuel stacks, cooling, inverters, and transformers, as well as their pads and buildings.
"""


import geopandas as gpd
import itertools
import math
import pandas as pd
import shapely
from . import conversions
from . import geometry


def makePod(config, alignment): 
    """
    Make geometry for a basic left or right pod, as well as some metadata.

    Args:
        config (dict): content of config file as dictionary
        alignment (str): "left" or "right"

    Returns:
        pod (dict) dictionary containing dimensions, grid, and geometry for a single pod located at (0,0)
    """

    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    # forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000

    stackMeters = conversions.x2m(config['fuel']['rack']['stack'])
    sizeStack = stackMeters['dimensions_m']
    spaceStack = stackMeters['spacing_m']

    rackMeters = conversions.x2m(config['fuel']['rack'])
    forkLiftSpace = rackMeters['spacing_m']

    invTransMeters = conversions.x2m(config['invertertransformer']['unit'])
    sizeInvTrans = invTransMeters['dimensions_m']
    spaceInvTrans = invTransMeters['spacing_m']
    spaceToFCB = invTransMeters['spacing_to_building_m']

    stackMeters = conversions.x2m(config['fuel']['rack']['stack'])
    sizeStack = stackMeters['dimensions_m']
    spaceStack = stackMeters['spacing_m']

    pod =   {   'dimensions_m': [0, 0, 0], 
                'spacing_m': [0, 0, 0], 
                'grid': config['fuel']['podrack']['grid_per_pod'],
                'geometry': 
                {
                    'inverterTransformers': None,   # Geopandas Geoseries containing all inverter-transformers
                    'stacks' : None                 # Geopandas Geoseries containing all stacks
                }
            }

    sizeRackY = gridPerPod[1] * sizeStack[1] + (gridPerPod[1] - 1) * spaceStack[1]
    sizeRackZ = gridPerPod[2] * sizeStack[2] + (gridPerPod[2] - 1) * spaceStack[2]

    podYDiff = abs(sizeInvTrans[1] - sizeRackY)/2
    
    # add offset for whichever is smaller
    if sizeInvTrans[1] > sizeRackY:
        rackOffsetY = podYDiff
        invTransOffsetY = 0
    else:
        rackOffsetY = 0
        invTransOffsetY = podYDiff

    # each pod has a gridPerPod (2x3x4) rack of stacks
    # - 2 stacks back to back with spacing between stacks
    # - space between racks and invertertransformer
    # - invertertransformer
    # Add inverter-transformers
    if alignment == 'left': # left-oriented pods
        # X offsets for the inverter-transformer consist of:
        # - offset for stacks within rack
        # - offset for spacing between stacks
        # - another forkLiftSpace on the other side of rack
        # - spacing between FCB and inverterTransformer
        offsetX =   gridPerPod[0] * sizeStack[0] + \
                    (gridPerPod[0] - 1) * spaceStack[0] + \
                    forkLiftSpace + \
                    spaceToFCB

    elif alignment == 'right': # right-oriented pods
        # right-oriented pods start with the inverter-transformer and don't need an offset for it
        offsetX = 0
        
    pod['geometry']['inverterTransformers'] = gpd.GeoSeries([shapely.box(offsetX, invTransOffsetY, 
                                                                        sizeInvTrans[0] + offsetX,
                                                                        sizeInvTrans[1] + invTransOffsetY)])

    rackGeo = []
    # add all the fuel stacks
    for rackX in range(gridPerPod[0]):
        for rackY in range(gridPerPod[1]):
            # X offsets for each stack consist of:
            # - offset for stacks within rack
            # - offset for spacing between stacks
            offsetX =   rackX * sizeStack[0] + \
                        rackX * spaceStack[0]
            
            # if right-aligned pod, add
            # - width of invertertransformer
            # - offset for spacing for invertertransformer
            if alignment == 'right':
                offsetX +=  sizeInvTrans[0] + \
                            forkLiftSpace + spaceToFCB

            # Y offsets for each stack consist of:
            # - offset for stacks within rack
            # - offset for spacing between stacks
            # - offset to align racks with invertertransformer
            offsetY =   rackY * sizeStack[1] + \
                        rackY * spaceStack[1] + \
                        rackOffsetY
            rackGeo.append(shapely.box(offsetX, offsetY, sizeStack[0] + offsetX, sizeStack[1] + offsetY))

    pod['geometry']['stacks'] = gpd.GeoSeries(rackGeo)

    geoPolys = gpd.GeoSeries(pd.concat([pod['geometry']['inverterTransformers'], 
                                        pod['geometry']['stacks']], ignore_index=True))
    podBounds = geoPolys.total_bounds

    # total_bounds uses minx, miny, maxx, maxy
    pod['dimensions_m'][0] = podBounds[2] - podBounds[0]
    pod['dimensions_m'][1] = podBounds[3] - podBounds[1]
    pod['dimensions_m'][2] = sizeRackZ

    pod['spacing_m'][0] = 0
    pod['spacing_m'][1] = max(spaceInvTrans[1], spaceStack[1])
    pod['spacing_m'][2] = spaceStack[2] # head room for top rack
    pod['spacing_x_inv_trans_m'] = spaceInvTrans[0]
    pod['spacing_x_stack_m'] = forkLiftSpace

    pod['geometry']['geoseries'] = geoPolys 
    return pod


def addPod(config, gridX, gridY, alignment):
    """
    Makes a pod and moves it to the appropriate location in relation to the building. 
    This requires offsets for the Fuel Cell Building and the pod relative to others within the building (gridX/gridY).
    This function also alternates between left-oriented (stacks on left) and right-oriented (stacks on right) pods
    Starts with left to minimize cabling (which is between inverter-transformers)

    Args:
        config (dict): content of config file as dictionary
        gridX/gridY (int): x/y-position on grid for the pod

    Returns:
        pod (dict): dictionary containing dimensions, grid, and geometry for a pod in the correct within the fuel cell building
        
    """

    # make a pod with the specified alignment
    pod = makePod(config, alignment)

    podDimX =  pod['dimensions_m'][0]
    podDimY =  pod['dimensions_m'][1]
    podSpaceInvTransX =  pod['spacing_x_inv_trans_m']
    podSpaceY =  pod['spacing_m'][1]
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000

    # X offsets for each pod consist of:
    # - forklift spaces for even pods
    # - invertertransformer space for odd pods
    # - width for all pods
    offsetX =   math.floor((gridX + 2) / 2) * forkLiftSpace + \
                math.floor((gridX + 1) / 2) * podSpaceInvTransX + \
                gridX * podDimX 
    
    # Y offsets for each pod consist of:
    # - offset for bottom-most forklift space
    # - offset for number of pods below current
    # - offset for spacing between pods
    offsetY =   forkLiftSpace + \
                gridY * podDimY + \
                gridY * podSpaceY
    
    pod['geometry']['inverterTransformers'] = pod['geometry']['inverterTransformers'].translate(xoff=offsetX, yoff=offsetY)
    pod['geometry']['stacks'] = pod['geometry']['stacks'].translate(xoff=offsetX, yoff=offsetY)
    return pod


def makeFuelCellBuilding(config):
    """
    Makes the fuel cell building as well as the associated invertertransformers and fuel stacks within.

    Args:
        config (dict): content of config file as dictionary

    Returns:
        fuelCellBuilding (dict): dictionary containing dimensions, grid, and geometry for a pod in the correct within the fuel cell building
        config (dict): updated config
        
    """
    ######### TODO add in "bank" as term for column of pods (i.e. 4 banks here)
    fuelCellBuilding = {'dimensions_m': [0, 0, 0],          # building dimensions (minimum) # TODO update after individual geos
                        'offset_mm': [0, 0],                # building offset
                        'geometry': None,                   # building geometry
                        'pods': {
                            'dimensions_m': None,           # individual pod dims
                            'spacing_m': None,              # individual pod spacing
                            'inverterTransformers': {},     # GeoSeries of all inverter-transformers
                            'stacks': {}                    # GeoSeries of all stacks
        }
                        }
    
    equipment = pd.read_csv('results/equipment_ratings.csv')
    equipment.set_index('Equipment', inplace=True)
    
    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    podGrid = config['fuel']['podrack']['grid']
    
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000

    config['fuel']['rack']['stack']['maxCount'] = podGrid[0] * podGrid[1] * gridPerPod[0] * gridPerPod[1] * gridPerPod[2]
    
    # make pod geometries inside fuel cell building
    invTransList = []
    stackList = []
    fcbList = []
    rackList = []
    for gridX in range(podGrid[0]):
        # figure out if we need a left (even columns) or right pod (odd columns)
        # for fewer AC cable trees: start with left pod and restart building merge and make right pods on odd 
        # for fewer buildings: start with right pod and restart building merge and make left pods on even
        if gridX % 2 == 0: # 0 for fewer AC cable trees, 1 for fewer buildings
            alignment = 'left'
        else:
            alignment = 'right'
            rackList = [] # reset for next set of buildings (move this to even for fewer buildings)
        for gridY in range(math.ceil(podGrid[1])):
            pod = addPod(config, gridX, gridY, alignment)
            invTransList.append(pod['geometry']['inverterTransformers'])
            stackList.append(pod['geometry']['stacks'])
            rackList.append(pod['geometry']['stacks'])
            rackGeo = gpd.GeoSeries(pd.concat(rackList, ignore_index=True))
        
        # for each column of racks, create a building
        # merge overlapping buildings
        if gridX % 2 == 0 or gridX == 0 or gridX == podGrid[0] - 1: # 0 for fewer AC cable trees, 1 for fewer buildings
            rackBounds = rackGeo.total_bounds
            fcbList.append(gpd.GeoSeries([shapely.box(  rackBounds[0] - forkLiftSpace, rackBounds[1] - forkLiftSpace, 
                                                        rackBounds[2] + forkLiftSpace, rackBounds[3] + forkLiftSpace)]))

    fuelCellBuilding['pods']['dimensions_m'] = pod['dimensions_m']
    fuelCellBuilding['pods']['spacing_m'] = pod['spacing_m']

    allFCBPolys = gpd.GeoSeries(pd.concat(fcbList, ignore_index=True))
    allFCBBounds = allFCBPolys.total_bounds

    # get bounding box for all fuel cell buildings
    # add the spacing at the top and right
    # total_bounds uses minx, miny, maxx, maxy
    fuelCellBuilding['dimensions_m'][0] = allFCBBounds[2] - allFCBBounds[0]
    fuelCellBuilding['dimensions_m'][1] = allFCBBounds[3] - allFCBBounds[1]
    fuelCellBuilding['dimensions_m'][2] = pod['dimensions_m'][2] + config['fuel']['rack']['headroom_m']

    fuelCellBuilding['area_sqm'] = allFCBPolys.area.sum()
    fuelCellBuilding['geometry'] = allFCBPolys
    fuelCellBuilding['pods']['inverterTransformers']['geometry'] = gpd.GeoSeries(pd.concat(invTransList, ignore_index=True))
    fuelCellBuilding['pods']['stacks']['geometry'] = gpd.GeoSeries(pd.concat(stackList, ignore_index=True))
    # fuelCellBuilding['stack_rack_dimensions_mm'] = rackArea

    return fuelCellBuilding, config


def makeUnits(pad): 
    """
    Create all units that go on a pad based on pad configuration.

    Args:
        pad (dict): dictionary containing dimensions, grid, and spacing requirements for pad and units

    Returns:
        pad (dict): updated dictionary with added geometry for all the units
    """
    maxUnits = pad['unitCount']
    unitDims = pad['unit']['dimensions_m']
    unitSpacing = pad['unit']['spacing_m']
    # intentionally using x offset here because y-offset is 0 for the units but we want a margin
    margin = unitSpacing[0]
    
    unitList = []
    for unitX in range(pad['grid'][0]):
        for unitY in range(pad['grid'][1]):
            unitOffsetX = margin + unitX * (unitDims[0] + unitSpacing[0])
            unitOffsetY = margin + unitY * (unitDims[1] + unitSpacing[1])
            unitPoly = gpd.GeoSeries([shapely.box(unitOffsetX, unitOffsetY, unitDims[0] + unitOffsetX, unitDims[1] + unitOffsetY)])
            unitList.append(unitPoly)
            if len(unitList) >= maxUnits:
                break
        if len(unitList) >= maxUnits:
            break
    pad['unit']['geometry'] = gpd.GeoSeries(pd.concat(unitList, ignore_index=True))
    return pad


def makeCoolingPad(config, yMax):
    """
    Makes the cooling pad as well as the associated units within.

    Args:
        config (dict): content of config file as dictionary
        cool_count (int): number of cooling units needed
        yMax (int): y-dimension of fuel cell building

    Returns:
        pad (dict): dictionary containing dimensions, grid, and geometry for a units in the correct within the cooling pad
        config (dict): updated config
    """
    pad = { 'dimensions_m': [0, 0, 0], 
            'rating': {}, 
            'offset_mm': [0, 0],
            'unit': {
                'dimensions_m': [0, 0, 0],
                'spacing_m': [0, 0, 0],
                'geometry': None
            },
            'geometry': None
        }
    
    cool_count = config['cooling']['unit']['count']

    # determine unit dimensions
    dimSpace = conversions.x2m(config['cooling']['unit'])
    pad['unit']['dimensions_m'] = dimSpace['dimensions_m']
    pad['unit']['spacing_m'] = dimSpace['spacing_m']

    # determine grid and maximum number of units from input parameters
    yUnitWithSpace = pad['unit']['dimensions_m'][1] + pad['unit']['spacing_m'][1]
    # determine number of units per direction
    yUnits = math.floor((yMax - pad['unit']['spacing_m'][1])/yUnitWithSpace) # enforce smaller than FCB
    # yUnits = math.ceil((yMax - pad['unit']['spacing_m'][1])/yUnitWithSpace) # allow bigger than FCB
    xUnits = math.ceil(cool_count/yUnits)
    pad['grid'] = [xUnits, yUnits]
    pad['unitCount'] = cool_count
    pad['maxCount'] = xUnits * yUnits
    if pad['maxCount'] < cool_count:
        print('ALERT: Insufficient cooling units. Something went wrong here.')
    # intentionally using x offset here because y-offset is 0 for the units but we want a margin
    margin = pad['unit']['spacing_m'][0]
    
    # make unit geometries on pad
    pad = makeUnits(pad)

    # compute pad dimensions and make geometry
    padBounds = pad['unit']['geometry'].total_bounds
    # take space for pods and add the spacing at the top and right
    # total_bounds uses minx, miny, maxx, maxy
    pad['dimensions_m'][0] = padBounds[2] - padBounds[0] + 2 * margin
    pad['dimensions_m'][1] = padBounds[3] - padBounds[1] + 2 * margin
    pad['dimensions_m'][2] = pad['unit']['dimensions_m'][2] + pad['unit']['spacing_m'][2]

    pad['geometry'] = gpd.GeoSeries([shapely.box(   0, 0, 
                                                    padBounds[2] + margin, 
                                                    padBounds[3] + margin)])
    
    # add pad area in square meters
    pad['area'] = {'amount': pad['dimensions_m'][0] * pad['dimensions_m'][1], 'unit': 'sqm'}
    
    # # add rating
    # if 'rating' in pad['unit'].keys() and pad['unit']['rating']['rating'] >= 0:
    #     # cell cost
    #     pad['rating']['rating'] = int(pad['unit']['rating']['rating'] * cool_count)
    #     pad['rating']['unit'] = 'kWe'

    # config['cooling'] = pad
    config['cooling']['grid'] = [xUnits, yUnits]
    config['cooling']['unit']['cool_count'] = cool_count
        
    return pad, config


def makeSingleTransformerPad(config, yMax):   
    """
    Makes the transformer pad as well as the associated unit within.
    This function assumes a single transformer element (grid = [1,1]). 
    For other arrangements, a modified version of makeCoolingPad() will be needed.

    Args:
        config (dict): content of config file as dictionary
        yMax (int): y-dimension of fuel cell building

    Returns:
        pad (dict): dictionary containing dimensions, grid, and geometry for a units in the correct within the transformer pad
    """
    if config['transformer']['unit']['grid'] != [1, 1]:
        print("Warning: the configured transformer grid is not 1x1. Quitting.")
        return
    
    pad = { 'dimensions_m': [0, 0, 0], 
            'offset_m': [0, 0, 0], 
            'rating': {}, 
            'unit': {  'dimensions_m': [0, 0, 0],
                        'spacing_m': [0, 0, 0],
                        'geometry': None
                },
            'geometry': None
        }
    
    # want pad to be the same y-dimensions as the fuel building
    # config['transformer']['pad']['area_sqft'] has the square footage for the transformer, not including spacing
    # determine unit dimensions first, then adapt the pad width (x-direction)
    # make the polygon
    spacing_m = [x / 1000 for x in config['transformer']['unit']['spacing_mm']]
    pad['unit']['dimensions_m'][1] = yMax - 2 * spacing_m[0]
    pad['unit']['dimensions_m'][0] = (conversions.sqft2sqmm(config['transformer']['pad']['area_sqft']) / 1000000) / pad['unit']['dimensions_m'][1]

    unitPoly = gpd.GeoSeries([shapely.box(  spacing_m[0], spacing_m[1],
                                            pad['unit']['dimensions_m'][0] + spacing_m[0],
                                            pad['unit']['dimensions_m'][1] + spacing_m[1])])
    pad['unit']['geometry'] = unitPoly

    # then determine pad dimensions based on unit dimensions and make the polygon
    pad['dimensions_m'][0] = pad['unit']['dimensions_m'][0] + 2 * spacing_m[0]
    pad['dimensions_m'][1] = pad['unit']['dimensions_m'][1] + 2 * spacing_m[1]
    padPoly = gpd.GeoSeries([shapely.box(0, 0, pad['dimensions_m'][0], pad['dimensions_m'][1])])
    pad['geometry'] = padPoly

    # add pad area in square meters
    pad['area'] = {'amount': pad['dimensions_m'][0] * pad['dimensions_m'][1], 'unit': 'sqm'}
    
    return pad


def moveStructures(config, coolingPad, fuelCellBuilding, transformerPad, controlBuilding, securityGate):

    spacing_m = config['general']['pad']['spacing_m']
    roadWidth = config['general']['pad']['roadWidth']
    roadMargin = config['general']['pad']['roadMargin']

    # move cooling pad to make space for road
    coolingPadGeo = coolingPad['geometry'].translate(spacing_m, spacing_m)
    coolingUnitGeo = coolingPad['unit']['geometry'].translate(spacing_m, spacing_m)

    # move fuel cell building next to cooling pad with space for another road in between
    fcbGeo = fuelCellBuilding['geometry'].translate(spacing_m + coolingPadGeo.total_bounds[2], spacing_m)
    fcbStackGeo = fuelCellBuilding['pods']['stacks']['geometry'].translate(spacing_m + coolingPadGeo.total_bounds[2], spacing_m)
    fcbInvTransGeo = fuelCellBuilding['pods']['inverterTransformers']['geometry'].translate(spacing_m + coolingPadGeo.total_bounds[2], spacing_m)

    # move transformer next to fuel cell building with space for another road in between
    transPadGeo = transformerPad['geometry'].translate(spacing_m + fcbGeo.total_bounds[2], spacing_m)
    transUnitGeo = transformerPad['unit']['geometry'].translate(spacing_m + fcbGeo.total_bounds[2], spacing_m)

    # move control building north of cooling pad
    controlGeo = controlBuilding['geometry'].translate(spacing_m, spacing_m + coolingPadGeo.total_bounds[3])

    # move security gate to north east corner of the area
    securityGeo = securityGate['geometry']
    securityGeo = securityGeo.translate(transPadGeo.total_bounds[2] - (securityGeo.total_bounds[2] - securityGeo.total_bounds[0]), 
                                        controlGeo.total_bounds[3] + 0.5 * roadMargin)

    # get the total extent of main elements and create a land plot around them.
    # add in spacing on all sides
    elementBounds = pd.concat([coolingPadGeo, fcbGeo, transPadGeo, controlGeo]).total_bounds
    spacings = [x * spacing_m for x in [-1, -1, 1, 1]]
    elementBounds = [sum(x) for x in itertools.zip_longest(elementBounds, spacings)]
    landGeo = geometry.total_bounds2Poly(elementBounds)

    geometries = {
        'general': config['general'],
        'coolingPad': {
            'pad': coolingPadGeo,
            'units': coolingUnitGeo,
            'grid': config['cooling']['grid']
        },
        'fuelCellBuilding': {
            'building': fcbGeo,
            'stacks': fcbStackGeo, # flat geometry
            'invTrans': fcbInvTransGeo,
            'podGrid': config['fuel']['podrack']['grid'],
            'buildingHeight': fuelCellBuilding['dimensions_m'][2],
            'nStacks': len(fcbStackGeo) * config['fuel']['podrack']['grid_per_pod'][2] # adding vertical stacking here
        },
        'transformerPad': {
            'pad': transPadGeo,
            'units': transUnitGeo
        },
        'controlBuilding': controlGeo,
        'securityGate': securityGeo,
        'land': landGeo
    }

    return geometries
