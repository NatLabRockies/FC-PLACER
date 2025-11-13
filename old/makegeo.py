import geopandas as gpd
import math
import matplotlib.pyplot as plt
import numpy as np
import shapely
import footprint.geometry as geometry

def addPod(gridX, gridY, config, fuelCellBuilding):
    """Makes geometry for a pods, alternating left-oriented (stacks on left) and right-oriented (stacks on right) pods
    Starts with left to minimize cabling (which is between inverter-transformers )

    Args:
        gridX (int): x-position on grid for pod
        gridY (int): y-position on grid for pod
    """
    podPolys = []
    fcbOffsetX = fuelCellBuilding['offset_mm'][0]/1000
    fcbOffsetY = fuelCellBuilding['offset_mm'][1]/1000
    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000
    sizeInvTransX = config['invertertransformer']['unit']['dimensions_mm'][0]/1000
    sizeInvTransY = config['invertertransformer']['unit']['dimensions_mm'][1]/1000
    spacingInvTransX = config['invertertransformer']['unit']['spacing_mm'][0]/1000
    spacingInvTransY = config['invertertransformer']['unit']['spacing_mm'][1]/1000
    sizeInvTransY = config['invertertransformer']['unit']['dimensions_mm'][1]/1000
    sizeStackX = config['fuel']['rack']['stack']['dimensions_mm'][0]/1000
    sizeStackY = config['fuel']['rack']['stack']['dimensions_mm'][1]/1000
    spaceStackX = config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    spaceStackY = config['fuel']['rack']['stack']['spacing_mm'][1]/1000
    spaceRackY = config['fuel']['rack']['spacing_mm']/1000
    
    # update y-spacing between stacks or inverters, depending on dimensions
    # compare 
    # - y-dimension of stacks with all spacing (between each pair, plus half above plus half below)
    # - y-dimension of invertertransformer with half space above and half space below
    # if stacks bigger, update spacing for invertertransformer
    if gridPerPod[1] * (sizeStackY + spaceStackY) > sizeInvTransY + spacingInvTransY:
        racksBigger = True
        sizePodY = gridPerPod[1] * sizeStackY + (gridPerPod[1] - 1) * spaceStackY
        spacingInvTransY = sizePodY + spaceRackY - sizeInvTransY
        spacePodY = spacingInvTransY
        # print('podY', podY, 'spaceRackY', spaceRackY, 'spacingInvTransY', spacingInvTransY, 'sizeInvTransY', sizeInvTransY)
    # else, update spacing for stacks
    else:
        racksBigger = False
        sizePodY = sizeInvTransY + spacingInvTransY
        spaceRackY = sizeInvTransY + spacingInvTransY - (gridPerPod[1] * sizeStackY + (gridPerPod[1] - 1) * spaceStackY)
        spacePodY = spaceRackY
        # print('podY', podY, 'spaceRackY', spaceRackY, 'spacingInvTransY', spacingInvTransY, 'sizeInvTransY', sizeInvTransY)
    
    # left pod width consist of:
    # - width of rack with fuel stacks
    # - forklift access on each side of rack (2x spacing)
    # - width of invertertransformer
    leftPodX =      gridPerPod[0] * sizeStackX + (gridPerPod[0] - 1) * spaceStackX + \
                    2 * forkLiftSpace + \
                    sizeInvTransX
    # right pod width consist of:
    # - spacing between invertertransformers
    # - width of invertertransformer
    # - forklift access on each side of rack (2x spacing)
    # - width of rack with fuel stacks
    rightPodX =     spacingInvTransX + \
                    sizeInvTransX + \
                    forkLiftSpace + \
                    gridPerPod[0] * sizeStackX + (gridPerPod[0] - 1) * spaceStackX
    # TODO: fuel cell building needs to add one extra forkLiftSpace at the end
    
    # Y offsets for each inverter-transformer consist of:
    # - offset for fuel cell building
    # - offset for number of pods below current
    # - offset for spacing between pods
    offsetY =   fcbOffsetY + \
                forkLiftSpace + \
                gridY * sizeInvTransY + \
                gridY * spacingInvTransY
    
    # if rack setup takes up more space than invertertransformers, add a little extra margin for better alignment
    if racksBigger:
        offsetY += 0.5 * (sizePodY - sizeInvTransY)
    
    # Add inverter-transformers
    if gridX % 2 == 0: # left-oriented pods
        # X offsets for each inverter-transformer consist of:
        # - offset for fuel cell building
        # - offset for left-oriented pods left of current
        # - offset for right-oriented pods left of current
        # - forklift access on each side of rack (2x spacing)
        # - offset for stacks within rack
        # - offset for spacing around/between stacks
        offsetX =   fcbOffsetX + \
                    math.ceil(gridX/2) * leftPodX + \
                    math.floor(gridX/2) * rightPodX + \
                    2 * forkLiftSpace + \
                    gridPerPod[0] * sizeStackX + \
                    (gridPerPod[0] - 1) * spaceStackX
        
        podPolys.append(shapely.box(offsetX, (sizeInvTransY+offsetY), (sizeInvTransX+offsetX), offsetY))

    else: # right-oriented pods
        # X offsets for each inverter-transformer consist of:
        # - offset for fuel cell building
        # - offset for left-oriented pods left of current
        # - offset for right-oriented pods left of current
        # - spacing between invertertransformers
        offsetX =   fcbOffsetX + \
                    math.ceil(gridX/2) * leftPodX + \
                    math.floor(gridX/2) * rightPodX + \
                    spacingInvTransX
        
        podPolys.append(shapely.box(offsetX, (sizeInvTransY+offsetY), (sizeInvTransX+offsetX), offsetY))

    # add all the fuel stacks
    for rackX in range(gridPerPod[0]):
        for rackY in range(gridPerPod[1]):
            # X offsets for each stack consist of:
            # - offset for fuel cell building
            # - offset for left-oriented pods left of current
            # - offset for right-oriented pods left of current
            # - width of invertertransformer
            # - offset for forklift access
            # - offset for stacks within rack
            # - offset for spacing between stacks
            offsetX =   fcbOffsetX + \
                        math.ceil(gridX/2) * leftPodX + \
                        math.floor(gridX/2) * rightPodX + \
                        (gridX % 2) * sizeInvTransX + \
                        forkLiftSpace + \
                        rackX * sizeStackX + \
                        rackX * spaceStackX
            
            # - extra offset for spacing between invertertransformers for right pods
            if gridX % 2 == 1:
                offsetX += spacingInvTransX

            # # Y offsets for each stack consist of:
            # # - offset for fuel cell building
            # # - offset for forklift access
            # # - offset for number of pods below current
            # # - offset for stacks within rack
            # # - offset for spacing between stacks
            offsetY =   fcbOffsetY + \
                        forkLiftSpace + \
                        gridY * (gridPerPod[1] * sizeStackY + (gridPerPod[1] - 1) * spaceStackY + spaceRackY) + \
                        rackY * sizeStackY + \
                        rackY * spaceStackY
            
            # if rack setup takes up less space than invertertransformers, add a little extra margin for better alignment
            if not racksBigger:
                offsetY += 0.5 * spaceRackY

            podPolys.append(shapely.box(offsetX, (sizeStackY+offsetY), (sizeStackX+offsetX), offsetY))
    # TODO probably subtract 1* rack spacing from total in fcb setup
    return podPolys, sizePodY, spacePodY

