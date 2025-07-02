import copy
import json
import math
import helpers.conversions as conversions

def makePod(config, alignment): 
    """
        config: content of config file as dictionary
        alignment: "left" or "right" -- not in use yet (not needed for dimensions)
    """
    pod = { 'dimensions_mm': [0, 0, 0], 
            'grid': config['fuel']['podrack']['grid_per_pod']}

    rack = config['fuel']['rack']

    # each pod has a 2x3x4 rack of stacks
    # - 2 stacks back to back with spacing between stacks
    # - space between racks and invertertransformer
    # - invertertransformer
    pod['dimensions_mm'][0] =   2 * rack['stack']['dimensions_mm'][0] + rack['stack']['spacing_mm'][0] +\
                                config['fuel']['rack']['spacing_mm'] +\
                                config['invertertransformer']['unit']['dimensions_mm'][0]

    # take care of spacing between pods (on the West end)
    if alignment == 'left':
        pod['dimensions_mm'][0] +=  config['fuel']['rack']['spacing_mm']
    if alignment == 'right':
        pod['dimensions_mm'][0] += config['invertertransformer']['unit']['spacing_mm'][0]

    pod['dimensions_mm'][1] = max(  pod['grid'][1] * rack['stack']['dimensions_mm'][1] + 
                                    (pod['grid'][1] - 1) * rack['stack']['spacing_mm'][1] + config['fuel']['rack']['spacing_mm'], 
                                    config['invertertransformer']['unit']['dimensions_mm'][1] + config['invertertransformer']['unit']['spacing_mm'][1])
    print(pod['dimensions_mm'][1]/1000)
    return pod

def makeFuelCellBuilding(config):
    fuelCellBuilding = {'dimensions_mm': [0, 0, 0], 
                        'offset_mm': [0, 0]}

    # grid of pods in building
    podGrid = config['fuel']['podrack']['grid']
    leftPod = makePod(config, 'left')
    rightPod = makePod(config, 'right')
    gridPerPod = config['fuel']['podrack']['grid_per_pod']

    # define width (x-dimension)
    # - space for fuel cell maintenance on the left
    # - alternate left and right aligned pods. 
    # - if the number of columns is even, there are an equal number of each (ceil/floor both round to the same number) 
    # - if the number of columns is odd, we have an extra column of left-aligned (ceil/floor)
    # - the pods take care of required space on the East, no need to add more
    fuelCellBuilding['dimensions_mm'][0] =  math.ceil(podGrid[0]/2) * leftPod['dimensions_mm'][0] +\
                                            math.floor(podGrid[0]/2) * rightPod['dimensions_mm'][0] +\
                                            config['fuel']['rack']['spacing_mm'] # extra spacing in the East
    
    # define length (y-dimension)
    # - space at North end and South end
    # - for each pod: its length (same for left and right aligned) and spacing to the next pod (uses stack spacing)
    fuelCellBuilding['dimensions_mm'][1] =  2 * config['fuel']['rack']['spacing_mm'] +\
                                            podGrid[1] * (leftPod['dimensions_mm'][1])
    # TODO: may have to subtract a little rack spacing here?
    
    # max number of cells that can be accommodated in the available rack space
    # number of pods * number of stacks per pod
    config['fuel']['rack']['stack']['maxCount'] = podGrid[0] * podGrid[1] * gridPerPod[0] * gridPerPod[1] * gridPerPod[2]
    rack = config['fuel']['rack']
    grid = rack['grid_per_rack']
    config['fuel']['rack']['dimensions_mm'] =   [grid[0] * rack['stack']['dimensions_mm'][0] + (grid[0]-1) * rack['stack']['spacing_mm'][0], # cells at front edge of shelf
                                                 grid[1] * rack['stack']['dimensions_mm'][1] + (grid[1]+1) * rack['stack']['spacing_mm'][1], # room left and right of each cell
                                                 grid[2] * rack['stack']['dimensions_mm'][2] + (grid[2]+1) * rack['stack']['spacing_mm'][2]]

    # add building area in square meters
    fcb_dimensions_x_onlyfuelcells = (config['fuel']['rack']['dimensions_mm'][0]/1000+2)*fuelCellBuilding['dimensions_mm'][1]/1000*config['fuel']['podrack']['grid'][0]
    fuelCellBuilding['area'] = {'amount':fcb_dimensions_x_onlyfuelcells, 'unit': 'sqm'}

    return fuelCellBuilding, leftPod, rightPod, config

