"""
File: secondaryInfrastructure.py
Author: Andy Berres
Date: June 2025
Description: Create geometry for all the secondary components for the plant, i.e. control building, roads (including marking), parking, security gate, and (optional) pond.
"""


import geopandas as gpd
import shapely
from . import conversions
from . import geometry


def makeBuilding(config, buildingType):
    """
    Make a building as defined in config.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        buildingType (str): building type as named in config

    Returns:
        building (GeoSeries): geometry for the building
    """

    building = {'dimensions_m': [0, 0, 0], 
                'offset_m': [0, 0]}
    
    if 'dimensions_mm' in config[buildingType]:
        building['dimensions_m'] = [x / 1000 for x in config[buildingType]['dimensions_mm']]
    elif 'dimensions_ft' in config[buildingType]:
        building['dimensions_m'] = [conversions.ft2mm(x)/1000 for x in config[buildingType]['dimensions_ft']]

    building['geometry'] = gpd.GeoSeries([shapely.box(0, 0, building['dimensions_m'][0], building['dimensions_m'][1])])

    return building


def makeParking(config, geometries):
    """
    Make a parking lot next to the control building.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        parkPolys (GeoSeries): geometry for the surface of the parking lot
        parkLines (GeoSeries): geometry for line markings for the parking lot
    """

    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    roadMargin = (spacing_m - roadWidth) / 2

    parkingSpot = config['general']['parking']['spot_dimensions_m']
    nSpots = config['general']['parking']['spots']
    xPark = nSpots/2 * parkingSpot[0]
    
    controlEast = geometries['controlBuilding'].total_bounds[2]
    controlNorth = geometries['controlBuilding'].total_bounds[3]
    controlSouth = geometries['controlBuilding'].total_bounds[1]
    
    # box definition of polygon: xmin, ymin, xmax, ymax
    parkPad = shapely.box(  controlEast + roadMargin,               controlSouth,
                            controlEast + xPark + 3 * roadMargin,   controlNorth)
    park2building = shapely.box(controlEast,                controlSouth + 0.5 * (controlNorth - controlSouth) - 0.5 * roadWidth,
                                controlEast + roadMargin,   controlSouth + 0.5 * (controlNorth - controlSouth) + 0.5 * roadWidth)
    parkEast = parkPad.bounds[2]
    park2road = shapely.box(parkEast,               controlSouth + 0.5 * (controlNorth - controlSouth) - 0.5 * roadWidth,
                            parkEast + roadMargin,  controlSouth + 0.5 * (controlNorth - controlSouth) + 0.5 * roadWidth)
    parkPolys = [parkPad, park2building, park2road]
    
    # parking spot outlines    
    xOffset = controlEast + 2 * roadMargin 
    parkLines = [   shapely.LineString([[xOffset,                               controlSouth + roadMargin],
                                        [xOffset + nSpots/2 * parkingSpot[0],   controlSouth + roadMargin]]),
                    shapely.LineString([[xOffset,                               controlNorth - roadMargin],
                                        [xOffset + nSpots/2 * parkingSpot[0],   controlNorth - roadMargin]]),
                    shapely.LineString([[xOffset,   controlSouth + roadMargin],
                                        [xOffset,   controlSouth + roadMargin + parkingSpot[1]]]),
                    shapely.LineString([[xOffset,   controlNorth - roadMargin - parkingSpot[1]],
                                        [xOffset,   controlNorth - roadMargin]])]
    
    for spot in range(nSpots):
        if spot % 2 == 0:
            xOffset += parkingSpot[0]
            yOffset = controlSouth + roadMargin
            parkLines.append(shapely.LineString([   [xOffset,  yOffset],
                                                    [xOffset,  yOffset + parkingSpot[1]]]))
        else:
            yOffset = controlNorth - roadMargin - parkingSpot[1]
            parkLines.append(shapely.LineString([   [xOffset,  yOffset],
                                                    [xOffset,  yOffset + parkingSpot[1]]]))
            
    return gpd.GeoSeries(parkPolys), gpd.GeoSeries(parkLines)


