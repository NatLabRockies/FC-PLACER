"""
File: geometry.py
Author: Andy Berres
Date: June 2025
Description: Geometry helper functions
"""


import geopandas as gpd
import numpy as np
import shapely
import shapely.affinity as affinity # needs explicit import


def metadata_mm2Rectangle_m(structure):
    """
    Creates a shapely polygon from a structure's dimensions and offset.
    This assumes the structure information is given in mm and the resulting shapely polygon is in meters.

    Args:
        structure (dict): dictionary for a structure (subset of config)

    Returns:
        poly (shapely polygon): shapely-polygon (box) representing the structure
    """

    # convert to meters
    dims = list(np.array(structure['dimensions_mm'])/1000)
    offset = list(np.array(structure['offset_mm'])/1000)
    # box definition of polygon: xmin, ymin, xmax, ymax
    poly = shapely.box(offset[0], dims[1]+offset[1], dims[0]+offset[0], offset[1])
    return poly


def getDims_m(polygon):
    """
    Retrieve minimum and maximum corners of a polygon's exterior rectangle.

    Args:
        polygon (shapely polygon): polygon

    Returns:
        minxy: bottom left corner
        maxxy: top right corner
    """

    polygon = polygon.exterior.coords.xy
    maxxy = [polygon[0][0], polygon[1][0]]
    minxy = [polygon[0][2], polygon[1][2]]

    return minxy, maxxy

def movePolygonShapely(polygon, offsetX, offsetY):
    """
    Moves a shapely polygon by offsetX and offsetY in X and Y direction.

    Args:
        polygon (shapely polygon): polygon to be moved
        offsetX (num): offset in X direction
        offsetY (num): offset in Y direction

    Returns:
        shapely polygon: transformed polygon
    """

    return affinity.affine_transform(polygon, [1, 0, 0, 1, offsetX, offsetY])


def feetToMillimeters(ft):
    """
    Converts from feet to millimeters.

    Args:
        ft (num): dimensions in ft

    Returns:
        num: dimensions in mm
    """

    return ft * 304.8


def sqft2sqmm(area_sqft):
    """
    Converts from square feet to square meters.

    Args:
        area_sqft (num): area in square feet

    Returns:
        num: area in square meters
    """

    return area_sqft * 92903.04


def xymm2sqm(dims_mm):
    """
    Converts to x,y dimensions in mm to square meters.

    Args:
        dims_mm ([num, num]): x and y dimensions in mm

    Returns:
        num: area in square meters
    """

    return float(dims_mm[0] * dims_mm[1]) / 1000000


def x2m(config):
    """
    Convert from a variety of metrics to meters.

    Args:
        config (dict): subset of the config file, containing dimensions in whichever formats they were provided

    Returns:
        meters (dict): updated config with added dimensions in meters
    """

    meters = {'dimensions_m': None, 'spacing_m': None}
    if 'dimensions_ft' in config:
        meters['dimensions_m'] = [feetToMillimeters(x)/1000 for x in config['dimensions_ft']]
    elif 'dimensions_mm' in config:
        meters['dimensions_m'] = [x / 1000 for x in config['dimensions_mm']]
    if 'spacing_ft' in config:
        meters['spacing_m'] = [feetToMillimeters(x)/1000 for x in config['spacing_ft']]
    elif 'spacing_mm' in config:
        if isinstance(config['spacing_mm'], list):
            meters['spacing_m'] = [x / 1000 for x in config['spacing_mm']]
        else:
            meters['spacing_m'] = config['spacing_mm']/1000
    if 'spacing_to_building_mm' in config:
        meters['spacing_to_building_m'] = config['spacing_to_building_mm']/1000

    return meters


def total_bounds2Poly(bounds):
    """
    Convert GeoSeries total_bounds to Bounding Box polygon.

    Args:
        bounds (list of numbers): [minx, miny, maxx, maxy] of a GeoSeries

    Returns:
        GeoSeries: Bounding Box
    """

    # total_bounds uses minx, miny, maxx, maxy
    return gpd.GeoSeries([shapely.box(bounds[0], bounds[1], bounds[2], bounds[3])])