def addUnits(unitPad, unitType, cool_count=0):
    unitCount = 0
    units = []
    if unitType == 'coolingunit':
        unitLimit = cool_count
    else:
        unitLimit = unitPad['maxCount']
    for unitX in range(unitPad['grid'][0]):
        for unitY in range(unitPad['grid'][1]):
            unit = unitPad['unit']
            unit['offset_mm'] = [0, 0]
            if isinstance(unit['spacing_mm'][0], list):
                unit['spacing_mm'] = unit['spacing_mm'][0]
            unit['offset_mm'][0] = unitPad['offset_mm'][0] + unit['spacing_mm'][0] + \
                                   unitX * (unit['dimensions_mm'][0] + unit['spacing_mm'][0])
            unit['offset_mm'][1] = unitPad['offset_mm'][1] + unit['spacing_mm'][1] + \
                                   unitY * (unit['dimensions_mm'][1] + unit['spacing_mm'][1])
            if unitType == 'coolingunit':
                unit['offset_mm'][1] += unit['spacing_mm'][0]
            units.append(geometry.metadata_mm2Rectangle_m(unit))
            unitCount += 1
            if unitCount >= unitLimit:
                break
        if unitCount >= unitLimit:
            break
    return units

def addParking(polys, config, controlBuildingPoly):
    ctrl = geometry.getDims_m(controlBuildingPoly)
    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadMargin = (spacing_m - roadWidth) / 2
    parkingSpot = config['general']['parking']['spot_dimensions_m']
    nSpots = config['general']['parking']['spots']
    xPark = nSpots/2 * parkingSpot[0]
    # box definition of polygon: xmin, ymin, xmax, ymax
    parkPolys = [   shapely.box(ctrl[1][0] + roadMargin,                ctrl[0][1],
                                ctrl[1][0] + xPark + 3 * roadMargin,    ctrl[1][1]),
                    shapely.box(ctrl[1][0],                             ctrl[0][1] + 0.5 * (ctrl[1][1] - ctrl[0][1]) - 0.5 * roadWidth,
                                ctrl[1][0] + roadMargin,                ctrl[0][1] + 0.5 * (ctrl[1][1] - ctrl[0][1]) + 0.5 * roadWidth)]
    
    # parking spot outlines    
    xOffset = ctrl[1][0] + 2 * roadMargin 
    parkLines = [   shapely.LineString([    [xOffset,                               ctrl[0][1] + roadMargin],
                                            [xOffset + nSpots/2 * parkingSpot[0],   ctrl[0][1] + roadMargin]]),
                    shapely.LineString([    [xOffset,                               ctrl[1][1] - roadMargin],
                                            [xOffset + nSpots/2 * parkingSpot[0],   ctrl[1][1] - roadMargin]]),
                    shapely.LineString([    [xOffset,   ctrl[0][1] + roadMargin],
                                            [xOffset,   ctrl[0][1] + roadMargin + parkingSpot[1]]]),
                    shapely.LineString([    [xOffset,   ctrl[1][1] - roadMargin - parkingSpot[1]],
                                            [xOffset,   ctrl[1][1] - roadMargin]])]
    for spot in range(nSpots):
        if spot % 2 == 0:
            xOffset += parkingSpot[0]
            yOffset = ctrl[0][1] + roadMargin
            parkLines.append(shapely.LineString([   [xOffset,  yOffset],
                                                    [xOffset,  yOffset + parkingSpot[1]]]))
        else:
            yOffset = ctrl[1][1] - roadMargin - parkingSpot[1]
            parkLines.append(shapely.LineString([   [xOffset,  yOffset],
                                                    [xOffset,  yOffset + parkingSpot[1]]]))
    return parkPolys, parkLines

