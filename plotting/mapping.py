# import geometry
# from ..helpers import conversions
from . import geometry
import geopandas as gpd
import math
import pandas as pd
import shapely

def xymm2sqm(dims_mm):
    """Converts to x,y dimensions in mm to square meters"""
    return float(dims_mm[0] * dims_mm[1]) / 1000000

def makePod(config, alignment): 
    """
        Make geometry for a basic left or right pod, as well as some metadata.

        config: content of config file as dictionary
        alignment: "left" or "right" -- not in use yet (not needed for dimensions)

        returns a dictionary containing dimensions, grid, and geometry for a pod
    """

    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000
    sizeStackX = config['fuel']['rack']['stack']['dimensions_mm'][0]/1000
    sizeStackY = config['fuel']['rack']['stack']['dimensions_mm'][1]/1000
    sizeStackZ = config['fuel']['rack']['stack']['dimensions_mm'][2]/1000
    spaceStackX = config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    spaceStackY = config['fuel']['rack']['stack']['spacing_mm'][1]/1000
    spaceStackZ = config['fuel']['rack']['stack']['spacing_mm'][2]/1000
    spaceRackXYZ = config['fuel']['podrack']['spacing_mm']/1000
    sizeInvTransX = config['invertertransformer']['unit']['dimensions_mm'][0]/1000
    sizeInvTransY = config['invertertransformer']['unit']['dimensions_mm'][1]/1000
    spaceInvTransX = config['invertertransformer']['unit']['spacing_mm'][0]/1000
    spaceInvTransY = config['invertertransformer']['unit']['spacing_mm'][1]/1000

    pod =   {   'dimensions_m': [0, 0, 0], 
                'spacing_m': [0, 0, 0], 
                'grid': config['fuel']['podrack']['grid_per_pod'],
                'geometry': 
                {
                    'inverterTransformers': None,   # Geopandas Geoseries containing all inverter-transformers
                    'stacks' : None                 # Geopandas Geoseries containing all stacks
                }
            }
    # TODO: figure out which geometry type works better
    # TODO: figure out if keeping geometry separated by type works better

    sizeRackY = gridPerPod[1] * sizeStackY + (gridPerPod[1] - 1) * spaceStackY
    sizeRackZ = gridPerPod[2] * sizeStackZ + (gridPerPod[2] - 1) * spaceStackZ

    podYDiff = abs(sizeInvTransY - sizeRackY)/2
    
    # add offset for whichever is smaller
    if sizeInvTransY > sizeRackY:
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
        # - offset for spacing around/between stacks
        # - spacing for invertertransformer between rack and invertertransformer
        offsetX =   gridPerPod[0] * sizeStackX + \
                    (gridPerPod[0] - 1) * spaceStackX + \
                    spaceInvTransX

    elif alignment == 'right': # right-oriented pods
        # right-oriented pods start witht he inverter-transformer and don't need an offset for it
        offsetX = 0
        
    pod['geometry']['inverterTransformers'] = gpd.GeoSeries([shapely.box(offsetX, (sizeInvTransY + invTransOffsetY), (sizeInvTransX + offsetX), invTransOffsetY)])

    rackGeo = []
    # add all the fuel stacks
    for rackX in range(gridPerPod[0]):
        for rackY in range(gridPerPod[1]):
            # X offsets for each stack consist of:
            # - offset for stacks within rack
            # - offset for spacing between stacks
            # - width of invertertransformer if right-aligned pod
            # - offset for spacing for invertertransformer if right-aligned pod
            offsetX =   rackX * sizeStackX + \
                        rackX * spaceStackX
            
            if alignment == 'right':
                offsetX +=  sizeInvTransX + \
                            spaceInvTransX

            # Y offsets for each stack consist of:
            # - offset for stacks within rack
            # - offset for spacing between stacks
            # - offset to align racks with invertertransformer
            offsetY =   rackY * sizeStackY + \
                        rackY * spaceStackY + \
                        rackOffsetY
            rackGeo.append(shapely.box(offsetX, (sizeStackY + offsetY), (sizeStackX + offsetX), offsetY))

    pod['geometry']['stacks'] = gpd.GeoSeries(rackGeo)

    geoPolys = gpd.GeoSeries(pd.concat([pod['geometry']['inverterTransformers'], pod['geometry']['stacks']], ignore_index=True))
    bounds = geoPolys.bounds

    pod['dimensions_m'][0] = bounds.maxx.max() - bounds.minx.min()
    pod['dimensions_m'][1] = bounds.maxy.max() - bounds.miny.min()
    pod['dimensions_m'][2] = sizeRackZ

    pod['spacing_m'][0] = max(spaceRackXYZ, forkLiftSpace)
    pod['spacing_m'][1] = max(spaceInvTransY, spaceRackXYZ, spaceStackY)
    pod['spacing_m'][2] = spaceRackXYZ
    
    pod['geometry']['geoseries'] = geoPolys 
    return pod


