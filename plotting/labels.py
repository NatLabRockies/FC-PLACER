
def makeLabels(parameters):
    parameters['labels'] = {}

    parameters['labels']['fence'] = {
        'name': 'Perimeter fence',
        'xydata': [parameters['land'].total_bounds[2]/2, parameters['land'].total_bounds[3]],
        'xytext': (0, 0.5),
        'h-align': 'center',
        'style-cat': 'land'
    }
    return parameters
    pass

    # text for structures
    fenceXY = (landPlot['dimensions_mm'][0]/1000/2, landPlot['dimensions_mm'][1]/1000)
    ax.annotate('Perimeter fence', xy=fenceXY, xycoords='data', 
                xytext=(0, 0.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['land']['fontcolor'], horizontalalignment='center')
    securityXY = (securityGate['offset_mm'][0]/1000 + securityGate['dimensions_mm'][0]/1000/2, securityGate['offset_mm'][1]/1000)
    ax.annotate('Security\ncheckpoint', xy=securityXY, xycoords='data', 
                xytext=(0, -2.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['building']['fontcolor'], horizontalalignment='center')
    maintenanceXY = (controlBuilding['offset_mm'][0]/1000 + controlBuilding['dimensions_mm'][0]/1000/2, controlBuilding['offset_mm'][1]/1000 + controlBuilding['dimensions_mm'][1]/1000/2)
    ax.annotate('Maintenance and\ncontrol building', xy=maintenanceXY, xycoords='data', 
                xytext=(0, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['building']['fontcolor'], horizontalalignment='center', verticalalignment='center')

    # text for pipes
    h2supplyXY = (shapely.get_coordinates(h2Supply)[1][0]/2, shapely.get_coordinates(h2Supply)[0][1])
    ax.annotate('H$\mathregular{_2}$ supply pipe', xy=h2supplyXY, xycoords='data', 
                xytext=(0, 0.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['h2supplypipe']['fontcolor'], horizontalalignment='center') # TODO maybe arrow?
    rpPipeMXY = (coolingPad['offset_mm'][0]/1000, coolingPad['offset_mm'][1]/1000 + coolingPad['dimensions_mm'][1]/1000/2)
    ax.annotate('Rad pad medium pipe(s)', xy=rpPipeMXY, xycoords='data',  # TODO needs arrow
                xytext=(-2.5, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['coolpipe']['fontcolor'], horizontalalignment='center', verticalalignment='center', rotation='vertical')
    rpPipeLXY = (coolingPad['offset_mm'][0]/1000 + coolingPad['dimensions_mm'][0]/1000/2, coolingPad['offset_mm'][1]/1000)
    ax.annotate('Rad pad large pipe(s)', xy=rpPipeLXY, xycoords='data',  # TODO needs arrow
                xytext=(0, -1.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['coolpipe']['fontcolor'], horizontalalignment='center', verticalalignment='center')
    fcbPipeMXY = (fuelCellBuilding['offset_mm'][0]/1000, fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000/2)
    ax.annotate('FCB medium pipe(s)', xy=fcbPipeMXY, xycoords='data',  # TODO needs arrow
                xytext=(-1, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['coolpipe']['fontcolor'], horizontalalignment='center', verticalalignment='center', rotation='vertical')
    fcbPipeLXY = (fuelCellBuilding['offset_mm'][0]/1000 + fuelCellBuilding['dimensions_mm'][0]/1000/2, fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000)
    ax.annotate('FCB large\npipe(s)', xy=fcbPipeLXY, xycoords='data',  # TODO needs arrow
                xytext=(0, 2.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['coolpipe']['fontcolor'], horizontalalignment='center', verticalalignment='center')

    # text for cables
    fcbDCSOffsetX = config['fuel']['rack']['spacing_mm']/1000 + config['fuel']['rack']['stack']['dimensions_mm'][0]/1000 + config['fuel']['rack']['stack']['spacing_mm'][0]/1000
    fcbDCSOffsetY = config['fuel']['rack']['spacing_mm']/1000 + config['fuel']['rack']['stack']['dimensions_mm'][1]/1000/2
    fcbDCCableSXY = (fuelCellBuilding['offset_mm'][0]/1000 + fcbDCSOffsetX, fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000 - fcbDCSOffsetY)
    ax.annotate('DC small cable(s)', xy=fcbDCCableSXY, xycoords='data',  # TODO needs arrow
                xytext=(-1, 3.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='left', verticalalignment='center')
    fcbDCMOffsetX = fcbDCSOffsetX + config['fuel']['rack']['stack']['dimensions_mm'][0]/1000 + config['fuel']['rack']['spacing_mm']/1000/2
    fcbDCMOffsetY = fcbDCSOffsetY + config['fuel']['rack']['stack']['dimensions_mm'][1]/1000 + config['fuel']['rack']['stack']['spacing_mm'][1]/1000
    fcbDCCableMXY = (fuelCellBuilding['offset_mm'][0]/1000 + fcbDCMOffsetX, fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000 - fcbDCMOffsetY)
    ax.annotate('DC medium cable(s)', xy=fcbDCCableMXY, xycoords='data',  # TODO needs arrow
                xytext=(-1, 2.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='left', verticalalignment='center')
    fcbACSOffsetX = fcbDCMOffsetX + config['fuel']['rack']['spacing_mm']/1000/2 + config['invertertransformer']['unit']['dimensions_mm'][0]/1000 #+ config['invertertransformer']['unit']['spacing_mm'][0]/1000
    fcbACSOffsetY = fcbDCMOffsetY
    fcbACCableSXY = (fuelCellBuilding['offset_mm'][0]/1000 + fuelCellBuilding['dimensions_mm'][0]/1000 - fcbACSOffsetX, 
                    fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000 - fcbACSOffsetY)
    ax.annotate('AC small cable(s)', xy=fcbACCableSXY, xycoords='data',  # TODO needs arrow
                xytext=(-1, 2.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='left', verticalalignment='center')

    fcbACMOffsetX = fcbDCMOffsetX + config['fuel']['rack']['spacing_mm']/1000/2 + config['invertertransformer']['unit']['dimensions_mm'][0]/1000 + config['invertertransformer']['unit']['spacing_mm'][0]/1000
    fcbACMOffsetY = fcbDCMOffsetY
    fcbACCableMXY = (   fuelCellBuilding['offset_mm'][0]/1000 + fuelCellBuilding['dimensions_mm'][0]/1000 - fcbACMOffsetX, 
                        fuelCellBuilding['offset_mm'][1]/1000 + fuelCellBuilding['dimensions_mm'][1]/1000 - fcbACMOffsetY)
    ax.annotate('AC medium cable', xy=fcbACCableMXY, xycoords='data',  # TODO needs arrow
                xytext=(-1, 3.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='left', verticalalignment='center')
    fcbACCableLXY = (shapely.get_coordinates(acLargeCables)[3][0] + (shapely.get_coordinates(acLargeCables)[2][0] - shapely.get_coordinates(acLargeCables)[3][0])/2, fuelCellBuilding['offset_mm'][1]/1000)
    ax.annotate('AC large cable', xy=fcbACCableLXY, xycoords='data',  # TODO needs arrow
                xytext=(0, -1.5), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='center', verticalalignment='center')
    outACCableLXY = (landPlot['dimensions_mm'][0]/1000, shapely.get_coordinates(acLargeCables)[0][1])
    ax.annotate('High voltage AC out', xy=outACCableLXY, xycoords='data',
                xytext=(1, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['cable']['fontcolor'], horizontalalignment='center', verticalalignment='center', rotation='vertical')

    # text for units
    coolXY = (coolingPad['offset_mm'][0]/1000, coolingPad['offset_mm'][1]/1000 + coolingPad['dimensions_mm'][1]/1000/2)
    ax.annotate('Cooling units', xy=coolXY, xycoords='data',  # TODO needs arrow
                xytext=(1, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['coolingunit']['fontcolor'], horizontalalignment='center', verticalalignment='center', rotation='vertical')
    fuelcellsXY = (fuelCellBuilding['offset_mm'][0]/1000 + fcbDCSOffsetX, fuelCellBuilding['offset_mm'][1]/1000)
    ax.annotate('Fuel\ncells', xy=fuelcellsXY, xycoords='data',  # TODO needs arrow
                xytext=(0, -2), textcoords='offset fontsize', fontsize=figfontsize, color=style['stack']['fontcolor'], horizontalalignment='center', verticalalignment='center')
    inverterX = fcbDCSOffsetX + config['fuel']['rack']['stack']['dimensions_mm'][0]/1000 + config['fuel']['rack']['spacing_mm']/1000 + \
                3/2 * config['invertertransformer']['unit']['dimensions_mm'][0]/1000 + config['invertertransformer']['unit']['spacing_mm'][0]/1000
    inverterXY = (fuelCellBuilding['offset_mm'][0]/1000 + inverterX, fuelCellBuilding['offset_mm'][1]/1000)
    ax.annotate('Inverter/\nMVTs', xy=inverterXY, xycoords='data',  # TODO needs arrow
                xytext=(0, -2), textcoords='offset fontsize', fontsize=figfontsize, color=style['invertertransformer']['fontcolor'], horizontalalignment='center', verticalalignment='center')
    transformerXY = (transformerPad['offset_mm'][0]/1000 + transformerPad['dimensions_mm'][0]/1000/2, transformerPad['offset_mm'][1]/1000 + transformerPad['dimensions_mm'][1]/1000/2)
    ax.annotate('High voltage substation', xy=transformerXY, xycoords='data',  # TODO needs arrow
                xytext=(0, 0), textcoords='offset fontsize', fontsize=figfontsize, color=style['transformer']['fontcolor'], horizontalalignment='center', verticalalignment='center', rotation='vertical')