def addRoads(polys, config, landPoly, coolingPadPoly, fuelCellBuildingPoly, transformerPadPoly, controlBuildingPoly, parkPolys):
    land = geometry.getDims_m(landPoly)
    cool = geometry.getDims_m(coolingPadPoly)
    fcb = geometry.getDims_m(fuelCellBuildingPoly)
    trans = geometry.getDims_m(transformerPadPoly)
    ctrl = geometry.getDims_m(controlBuildingPoly)
    park = geometry.getDims_m(parkPolys[-2])
    if fcb[1][1] > cool[1][1]:
        bigY = fcb
    else:
        bigY = cool
    roadPolys = []
    dashedLines = []
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadMargin = (spacing_m - roadWidth) / 2
    parkingSpot = config['general']['parking']['spot_dimensions_m']
    nSpots = config['general']['parking']['spots']
    xPark = nSpots/2 * parkingSpot[0]
    # box definition of polygon: xmin, ymin, xmax, ymax
    westRoad = shapely.box(     land[0][0] + roadMargin,                land[0][1] + roadMargin, 
                                land[0][0] + roadMargin + roadWidth,    land[1][1] - roadMargin)
    # westRoad = shapely.box(     land[0][0] + roadMargin,                land[0][1] + roadMargin,              # version just looping around the structures
    #                             land[0][0] + roadMargin + roadWidth,    bigY[1][1] + roadMargin + roadWidth)
    southRoad = shapely.box(    land[0][0] + roadMargin + roadWidth,    land[0][1] + roadMargin, 
                                land[1][0] - roadMargin - roadWidth,    land[0][1] + roadMargin + roadWidth)
    eastRoad = shapely.box(     land[1][0] - roadMargin - roadWidth,    land[0][1] + roadMargin, 
                                land[1][0] - roadMargin,                bigY[1][1] + roadMargin + roadWidth)
    midRoad = shapely.box(      land[0][0] + roadMargin + roadWidth,    bigY[1][1] + roadMargin, 
                                land[1][0] - roadMargin - roadWidth,    bigY[1][1] + roadMargin + roadWidth)
    northRoad = shapely.box(    land[0][0] + roadMargin + roadWidth,    land[1][1] - roadMargin - roadWidth, 
                                land[1][0] - 0.2,                       land[1][1] - roadMargin)
    coolFcbRoad = shapely.box(  cool[1][0] + roadMargin,                bigY[0][1] - roadMargin, 
                                fcb[0][0] - roadMargin,                 bigY[1][1] + roadMargin)
    fcbTransRoad = shapely.box( fcb[1][0] + roadMargin,                 bigY[0][1] - roadMargin, 
                                trans[0][0] - roadMargin,               bigY[1][1] + roadMargin)
    parkRoad = shapely.box(     park[1][0],                             park[0][1] + roadMargin,
                                park[1][0] + roadWidth,                 park[1][1] - roadMargin)       
    # outRingLine = shapely.box(land[0][0] + roadMargin + 0.5 * roadWidth, land[0][1] + roadMargin + 0.5 * roadWidth, 
    #                           land[1][0] - roadMargin - 0.5 * roadWidth, land[1][1] - roadMargin - 0.5 * roadWidth)
    # inRingLine = shapely.box(cool[1][0] + roadMargin + 0.5 * roadWidth, land[0][1] + roadMargin + 0.5 * roadWidth, 
    #                          fcb[1][0] + roadMargin + 0.5 * roadWidth, land[1][1] - roadMargin - 0.5 * roadWidth)
    roadPolys.append(westRoad)
    roadPolys.append(southRoad)
    roadPolys.append(eastRoad)
    roadPolys.append(midRoad)
    roadPolys.append(northRoad)
    roadPolys.append(coolFcbRoad)
    roadPolys.append(fcbTransRoad)
    roadPolys.append(parkRoad)
    outRingLine = shapely.LineString([  [land[0][0] + roadMargin + 0.5 * roadWidth,     land[0][1] + roadMargin + 0.5 * roadWidth],
                                        [land[1][0] - roadMargin - 0.5 * roadWidth,     land[0][1] + roadMargin + 0.5 * roadWidth],
                                        [land[1][0] - roadMargin - 0.5 * roadWidth,     bigY[1][1] + roadMargin + 0.5 * roadWidth],
                                        [land[0][0] + roadMargin + 0.5 * roadWidth,     bigY[1][1] + roadMargin + 0.5 * roadWidth],
                                        [land[0][0] + roadMargin + 0.5 * roadWidth,     land[0][1] + roadMargin + 0.5 * roadWidth]])
    westRoadLine = shapely.LineString([ [land[0][0] + roadMargin + 0.5 * roadWidth,     land[1][1] - roadMargin - 0.5 * roadWidth],
                                        [land[0][0] + roadMargin + 0.5 * roadWidth,     bigY[1][1] + roadMargin + roadWidth]])
    northRoadLine = shapely.LineString([[land[0][0] + roadMargin + 0.5 * roadWidth,     land[1][1] - roadMargin - 0.5 * roadWidth],
                                        [land[1][0],                                    land[1][1] - roadMargin - 0.5 * roadWidth]])
    coolFcbLine = shapely.LineString([  [cool[1][0] + roadMargin + 0.5 * roadWidth,     land[0][1] + roadMargin + roadWidth],
                                        [cool[1][0] + roadMargin + 0.5 * roadWidth,     bigY[1][1] + roadMargin]])
    fcbTransLine = shapely.LineString([ [fcb[1][0] + roadMargin + 0.5 * roadWidth,      land[0][1] + roadMargin + roadWidth],
                                        [fcb[1][0] + roadMargin + 0.5 * roadWidth,      bigY[1][1] + roadMargin]])
    parkLine = shapely.LineString([     [park[1][0] + 0.5 * roadWidth,                  park[0][1] + roadMargin],
                                        [park[1][0] + 0.5 * roadWidth,                  park[1][1] - roadMargin]])   
    dashedLines.append(outRingLine)
    dashedLines.append(westRoadLine)
    dashedLines.append(northRoadLine)
    dashedLines.append(coolFcbLine)
    dashedLines.append(fcbTransLine)
    dashedLines.append(parkLine)
    stopLines = [
        shapely.LineString([    [cool[1][0] + roadMargin,                       land[0][1] + roadMargin + roadWidth],   # south cool/fcb
                                [cool[1][0] + roadMargin + 0.5 * roadWidth,     land[0][1] + roadMargin + roadWidth]]),
        shapely.LineString([    [cool[1][0] + roadMargin + 0.5 * roadWidth,     bigY[1][1] + roadMargin],               # north cool/fcb
                                [cool[1][0] + roadMargin + roadWidth,           bigY[1][1] + roadMargin]]),
        shapely.LineString([    [fcb[1][0] + roadMargin,                        land[0][1] + roadMargin + roadWidth],   # south fcb/trans
                                [fcb[1][0] + roadMargin + 0.5 * roadWidth,      land[0][1] + roadMargin + roadWidth]]),
        shapely.LineString([    [fcb[1][0] + roadMargin + 0.5 * roadWidth,      bigY[1][1] + roadMargin],               # north fcb/trans
                                [fcb[1][0] + roadMargin + roadWidth,            bigY[1][1] + roadMargin]]),
        shapely.LineString([    [land[0][0] + roadMargin,                       bigY[1][1] + roadMargin + roadWidth],   # south control
                                [land[0][0] + roadMargin + 0.5 * roadWidth,     bigY[1][1] + roadMargin + roadWidth]]),
        shapely.LineString([    [park[1][0],                                    park[1][1] - roadMargin],   # south park
                                [park[1][0] + 0.5 * roadWidth,                  park[1][1] - roadMargin]]),
        shapely.LineString([    [park[1][0] + 0.5 * roadWidth,                  park[0][1] + roadMargin],   # north park
                                [park[1][0] + roadWidth,                        park[0][1] + roadMargin]])

    ]
    return roadPolys, dashedLines, stopLines