def addPod(config, fcbOffsetX, fcbOffsetY, gridX, gridY):
    """
        Makes a pod and moves it to the appropriate location. 
        This requires offsets for the Fuel Cell Building and the pod relative to others within the building (gridX/gridY).
        This function also alternates between left-oriented (stacks on left) and right-oriented (stacks on right) pods
        Starts with left to minimize cabling (which is between inverter-transformers)

    Args:
        config: content of config file as dictionary
        fcbOffsetX, fcbOffsetY: x and y offset for the fuel cell building
        gridX/gridY (int): x/y-position on grid for the pod
    """

    # figure out if we need a left (even columns) or right pod (odd columns)
    if gridX % 2 == 0:
        pod = makePod(config, 'left')
    else:
        pod = makePod(config, 'right')

    podDimX =  pod['dimensions_m'][0]
    podDimY =  pod['dimensions_m'][1]
    podSpaceX =  pod['spacing_m'][0]
    podSpaceY =  pod['spacing_m'][1]
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000

    # X offsets for each inverter-transformer consist of:
    # - offset for fuel cell building
    # - offset for left-most forklift space
    # - offset for number of pods left of current
    # - offset for spacing between pods
    offsetX =   fcbOffsetX + \
                forkLiftSpace + \
                gridX * podDimX + \
                gridX * podSpaceX
    
    # Y offsets for each inverter-transformer consist of:
    # - offset for fuel cell building
    # - offset for bottom-most forklift space
    # - offset for number of pods below current
    # - offset for spacing between pods
    offsetY =   fcbOffsetY + \
                forkLiftSpace + \
                gridY * podDimY + \
                gridY * podSpaceY
    
    pod['geometry']['inverterTransformers'] = pod['geometry']['inverterTransformers'].translate(xoff=offsetX, yoff=offsetY)
    pod['geometry']['stacks'] = pod['geometry']['stacks'].translate(xoff=offsetX, yoff=offsetY)
    # TODO: fuel cell building needs to add one extra forkLiftSpace at the end
    return pod


def makeFuelCellBuilding(config, fcbOffsetX, fcbOffsetY):
    fuelCellBuilding = {'dimensions_mm': [0, 0, 0], 
                        'offset_mm': [fcbOffsetX, fcbOffsetY]}
    
    equipment = pd.read_csv('results/equipment_ratings.csv')
    equipment.set_index('Equipment', inplace=True)
    
    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    fcb_count = config['fuel']['rack']['stack']['count']
    invtrans_count = config['invertertransformer']['unit']['count']
    podGrid = config['fuel']['podrack']['grid']
    
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000

    config['fuel']['rack']['stack']['maxCount'] = podGrid[0] * podGrid[1] * gridPerPod[0] * gridPerPod[1] * gridPerPod[2]
    

    # make pod geometries inside fuel cell building
    invTransList = []
    stackList = []
    for gridX in range(podGrid[0]):
        for gridY in range(math.ceil(podGrid[1])):
            pod = addPod(config, fcbOffsetX, fcbOffsetY, gridX, gridY)
            invTransList.append(pod['geometry']['inverterTransformers'])
            stackList.append(pod['geometry']['stacks'])
    geoPolys = gpd.GeoSeries(pd.concat(invTransList+stackList, ignore_index=True))
    bounds = geoPolys.bounds

    # take space for pods (includes bottom and left offset for building and spacing)
    # add the spacing at the top and right
    fuelCellBuilding['dimensions_mm'][0] = 1000 * (bounds.maxx.max() - bounds.minx.min() + forkLiftSpace)
    fuelCellBuilding['dimensions_mm'][1] = 1000 * (bounds.maxy.max() - bounds.miny.min() + forkLiftSpace)
    fuelCellBuilding['dimensions_mm'][2] = 1000 * (pod['dimensions_m'][2] + pod['spacing_m'][2])

    # add building area in square meters
    fuelCellArea =  (fuelCellBuilding['dimensions_mm'][0]/1000 - 2 * forkLiftSpace + 2) * \
                    fuelCellBuilding['dimensions_mm'][1]/1000 * \
                    config['fuel']['podrack']['grid'][0]
    
    # TODO: rename this to be more accurate as it's no longer the actual area; likely referenced in Evan's code somewhere
    fuelCellBuilding['area'] = {
        'amount': fuelCellArea, 
        'unit': 'sqm'
        }
    
    # TODO: duplicating from conversions to make this run but need to figure out packaging weirdness
    totalArea = xymm2sqm(fuelCellBuilding['dimensions_mm'])
    fuelCellBuilding['building_area'] = {
        'amount': totalArea, 
        'unit': 'sqm'
        }
    
    fcbGeo = geometry.metadata_mm2Rectangle_m(fuelCellBuilding)
    fuelCellBuilding['geometry'] = fcbGeo
    fuelCellBuilding['pods'] = {
        'inverterTransformers': gpd.GeoSeries(pd.concat(invTransList, ignore_index=True)),
        'stacks': gpd.GeoSeries(pd.concat(stackList, ignore_index=True))
        }
    return fuelCellBuilding, config