def makeRoads(config, geometries):
    """
    Make a road surfaces around all elements of the plant.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        roadPolys (GeoSeries): geometry for the surface of all roads
    """
    
    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    roadMargin = (spacing_m - roadWidth) / 2
    landWest = geometries['land'].total_bounds[0]
    landSouth = geometries['land'].total_bounds[1]
    landEast = geometries['land'].total_bounds[2]
    landNorth = geometries['land'].total_bounds[3]
    coolEast = geometries['coolingPad']['pad'].total_bounds[2]
    fcbEast = geometries['fuelCellBuilding']['building'].total_bounds[2]
    parkEast = geometries['parking']['pad'].total_bounds[2]
    spacing_m = config['general']['pad']['spacing_mm']/1000

    roadPolys = []

    if geometries['fuelCellBuilding']['building'].total_bounds[3] > geometries['coolingPad']['pad'].total_bounds[3]:
        ringY = geometries['fuelCellBuilding']['building'].total_bounds[3] 
    else:
        ringY = geometries['coolingPad']['pad'].total_bounds[3]

    landWest = geometries['land'].total_bounds[0]
    landSouth = geometries['land'].total_bounds[1]
    landEast = geometries['land'].total_bounds[2]
    landNorth = geometries['land'].total_bounds[3]

    # Make road surface
    mainRingExt = [ (landWest + roadMargin,  landSouth + roadMargin),
                    (landEast - roadMargin,  landSouth + roadMargin),
                    (landEast - roadMargin,  ringY + spacing_m - roadMargin),
                    (landWest + roadMargin,  ringY + spacing_m - roadMargin),
                    (landWest + roadMargin,  landSouth + roadMargin)]
    mainRingInt = [ (landWest + spacing_m - roadMargin, landSouth + spacing_m - roadMargin),
                    (landEast - spacing_m + roadMargin, landSouth + spacing_m - roadMargin),
                    (landEast - spacing_m + roadMargin, ringY + roadMargin),
                    (landWest + spacing_m - roadMargin, ringY + roadMargin),
                    (landWest + spacing_m - roadMargin, landSouth + spacing_m - roadMargin)]
    # listed interior polygon in same order as exterior for easier comparisons, but need inverse orientation to make it a hole
    mainRingInt.reverse() 
    mainRingPoly = shapely.Polygon(mainRingExt, holes=[mainRingInt])
    sec2ringPoly = shapely.Polygon([[landWest + roadMargin,             ringY + roadMargin],
                                    [landWest + spacing_m - roadMargin, ringY + roadMargin],
                                    [landWest + spacing_m - roadMargin, landNorth - spacing_m + roadMargin],
                                    [landEast + 1,                      landNorth - spacing_m + roadMargin],
                                    [landEast + 1,                      landNorth - roadMargin],
                                    [landWest + roadMargin,             landNorth - roadMargin],
                                    [landWest + roadMargin,             ringY + roadMargin]])
    coolFCBPoly = shapely.Polygon([ [coolEast + roadMargin,             landSouth + spacing_m - roadMargin],
                                    [coolEast + spacing_m - roadMargin, landSouth + spacing_m - roadMargin],
                                    [coolEast + spacing_m - roadMargin, ringY + roadMargin],
                                    [coolEast + roadMargin,             ringY + roadMargin],
                                    [coolEast + roadMargin,             landSouth + spacing_m - roadMargin]])
    transFCBPoly = shapely.Polygon([[fcbEast + roadMargin,             landSouth + spacing_m - roadMargin],
                                    [fcbEast + spacing_m - roadMargin, landSouth + spacing_m - roadMargin],
                                    [fcbEast + spacing_m - roadMargin, ringY + roadMargin],
                                    [fcbEast + roadMargin,             ringY + roadMargin],
                                    [fcbEast + roadMargin,             landSouth + spacing_m - roadMargin]])
    park2ringPoly = shapely.Polygon([   [parkEast,             ringY + spacing_m - roadMargin],
                                        [parkEast + spacing_m - 2 * roadMargin, ringY + spacing_m - roadMargin],
                                        [parkEast + spacing_m - 2 * roadMargin, landNorth - spacing_m + roadMargin],
                                        [parkEast,             landNorth - spacing_m + roadMargin],
                                        [parkEast,             ringY + spacing_m - roadMargin]])
    
    roadPolys = [mainRingPoly, sec2ringPoly, coolFCBPoly, transFCBPoly, park2ringPoly]
    return gpd.GeoSeries(roadPolys)