def moveStructureEast(config, structure, westStructure, jsonFileName):
    # add offset from NW corner
    structure['offset_mm'][0] += westStructure['offset_mm'][0] + westStructure['dimensions_mm'][0]
    structure['offset_mm'][0] += config['general']['pad']['spacing_mm']
    structure['offset_mm'][1] += config['general']['pad']['spacing_mm']
    
    with open(jsonFileName, 'w') as jsonfile:
        json.dump(structure, jsonfile, indent=4)

    return structure

def makeCoolingPad(config, yFCB, cool_count):
    pad = { 'dimensions_mm': [0, 0, 0], 
            'rating': {}, 
            'offset_mm': [0, 0],
            'unit': {   'dimensions_mm': [0, 0, 0],
                        'spacing_mm': [0, 0, 0]}}
    unit = config['cooling']['unit']
    # produce dimensions
    # unit dimensions
    if 'dimensions_with_space_mm' in unit.keys():
        dimensions_with_space_mm = copy.deepcopy(unit['dimensions_with_space_mm']) # needs a deepcopy to avoid overwriting unit when updating pad
    else:    
        dimensions_with_space_mm = [conversions.feetToMillimeters(unit['dimensions_with_space_ft'][0]), 
                                    conversions.feetToMillimeters(unit['dimensions_with_space_ft'][1]), 
                                    conversions.feetToMillimeters(unit['dimensions_with_space_ft'][2])]
    if 'dimensions_mm' in unit.keys():
        dimensions_mm = unit['dimensions_mm']
    else:
        dimensions_mm = [conversions.feetToMillimeters(unit['dimensions_ft'][0]),
                        conversions.feetToMillimeters(unit['dimensions_ft'][1]),
                        conversions.feetToMillimeters(unit['dimensions_ft'][2])]
    spacing_mm = [  (dimensions_with_space_mm[0] - dimensions_mm[0]), 
                    (dimensions_with_space_mm[1] - dimensions_mm[1]), 
                    (dimensions_with_space_mm[2] - dimensions_mm[2])]
    pad['unit']['dimensions_mm'] = dimensions_mm
    pad['unit']['dimensions_with_space_mm'] = dimensions_with_space_mm
    pad['unit']['spacing_mm'] = spacing_mm
    
    # determine grid from input parameters
    count = cool_count
    yUnitWithSpace = pad['unit']['dimensions_mm'][1] + pad['unit']['spacing_mm'][1]
    yUnits = math.ceil(yFCB/yUnitWithSpace)
    xUnits = math.ceil(count/yUnits)
    grid = [xUnits, yUnits]
    print('cooling', 'grid:\t', grid)
    
    config['cooling']['grid'] = grid
    pad['grid'] = grid
    pad['maxCount'] = grid[0] * grid[1]

    # pad dimensions
    for count in range(grid[0]): # add all cols
        pad['dimensions_mm'][0] += dimensions_with_space_mm[0]
    for count in range(grid[1]): # add all rows
        pad['dimensions_mm'][1] += dimensions_with_space_mm[1]
    pad['dimensions_mm'][0] += spacing_mm[0]
    pad['dimensions_mm'][1] += spacing_mm[0]
    pad['dimensions_mm'][1] += spacing_mm[0]
    
    # add building area in square meters
    pad['area'] = {'amount': conversions.xymm2sqm(pad['dimensions_mm']), 'unit': 'sqm'}
    
    if 'rating' in unit.keys() and unit['rating']['rating'] >= 0:
        # cell cost
        pad['rating']['rating'] = int(unit['rating']['rating'] * count)
        pad['rating']['unit'] = 'kWe'

    # add offset from SW corner
    pad['offset_mm'][0] += config['general']['pad']['spacing_mm']
    pad['offset_mm'][1] += config['general']['pad']['spacing_mm']

    config['cooling'] = pad
    with open('intermediateOutputs/coolingPad.json', 'w') as jsonfile:
        json.dump(pad, jsonfile, indent=4)
        
    return pad, config