def addPond(x, y, s, t):
    """ Make a Pond
    x: x offset
    y: y offset
    s: x scaling
    t: y scaling
    """
    poly = shapely.Polygon([(x-s*32, y), (x-s*20, y+t*5), (x, y-t*2), (x+s*20, y+t*2), (x+s*30, y-t*6), (x-s*5, y-t*2), (x-s*15, y-t*8), (x-s*30, y)])
    dilated = poly.buffer(30)
    eroded = dilated.buffer(-20)
    return eroded

def addFuelPipes(config, coolingPad, landPoly, coolingPadPoly, fuelCellBuildingPoly, cool_count):
    land = geometry.getDims_m(landPoly)
    cool = geometry.getDims_m(coolingPadPoly)
    fcb = geometry.getDims_m(fuelCellBuildingPoly)
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    coolW = coolingPad['unit']['dimensions_mm'][0]/1000
    coolSpace = coolingPad['unit']['spacing_mm'][0]/1000
    coolGrid = config['cooling']['grid']
    coolH = coolingPad['unit']['dimensions_mm'][1]/1000
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000
    sizeInvTransX = config['invertertransformer']['unit']['dimensions_mm'][0]/1000
    spacingInvTransX = config['invertertransformer']['unit']['spacing_mm'][0]/1000
    sizeStackX = config['fuel']['rack']['stack']['dimensions_mm'][0]/1000
    spaceStackX = config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    forkliftSpace = config['fuel']['rack']['spacing_mm']/1000
    rackWidth = 2 * sizeStackX + spaceStackX

    # add hydrogen inlet pipe to east end of fuel cell building
    h2Supply = shapely.LineString([ [land[0][0] - 1,                      cool[1][1] + 0.5 * roadWidth],
                                    [fcb[0][0] + 0.7 * forkliftSpace,     cool[1][1] + 0.5 * roadWidth],
                                    [fcb[0][0] + 0.7 * forkliftSpace,     fcb[1][1] - 0.7 * forkliftSpace],
                                    [fcb[1][0] - 0.7 * forkliftSpace,     fcb[1][1] - 0.7 * forkliftSpace]])
    
    # cooling pad to east end of FCB (North/cold)
    warmPipesLarge = shapely.LineString([   [cool[0][0] + coolW + coolSpace,    cool[1][1] + 0.5 * coolSpace],
                                            [fcb[0][0] + 0.3 * forkliftSpace,   cool[1][1] + 0.5 * coolSpace],
                                            [fcb[0][0] + 0.3 * forkliftSpace,   fcb[1][1] - 0.7 * forkliftSpace],
                                            [fcb[1][0] - 0.6 * forkliftSpace,   fcb[1][1] - 0.7 * forkliftSpace]])
    
    # cooling pad to east end of FCB (South/warm)
    coldPipesLarge = shapely.LineString([   [cool[0][0] + 0.5 * coolSpace,      cool[0][1] - 0.5 * coolSpace],
                                            [fcb[0][0] + 0.3 * forkliftSpace,   cool[0][1] - 0.5 * coolSpace],
                                            [fcb[0][0] + 0.3 * forkliftSpace,   fcb[0][1] + 0.7 * forkliftSpace],
                                            [fcb[1][0] - 0.6 * forkliftSpace,   fcb[0][1] + 0.7 * forkliftSpace]])
                                            
    warmPipesMedium = []
    coldPipesMedium = []
    mixedPipesMedium = []
    for i in range(config['general']['layout']['x_pod_count']):
        offset = math.ceil(i/2) * (2 * sizeInvTransX + 2 * forkLiftSpace + spacingInvTransX + rackWidth) + math.floor(i/2 + 1) * forkLiftSpace + math.floor(i/2) * rackWidth
        left = shapely.LineString([ [fcb[0][0] + offset - 0.3 * forkliftSpace,              fcb[1][1] - 0.7 * forkliftSpace],
                                    [fcb[0][0] + offset - 0.3 * forkliftSpace,              fcb[0][1] + 0.7 * forkliftSpace]])
        right = shapely.LineString([[fcb[0][0] + offset + rackWidth + 0.3 * forkliftSpace,  fcb[1][1] - 0.7 * forkliftSpace],
                                    [fcb[0][0] + offset + rackWidth + 0.3 * forkliftSpace,  fcb[0][1] + 0.7 * forkliftSpace]])
        mixedPipesMedium.append(left)
        mixedPipesMedium.append(right)
        
    for i in range(coolGrid[0]):
        offsetLeft4Cold = i * (coolSpace + coolW) + 0.7 * coolSpace
        offsetLeft4Hot = (i + 1) * (coolSpace + coolW) + 0.3 * coolSpace
        if i < coolGrid[0]-1:
            coldH = (coolGrid[1] - 1) * coolH + 2 * coolSpace
        else:
            coldH = (cool_count % coolGrid[1] - 1) * coolH + 2 * coolSpace
        hotH = 3 * coolH + 2 * coolSpace
        coldPipe = shapely.LineString([ [cool[0][0] + offsetLeft4Cold,  cool[0][1] - 0.5 * coolSpace],
                                        [cool[0][0] + offsetLeft4Cold,  cool[0][1] + coldH]])
        hotPipe = shapely.LineString([ [cool[0][0] + offsetLeft4Hot,  cool[1][1] + 0.5 * coolSpace],
                                        [cool[0][0] + offsetLeft4Hot,  cool[1][1] - hotH]])
        warmPipesMedium.append(hotPipe)
        coldPipesMedium.append(coldPipe)
        
    return h2Supply, warmPipesLarge, coldPipesLarge, warmPipesMedium, coldPipesMedium, mixedPipesMedium