def makeRoadMarkings(config, parameters):
    """
    Make a road markings for all roads at the plant.

    Args:
        config (dict): content of config file as dictionary (sizes and spacing)
        geometries (dict): Dictionary containing geometry data.

    Returns:
        dashedLines (GeoSeries): geometry for dashed lines for all roads
        stopBars (GeoSeries): geometry for stop bars
    """

    spacing_m = config['general']['pad']['spacing_mm']/1000
    roadWidth = config['general']['road']['lanecount'] * config['general']['road']['lane_width_m']
    roadMargin = (spacing_m - roadWidth) / 2
    landWest = parameters['land'].total_bounds[0]
    landSouth = parameters['land'].total_bounds[1]
    landEast = parameters['land'].total_bounds[2]
    landNorth = parameters['land'].total_bounds[3]
    gateWest = parameters['securityGate'].total_bounds[0]
    gateEast = parameters['securityGate'].total_bounds[2]
    coolEast = parameters['coolingPad']['pad'].total_bounds[2]
    fcbEast = parameters['fuelCellBuilding']['building'].total_bounds[2]
    parkEast = parameters['parking']['pad'].total_bounds[2] - roadMargin
    spacing_m = config['general']['pad']['spacing_mm']/1000

    if parameters['fuelCellBuilding']['building'].total_bounds[3] > parameters['coolingPad']['pad'].total_bounds[3]:
        ringY = parameters['fuelCellBuilding']['building'].total_bounds[3] 
    else:
        ringY = parameters['coolingPad']['pad'].total_bounds[3]

    landWest = parameters['land'].total_bounds[0]
    landSouth = parameters['land'].total_bounds[1]
    landEast = parameters['land'].total_bounds[2]
    landNorth = parameters['land'].total_bounds[3]

    # Make yellow lines
    mainRingLine = shapely.LineString([ [landWest + spacing_m / 2,  landSouth + spacing_m / 2],
                                        [landEast - spacing_m / 2,  landSouth + spacing_m / 2],
                                        [landEast - spacing_m / 2,  ringY + spacing_m / 2],
                                        [landWest + spacing_m / 2,  ringY + spacing_m / 2],
                                        [landWest + spacing_m / 2,  landSouth + spacing_m / 2]])
    sec2ringLine = shapely.LineString([ [landWest + spacing_m / 2,  ringY + spacing_m], # -roadMargin?
                                        [landWest + spacing_m / 2,  landNorth - spacing_m / 2],
                                        [gateWest,                  landNorth - spacing_m / 2]])
    out2secLine = shapely.LineString([  [gateEast,      landNorth - spacing_m / 2],
                                        [landEast + 1,  landNorth - spacing_m / 2]])
    midCoolFCB =  coolEast + 0.5 * roadWidth + roadMargin
    coolFCBLine = shapely.LineString([  [midCoolFCB,    landSouth + spacing_m],
                                        [midCoolFCB,    ringY]])
    midTransFCB =  fcbEast + 0.5 * roadWidth + roadMargin
    transFCBLine = shapely.LineString([ [midTransFCB,   landSouth + spacing_m],
                                        [midTransFCB,   ringY]])
    park2ringLine = shapely.LineString([[parkEast + spacing_m / 2,  ringY + spacing_m],
                                        [parkEast + spacing_m / 2,  landNorth - spacing_m]]) 
    
    dashedLines = [mainRingLine, sec2ringLine, out2secLine, coolFCBLine, transFCBLine, park2ringLine]
    
    # make stop bars
    # xmin, ymin, xmax, ymax
    controlSW = shapely.box(landWest + roadMargin,                      ringY + spacing_m - 0.5 * roadMargin,
                            landWest + roadMargin + 0.5 * roadWidth,    ringY + spacing_m)
    parkSE = shapely.box(   parkEast + roadMargin,                      ringY + spacing_m - 0.5 * roadMargin,
                            parkEast + roadMargin + 0.5 * roadWidth,    ringY + spacing_m)
    parkNE = shapely.box(   parkEast + roadMargin + 0.5 * roadWidth,    landNorth - spacing_m + 0.5 * roadMargin,
                            parkEast + roadMargin + roadWidth,          landNorth - spacing_m)
    coolSE = shapely.box(   coolEast + roadMargin,                      landSouth + spacing_m - 0.5 * roadMargin,
                            coolEast + roadMargin + 0.5 * roadWidth,    landSouth + spacing_m)
    coolNE = shapely.box(   coolEast + roadMargin + 0.5 * roadWidth,    ringY,
                            coolEast + roadMargin + roadWidth,          ringY + 0.5 * roadMargin)
    fcbSE = shapely.box(fcbEast + roadMargin,                   landSouth + spacing_m - 0.5 * roadMargin,
                        fcbEast + roadMargin + 0.5 * roadWidth, landSouth + spacing_m)
    fcbNE = shapely.box(fcbEast + roadMargin + 0.5 * roadWidth, ringY,
                        fcbEast + roadMargin + roadWidth,       ringY + 0.5 * roadMargin)

    stopBars = [controlSW, parkSE, parkNE, coolSE, coolNE, fcbSE, fcbNE]

    return gpd.GeoSeries(dashedLines), gpd.GeoSeries(stopBars)


def makePond(geometries, s, t):
    """
    Make a pond on the property.

    Args:
        geometries (dict): Dictionary containing geometry data.
        s (num): x scaling
        t (num): y scaling

    Returns:
        pond (GeoSeries): geometry for the pond
    """

    controlBounds = geometries['controlBuilding'].total_bounds
    y = controlBounds[1] + 0.5 * (controlBounds[3] - controlBounds[1])
    fcbBounds = geometries['fuelCellBuilding']['building'].total_bounds
    x = fcbBounds[0] + 0.5 * (fcbBounds[2] - fcbBounds[0])
    poly = shapely.Polygon([(x-s*32, y), (x-s*20, y+t*5), (x, y-t*2), (x+s*20, y+t*2), (x+s*30, y-t*6), (x-s*5, y-t*2), (x-s*15, y-t*8), (x-s*30, y)])
    dilated = poly.buffer(30)
    pond = dilated.buffer(-20)
    return gpd.GeoSeries(pond)


def appendParking(geometries, parkingPadGeo, parkingSpotGeo):
    geometries['parking'] = {
        'pad': parkingPadGeo,
        'spots': parkingSpotGeo
    }
    return geometries


def appendRoads(geometries,roadsGeo, yellowlinesGeo, stopbarsGeo):
    geometries['road'] = {
        'surface': roadsGeo,
        'yellowlines': yellowlinesGeo,
        'stopbars': stopbarsGeo
    }
    return geometries


def appendPond(geometries, pondGeo):
    geometries['pond'] = pondGeo
    return geometries