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