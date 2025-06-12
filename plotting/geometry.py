import geopandas as gpd
import numpy as np
import shapely
import shapely.affinity as affinity # needs explicit import

def metadata_mm2Rectangle_m(structure):
    """
    Creates a shapely polygon from a structure's dimensions and offset.
    This assumes the structure information is given in mm and the resulting shapely polygon is in meters.
    """
    # convert to meters
    dims = list(np.array(structure['dimensions_mm'])/1000)
    offset = list(np.array(structure['offset_mm'])/1000)
    # box definition of polygon: xmin, ymin, xmax, ymax
    poly = shapely.box(offset[0], dims[1]+offset[1], dims[0]+offset[0], offset[1])
    return poly

# what height are we running cables and pipes at? -- likely overhead
# what do we need to keep them in that place

def getDims_m(poly):
    """
    Returns the minimum and maximum corners of a shapely polygon's exterior rectangle.
    """
    poly = poly.exterior.coords.xy
    maxxy = [poly[0][0], poly[1][0]]
    minxy = [poly[0][2], poly[1][2]]
    return minxy, maxxy

def movePolygonShapely(polygon, offsetX, offsetY):
    """
    Moves a shapely polygon by offsetX and offsetY in X and Y direction.
    Returns the transformed polygon.
    """
    return affinity.affine_transform(polygon, [1, 0, 0, 1, offsetX, offsetY])

def feetToMillimeters(ft):
    return ft * 304.8

def sqft2sqmm(dims_sqft):
    return dims_sqft * 92903.04

def xymm2sqm(dims_mm):
    """Converts to x,y dimensions in mm to square meters"""
    return float(dims_mm[0] * dims_mm[1]) / 1000000

def x2m(config):
    meters = {'dimensions_m': None, 'spacing_m': None}
    if 'dimensions_ft' in config:
        meters['dimensions_m'] = [feetToMillimeters(x)/1000 for x in config['dimensions_ft']]
    if 'dimensions_mm' in config:
        meters['dimensions_m'] = [x / 1000 for x in config['dimensions_mm']]
    if 'spacing_ft' in config:
        meters['spacing_m'] = [feetToMillimeters(x)/1000 for x in config['spacing_ft']]
    if 'spacing_mm' in config:
        if isinstance(config['spacing_mm'], list):
            meters['spacing_m'] = [x / 1000 for x in config['spacing_mm']]
        else:
            meters['spacing_m'] = config['spacing_mm']/1000
    if 'spacing_to_building_mm' in config:
        meters['spacing_to_building_m'] = config['spacing_to_building_mm']/1000
    return meters

def total_bounds2Poly(bounds):
    """
    Convert GeoSeries total_bounds to Bounding Box polygon

    Args:
        bounds (list of numbers): [minx, miny, maxx, maxy] of a GeoSeries

    Returns:
        GeoSeries: Bounding Box
    """
    # total_bounds uses minx, miny, maxx, maxy
    return gpd.GeoSeries([shapely.box(bounds[0], bounds[1], bounds[2], bounds[3])])