def makeTransformerPad(config, yFCB, fcb):
    pad = { 'dimensions_mm': [0, 0, 0], 
            'offset_mm': [0, 0, 0], 
            'rating': {}, 
            'unit': {   'dimensions_mm': [0, 0, 0],
                        'spacing_mm': [0, 0, 0]}}
    spacing_mm = config['transformer']['unit']['spacing_mm']
    # want pad to be the same y-dimensions as the fuel building
    # convert from sqft to sqmm, and adjust x-dimension to produce area with given y-dimension
    dimensions_mm = [   (config['transformer']['pad']['area_sqft'] * 92903.04) / yFCB,
                        yFCB,
                        0]
    pad['dimensions_mm'] = dimensions_mm
    pad['unit']['spacing_mm'] = [spacing_mm, spacing_mm, 0]
    pad['unit']['dimensions_mm']  = [dimensions_mm[0] - 2 * spacing_mm[0], dimensions_mm[1] - 2 * spacing_mm[1], 0]
    grid = [1, 1]
    print('transformer', 'grid:\t', grid)
    
    config['transformer']['grid'] = grid
    pad['grid'] = grid
    pad['maxCount'] = grid[0] * grid[1]

    # add building area in square meters
    pad['area'] = {'amount': conversions.xymm2sqm(pad['dimensions_mm']), 'unit': 'sqm'}
    
    # add offset from SW corner
    pad['offset_mm'][0] = config['general']['pad']['spacing_mm'] + fcb['offset_mm'][0] + fcb['dimensions_mm'][0]
    pad['offset_mm'][1] = config['general']['pad']['spacing_mm']

    config['transformer'] = pad
    with open('intermediateOutputs/transformerPad.json', 'w') as jsonfile:
        json.dump(pad, jsonfile, indent=4)
    
    return pad

def makeBuilding(config, buildingType, west=0, south=0):
    building = {'dimensions_mm': [0, 0, 0], 
                'offset_mm': [0, 0]}
    # config['general']['pad']['spacing_mm']
    building['dimensions_mm'] = [   conversions.feetToMillimeters(config[buildingType]['dimensions_ft'][0]),
                                    conversions.feetToMillimeters(config[buildingType]['dimensions_ft'][1]),
                                    conversions.feetToMillimeters(config[buildingType]['dimensions_ft'][2])]
    building['offset_mm'] = [west, south]
    return building

def makeLandPlot(config, coolingPad, fuelCellBuilding, transformerPad, controlBuilding):
    land = {'dimensions_mm': [0, 0, 0], 
            'offset_mm': [0, 0]}
    
    land['dimensions_mm'][0] =  coolingPad['dimensions_mm'][0] + \
                                fuelCellBuilding['dimensions_mm'][0] + \
                                transformerPad['dimensions_mm'][0] + \
                                4 * config['general']['pad']['spacing_mm']
    land['dimensions_mm'][1] =  max(coolingPad['dimensions_mm'][1], fuelCellBuilding['dimensions_mm'][1]) + \
                                controlBuilding['dimensions_mm'][1] + \
                                3 * config['general']['pad']['spacing_mm']
    
    land['area'] = {'amount': conversions.sqm2acres(conversions.xymm2sqm(land['dimensions_mm'])), 'unit': 'acre'}

    config['land'] = land
    
    with open('intermediateOutputs/land.json', 'w') as jsonfile:
        json.dump(land, jsonfile, indent=4)
    return land

def makeH2SupplyPipe(config, coolingPad):
    # approximate length of H2 supply pipe from land boundary to fuel cell building
    pipeIn = 2 * config['general']['pad']['spacing_mm'] + coolingPad['dimensions_mm'][0]
    pipeIn = math.ceil(pipeIn/1000)
    return pipeIn

def computeFCBSmallPipe(config, fuelCellBuilding):
    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    # - for each pod:
    #     - One vertical pipe for each pair of fuel cell columns; so three vertical pipes per pod
    #     - Don't care about horizontal distance between these pipes and the stacks themselves
    #pipeSmFCB = config['fuel']['podrack']['grid'][0]*config['fuel']['podrack']['grid'][1]*gridPerPod[1]*config['fuel']['rack']['dimensions_mm'][2]*2
    pipeSmFCB = config['fuel']['rack']['dimensions_mm'][2]/1000
    #pipeSmFCB = math.ceil(pipeSmFCB/1000)
    pipeSmFCB_tot = config['fuel']['podrack']['grid'][0]*config['fuel']['podrack']['grid'][1]*gridPerPod[1]*pipeSmFCB
    return pipeSmFCB, pipeSmFCB_tot

