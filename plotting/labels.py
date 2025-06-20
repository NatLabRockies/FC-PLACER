import geopandas as gpd
import shapely

def makeLabels(parameters):
    parameters['labels'] = {}

    parameters['labels']['fence'] = {
        'name': 'Perimeter fence',
        'xydata': [parameters['land'].centroid.x[0], parameters['land'].total_bounds[3]],
        'xytext': (0, 0.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'land'
    }

    parameters['labels']['securityGate'] = {
        'name': 'Security\ncheckpoint',
        'xydata': [parameters['securityGate'].centroid.x[0], parameters['securityGate'].centroid.y[0]],
        'xytext': (0, -2.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'building'
    }

    parameters['labels']['controlBuilding'] = {
        'name': 'Maintenance and\ncontrol building',
        'xydata': [parameters['controlBuilding'].centroid.x[0], parameters['controlBuilding'].centroid.y[0]],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'building'
    }

    h2PipeStart = shapely.get_point(parameters['pipes']['h2']['large'], 0)
    parameters['labels']['h2pipe'] = {
        'name': 'H$\mathregular{_2}$ supply pipe',
        'xydata': [h2PipeStart.x[0], h2PipeStart.y[0]],
        'xytext': (0, 1.5),
        'h-align': 'center',
        'v-align': 'top',
        'rotation': 'horizontal',
        'style-cat': 'h2supplypipe'
    }

    parameters['labels']['rpPipeM'] = {
        'name': 'Rad pad medium pipe(s)',
        'xydata': [parameters['coolingPad']['pad'].total_bounds[0], parameters['coolingPad']['pad'].centroid.y[0]],
        'xytext': (-1, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'mixedpipe'
    }

    parameters['labels']['rpPipeL'] = {
        'name': 'Rad pad large pipe(s)',
        'xydata': [parameters['coolingPad']['pad'].centroid.x[0], parameters['coolingPad']['pad'].total_bounds[1]],
        'xytext': (0, -0.5),
        'h-align': 'center',
        'v-align': 'top',
        'rotation': 'horizontal',
        'style-cat': 'mixedpipe'
    }

    parameters['labels']['fcbPipeM'] = {
        'name': 'FCB medium pipe(s)',
        'xydata': [parameters['fuelCellBuilding']['building'].total_bounds[0], parameters['fuelCellBuilding']['building'].centroid.y[0]],
        'xytext': (-1, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'mixedpipe'
    }

    # FCB geometry can have multiple buildings. 
    # Need to dissolve to get centroid across all buidings. This can only be done on a GeoDataFrame, not a GeoSeries.
    parameters['labels']['fcbPipeL'] = {
        'name': 'FCB large\npipe(s)',
        'xydata': [gpd.GeoDataFrame(geometry=parameters['fuelCellBuilding']['building']).dissolve().centroid.x[0], parameters['fuelCellBuilding']['building'].total_bounds[3]],
        'xytext': (0, 2.5),
        'h-align': 'center',
        'v-align': 'top',
        'rotation': 'horizontal',
        'style-cat': 'mixedpipe'
    }

    parameters['labels']['dcCableM'] = {
        'name': 'DC medium\ncable(s)',
        'xydata': [parameters['cable']['dc']['medium'][0].centroid.x, parameters['cable']['dc']['medium'].total_bounds[3]],
        'xytext': (0, 3),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable'
    }

    parameters['labels']['acCableS'] = {
        'name': 'AC small\ncable(s)',
        'xydata': [parameters['cable']['ac']['small'][0].centroid.x, parameters['cable']['ac']['small'].total_bounds[1]],
        'xytext': (0, -3),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable'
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

    parameters['labels']['acCableM'] = {
        'name': 'AC\nmedium\ncable',
        'xydata': [parameters['cable']['ac']['medium'].iloc[-1].centroid.x, parameters['cable']['ac']['medium'].bounds.maxy.iloc[-1]],
        'xytext': (0, 3.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'cable'
    }

    parameters['labels']['acCableL'] = {
        'name': 'AC large cable',
        'xydata': [parameters['cable']['ac']['large'].bounds.maxx.iloc[1], parameters['cable']['ac']['large'].bounds.maxy.iloc[1]],
        'xytext': (0, -1.5),
        'h-align': 'right',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'cable'
    }

    parameters['labels']['acOutCable'] = {
        'name': 'High voltage AC out',
        'xydata': [parameters['cable']['ac']['large'].iloc[0].centroid.x, parameters['cable']['ac']['large'].total_bounds[3]],
        'xytext': (3, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'cable'
    }

    parameters['labels']['coolUnit'] = {
        'name': 'Cooling units',
        'xydata': [parameters['coolingPad']['units'][0].centroid.x, parameters['coolingPad']['pad'].centroid.y],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'coolingunit'
    }

    parameters['labels']['stacks'] = {
        'name': 'Fuel\ncells',
        'xydata': [parameters['fuelCellBuilding']['building'][0].centroid.x, parameters['fuelCellBuilding']['building'].total_bounds[1]],
        'xytext': (0, -1.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        'style-cat': 'stack'
    }
    parameters['labels']['invTrans'] = {
        'name': 'Inverter/\nMVTs',
        'xydata': [parameters['fuelCellBuilding']['invtrans'][2 * parameters['fuelCellBuilding']['podGrid'][1]].centroid.x, parameters['fuelCellBuilding']['building'].total_bounds[1]],
        'xytext': (0, -1.5),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'horizontal',
        # 'style-cat': 'cable'
        'style-cat': 'invertertransformer'
    }

    parameters['labels']['transformer'] = {
        'name': 'High voltage substation',
        'xydata': [parameters['transformerPad']['units'][0].centroid.x, parameters['transformerPad']['units'][0].centroid.y],
        'xytext': (0, 0),
        'h-align': 'center',
        'v-align': 'center',
        'rotation': 'vertical',
        'style-cat': 'transformer'
    }

    return parameters