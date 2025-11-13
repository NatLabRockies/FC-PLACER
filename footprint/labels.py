"""
File: labels.py
Author: Andy Berres
Date: June 2025
Description: Create labels for all the structures to annotate the map. 
"""


import geopandas as gpd
import shapely


def makeLabels(geometries, style):
    """
    Make labels for all relevant structures and add them to the geometries dictionary.

    Args:
        geometries (dict): dictionary containing geometry data

    Returns:
        geometries (dict): updated dictionary with labels data
    """

    geometries['labels'] = {}

    geometries['labels']['fence'] = {
        'name': 'Perimeter fence',
        'xydata': [geometries['land'].centroid.x[0], geometries['land'].total_bounds[3]],
        'xytext': (0, 0.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'land'
    }

    geometries['labels']['securityGate'] = {
        'name': 'Security\ncheckpoint',
        'xydata': [geometries['securityGate'].centroid.x[0], geometries['securityGate'].centroid.y[0]],
        'xytext': (0, -2.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'building'
    }

    geometries['labels']['controlBuilding'] = {
        'name': 'Maintenance and\ncontrol building',
        'xydata': [geometries['controlBuilding'].centroid.x[0], geometries['controlBuilding'].centroid.y[0]],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'building'
    }

    geometries['labels']['coolUnit'] = {
        'name': 'Cooling units',
        'xydata': [geometries['coolingPad']['units'][0].centroid.x, geometries['coolingPad']['pad'].centroid.y],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'coolingunit'
    }

    geometries['labels']['stacks'] = {
        'name': 'Fuel\ncells',
        'xydata': [geometries['fuelCellBuilding']['building'][0].centroid.x, geometries['fuelCellBuilding']['stacks'].total_bounds[1]],
        'xytext': (0, -2.65),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'stack',
        'arrowprops': dict(
            facecolor=style['stack']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    # each multiple of geometries['fuelCellBuilding']['podGrid'][1] gives the first unit in a column
    geometries['labels']['invTrans'] = {
        'name': 'Inverter/\nMVTs',
        'xydata': [geometries['fuelCellBuilding']['invTrans'][geometries['fuelCellBuilding']['podGrid'][1]].centroid.x, geometries['fuelCellBuilding']['invTrans'].total_bounds[3]],
        'xytext': (0, 2.6),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        # 'style-cat': 'cable'
        'style-cat': 'invertertransformer',
        'arrowprops': dict(
            facecolor=style['invertertransformer']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['transformer'] = {
        'name': 'High-voltage substation',
        'xydata': [geometries['transformerPad']['units'][0].centroid.x, geometries['transformerPad']['units'][0].centroid.y],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'transformer'
    }

    h2PipeStart = shapely.get_point(geometries['pipes']['h2']['large'], 0)
    geometries['labels']['h2pipe'] = {
        'name': 'H$\mathregular{_2}$ supply pipe',
        'xydata': [geometries['land'].total_bounds[0], h2PipeStart.y[0]],
        'xytext': (0.5, 1.35),
        'h-align': 'left',
        'v-align': 'top',
        'rotation': 'horizontal',
        'style-cat': 'h2supplypipe'
    }

    geometries['labels']['rpPipeM'] = {
        'name': 'Rad pad medium pipe(s)',
        'xydata': [geometries['coolingPad']['pad'].total_bounds[0], geometries['pipes']['warm']['medium'].centroid.y[0]],
        'xytext': (-2, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'mixedpipe',
        'arrowprops': dict(
            facecolor=style['mixedpipe']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['rpPipeL'] = {
        'name': 'Rad pad large pipe(s)',
        'xydata': [geometries['coolingPad']['pad'].centroid.x[0], geometries['pipes']['mixed']['large'].total_bounds[1]],
        'xytext': (0, -2),
        'h-align': 'center',
        'v-align': 'top',
        'rotation': 'horizontal',
        'style-cat': 'mixedpipe',
        'arrowprops': dict(
            facecolor=style['mixedpipe']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['fcbPipeM'] = {
        'name': 'FCB medium pipe(s)',
        'xydata': [geometries['pipes']['mixed']['medium'].total_bounds[0], geometries['pipes']['mixed']['medium'].centroid.y[0]],
        'xytext': (-1.5, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'mixedpipe',
        'arrowprops': dict(
            facecolor=style['mixedpipe']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }
    # FCB geometry can have multiple buildings. 
    # Need to dissolve to get centroid across all buidings. This can only be done on a GeoDataFrame, not a GeoSeries.
    geometries['labels']['fcbPipeL'] = {
        'name': 'FCB large\npipe(s)',
        'xydata': [gpd.GeoDataFrame(geometry=geometries['fuelCellBuilding']['building']).dissolve().centroid.x[0], shapely.get_point(geometries['pipes']['mixed']['large'], -1).y[0]],
        'xytext': (0, -2.3),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'mixedpipe',
        'arrowprops': dict(
            facecolor=style['mixedpipe']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['dcCableM'] = {
        'name': 'DC medium\ncable(s)',
        'xydata': [geometries['cables']['dc']['medium'][0].centroid.x, geometries['cables']['dc']['medium'].total_bounds[3]],
        'xytext': (0, 3),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable',
        'arrowprops': dict(
            facecolor=style['cable']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }           

    xOffset = geometries['cables']['ac']['small'].total_bounds[0] + 0.5 * (geometries['cables']['ac']['small'][0].centroid.x - geometries['cables']['ac']['small'].total_bounds[0])
    geometries['labels']['acCableS'] = {
        'name': 'AC small\ncable(s)',
        'xydata': [xOffset, geometries['cables']['ac']['small'].total_bounds[1]],
        'xytext': (0, -3.15),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable',
        'arrowprops': dict(
            facecolor=style['cable']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    # parameters['labels']['acCableS'] = {
    #     'name': 'AC small\ncable(s)',
    #     'xydata': [parameters['cable']['ac']['small'][-2:-1].centroid[0].x, parameters['cable']['ac']['small'].bounds.maxy.iloc[-1]],
    #     'xytext': (0, -3),
    #     'h-align': 'center',
    #     'v-align': 'center',
    #     'rotation': 'horizontal',
    #     'style-cat': 'cable'
    # }

    geometries['labels']['acCableM'] = {
        'name': 'AC medium\ncable(s)',
        'xydata': [geometries['cables']['ac']['medium'].iloc[-1].centroid.x, geometries['cables']['ac']['medium'].bounds.miny.iloc[-1]],
        'xytext': (0, -3.15),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable',
        'arrowprops': dict(
            facecolor=style['cable']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['acCableL'] = {
        'name': 'AC large\ncable',
        'xydata': [geometries['fuelCellBuilding']['invTrans'][3 * geometries['fuelCellBuilding']['podGrid'][1]].centroid.x, geometries['cables']['ac']['large'].bounds.maxy.iloc[1]],
        'xytext': (0, 2),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable',
        'arrowprops': dict(
            facecolor=style['cable']['color'],
            shrink=0.05,
            width=2,
            headwidth=10,
            headlength=15)
    }

    geometries['labels']['acOutCable'] = {
        'name': 'High-voltage AC out',
        'xydata': [geometries['cables']['ac']['large'].iloc[0].centroid.x, geometries['cables']['ac']['large'].total_bounds[3]],
        'xytext': (3, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'cable'
    }

    return geometries