def addCables(sizePodY, spacePodY, config, fuelCellBuilding, transformerPad, landPoly, fuelCellBuildingPoly, transformerPadPoly):
    land = geometry.getDims_m(landPoly)
    fcb = geometry.getDims_m(fuelCellBuildingPoly)
    trans = geometry.getDims_m(transformerPadPoly)
    transSpace = transformerPad['unit']['spacing_mm'][0]/1000
    # roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    gridPerPod = config['fuel']['podrack']['grid_per_pod']
    podGrid = fuelCellBuilding['podGrid']
    forkLiftSpace = config['fuel']['rack']['spacing_mm']/1000
    sizeInvTransX = config['invertertransformer']['unit']['dimensions_mm'][0]/1000
    sizeInvTransY = config['invertertransformer']['unit']['dimensions_mm'][1]/1000
    spacingInvTransX = config['invertertransformer']['unit']['spacing_mm'][0]/1000
    spacingInvTransY = config['invertertransformer']['unit']['spacing_mm'][1]/1000
    sizeInvTransY = config['invertertransformer']['unit']['dimensions_mm'][1]/1000
    sizeStackX = config['fuel']['rack']['stack']['dimensions_mm'][0]/1000
    sizeStackY = config['fuel']['rack']['stack']['dimensions_mm'][1]/1000
    spaceStackX = config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    spaceStackY = config['fuel']['rack']['stack']['spacing_mm'][1]/1000
    rackWidth = 2 * sizeStackX + spaceStackX
    
    acLargeCables = []
    acMediumCables = []
    dcMediumCables = []
    dcSmallCables = []

    # add large AC cables
    # substation to land border
    acOut = shapely.LineString([[land[1][0] + 1,            trans[1][1] - 1.5 * transSpace],
                                [trans[1][0] - transSpace,  trans[1][1] - 1.5 * transSpace]])
    # substation to fcb
    offsetAC2FCB = 2 * forkLiftSpace + rackWidth + sizeInvTransX + 0.5 * spacingInvTransX - 0.25
    ac2fcb = shapely.LineString([   [trans[0][0] + transSpace,      trans[0][1] + 1.5 * transSpace],
                                    [fcb[0][0] + offsetAC2FCB,  trans[0][1] + 1.5 * transSpace]]) 
    acLargeCables.append(acOut)
    acLargeCables.append(ac2fcb)

    # add medium AC cables between invertertransformers and large supply line
    # and medium DC cables between invertertransformers and stacks
    for i in range(math.ceil(config['general']['layout']['x_pod_count']/2)):
        offsetX = fcb[0][0] + (2 + 3 * i) * forkLiftSpace + (1 + 2 * i) * rackWidth + (1 + 2 * i) * sizeInvTransX + (0.5 + i) * spacingInvTransX
        verticalCable = shapely.LineString([[offsetX,  trans[0][1] + 1.5 * transSpace],
                                            [offsetX,  fcb[1][1] - forkLiftSpace - 0.75 * sizePodY]]) 
        for gridY in range(podGrid[1]):
            offsetY = fcb[0][1] + forkLiftSpace + 0.5 * sizeInvTransY + gridY * (sizePodY + 0.58 * spacePodY)
            horizontalACCable = shapely.LineString([[offsetX - 0.5 * spacingInvTransX,  offsetY],
                                                    [offsetX + 0.5 * spacingInvTransX,  offsetY]])
            acMediumCables.append(horizontalACCable)
            offsetY = fcb[0][1] + forkLiftSpace + 0.5 * sizeInvTransY + gridY * (sizePodY + 0.58 * spacePodY)
            offsetXDC = fcb[0][0] + forkLiftSpace + rackWidth
            horizontalDCCable = shapely.LineString([[offsetXDC,                  offsetY],
                                                    [offsetXDC + forkLiftSpace,  offsetY]])
            dcMediumCables.append(horizontalDCCable)
        acMediumCables.append(verticalCable)  

    return acLargeCables, acMediumCables, dcMediumCables, dcSmallCables