def computeFCBMedPipe(config, fuelCellBuilding):
    # approximate length for medium pipes in fuel building:
    # - One pipe full length of fuel cell columns for each pod
    #     -Basically full building length minus spacing
    #pipeMedFCB = podColCount*(fuelCellBuilding['dimensions_mm'][1]-config['fuel']['rack']['spacing_mm'])*2# times 2 to put one pipe over each columns of fuel cells # already converted to meters\n",
    pipeMedFCB = (fuelCellBuilding['dimensions_mm'][1]-2*config['fuel']['rack']['spacing_mm'])
    pipeMedFCB = math.ceil(pipeMedFCB/1000)
    pipeMedFCB_tot = config['general']['layout']['x_pod_count']*2*pipeMedFCB
    return pipeMedFCB, pipeMedFCB_tot

def computeFCBLargePipe(config, fuelCellBuilding):
    # approximate length for big pipes in fuel building:
    # - width of fuel building to the last shelf
    pipeLgFCB = fuelCellBuilding['dimensions_mm'][0] - config['fuel']['rack']['spacing_mm']
    pipeLgFCB = math.ceil(pipeLgFCB/1000)
    pipeLgFCB_tot = pipeLgFCB
    return pipeLgFCB, pipeLgFCB_tot

def computeCoolSmallPipe(coolingPad, cool_count):
    #pipeSmCool = cool_count * coolingPad['unit']['spacing_mm'][0]/2
    pipeSmCool = coolingPad['unit']['spacing_mm'][0]/2
    pipeSmCool = math.ceil(pipeSmCool/1000)
    pipeSmCool_tot = cool_count * pipeSmCool
    return pipeSmCool, pipeSmCool_tot

def computeCoolMedPipe(coolingPad):
    #pipeMedCool = coolingPad['grid'][1] * (coolingPad['dimensions_mm'][1] - 2 * coolingPad['unit']['spacing_mm'][1])
    pipeMedCool = (coolingPad['dimensions_mm'][1] - 2 * coolingPad['unit']['spacing_mm'][1])
    pipeMedCool = math.ceil(pipeMedCool/1000)
    pipeMedCool_tot = 2*coolingPad['grid'][0] * pipeMedCool # Multiply by two for hot and cold streams
    
    return pipeMedCool, pipeMedCool_tot

def computeCoolLargePipe(config, coolingPad):
    # approximate length for big pipes on cooling pad:
    # - width of cooling pad plus distance across road to fuel building, but without the spacing left of the first unit
    pipeLgCool = coolingPad['dimensions_mm'][0] + config['general']['pad']['spacing_mm'] - coolingPad['unit']['spacing_mm'][0]
    pipeLgCool = math.ceil(pipeLgCool/1000)
    pipeLgCool_tot = pipeLgCool

    return pipeLgCool, pipeLgCool_tot

def makePipeData(config, coolingPad, fuelCellBuilding, cool_count):
    # approximate length of H2 supply pipe from land boundary to fuel cell building
    pipeIn = makeH2SupplyPipe(config, coolingPad)

    pipeLgFCB, pipeLgFCB_tot = computeFCBLargePipe(config, fuelCellBuilding)
    pipeMedFCB, pipeMedFCB_tot = computeFCBMedPipe(config, fuelCellBuilding)
    pipeSmFCB, pipeSmFCB_tot = computeFCBSmallPipe(config, fuelCellBuilding)

    pipeLgCool, pipeLgCool_tot = computeCoolLargePipe(config, coolingPad)
    pipeMedCool, pipeMedCool_tot = computeCoolMedPipe(coolingPad)
    pipeSmCool, pipeSmCool_tot = computeCoolSmallPipe(coolingPad, cool_count)

    pipes_onerun = {
        "h2_supply_pipe_length_m": pipeIn,
        "fcb_smallpipe_length_onerun_m": pipeSmFCB,
        "fcb_medpipe_length_onerun_m": pipeMedFCB,
        "fcb_largepipe_length_onerun_m": pipeLgFCB,
        "radpad_smallpipe_length_onerun_m": pipeSmCool,
        "radpad_medpipe_length_onerun_m": pipeMedCool,
        "radpad_largepipe_length_onerun_m": pipeLgCool
    }

    pipes_tot = {
        "h2_supply_pipe_length_tot_m": pipeIn,
        "fcb_smallpipe_length_tot_m": pipeSmFCB_tot,
        "fcb_medpipe_length_tot_m": pipeMedFCB_tot,
        "fcb_largepipe_length_tot_m": pipeLgFCB_tot,
        "radpad_smallpipe_length_tot_m": pipeSmCool_tot,
        "radpad_medpipe_length_tot_m": pipeMedCool_tot,
        "radpad_largepipe_length_tot_m": pipeLgCool_tot
    }

    return pipes_onerun,pipes_tot