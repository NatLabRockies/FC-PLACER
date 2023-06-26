#!/usr/bin/env python
# coding: utf-8

# # Experimentation with Making Geometry Structure
# 
# ## Imports and Conversions

# In[2]:


import copy
import json
import numpy as np
import tomllib

with open("config.toml","rb") as toml:
    config = tomllib.load(toml)

# print(json.dumps(config, indent=4))

def feetToMillimeters(ft):
    return ft * 304.8

def inchesToMillimeters(inch):
    return inch * 25.4

def xymm2sqm(dims_mm):
    """Converts to x,y dimensions in mm to square meters"""
    return float(dims_mm[0] * dims_mm[1]) / 1000000

def sqm2acres(sqm):
    return sqm * 0.00024710538


# ## Functions to Set Up Geometry for Fuel Cell Buildings and Pads

# In[1]:


def makeFuelCellBuilding(config):
    fuelCellBuilding = {'dimensions_mm': [0, 0, 0], 
                        'cost': {'amount': -1, 'unit': 'usd'}, 
                        'offset_mm': [0, 0]}
    print(config['fuel']['rack'].keys())
    rack = config['fuel']['rack']
    # print(json.dumps(rack, indent=4))
    rack['count'] = rack['grid_racks'][0] * rack['grid_racks'][1]
    rack['cell']['count'] = rack['grid_per_rack'][0] * rack['grid_per_rack'][1] * rack['grid_per_rack'][2] * rack['count']
    rack['weight_total'] = {'weight': rack['weight_empty_rack']['weight'] * rack['count'] + 
                                        rack['cell']['weight_per_cell']['weight'] * rack['cell']['count'],
                            'unit': 'kg'}
    # produce dimensions
    # add initial spacing in W, N, S directions
    fuelCellBuilding['dimensions_mm'][0] += rack['spacing_mm'] # space W (rest added per column)
    fuelCellBuilding['dimensions_mm'][1] += rack['spacing_mm'] # space N/S/between row breaks
    for count in range(rack['grid_racks'][0]): # add all rack cols
        fuelCellBuilding['dimensions_mm'][0] += rack['dimensions_mm'][0] + rack['spacing_mm']
    for count in range(rack['grid_racks'][1]): # add all rack rows
        fuelCellBuilding['dimensions_mm'][1] += rack['dimensions_mm'][1] + rack['spacing_mm']
    
    # add space around area
    # fuelCellBuilding['dimensions_mm'][0] += config['general']['spacing_mm']
    # fuelCellBuilding['dimensions_mm'][1] += config['general']['spacing_mm']

    # add building area in square meters
    fuelCellBuilding['area'] = {'amount': xymm2sqm(fuelCellBuilding['dimensions_mm']), 'unit': 'sqm'}

    # add costs
    # rack cost
    fuelCellBuilding['cost']['amount'] += rack['cost_per_rack']['amount'] * rack['count']
    # cell cost
    fuelCellBuilding['cost']['amount'] += rack['cell']['cost_per_cell']['amount'] * rack['cell']['count']
    # warehouse cost based on square meters
    fuelCellBuilding['cost']['amount'] += fuelCellBuilding['area']['amount'] * config['fuel']['building']['cost_per_m2']['amount']
    
    # add offset from NW corner
    fuelCellBuilding['offset_mm'][0] += coolingPad['offset_mm'][0] + coolingPad['dimensions_mm'][0]
    fuelCellBuilding['offset_mm'][0] += config['general']['spacing_mm']
    fuelCellBuilding['offset_mm'][1] += config['general']['spacing_mm']
    
    with open('fuelcellbuilding.json', 'w') as jsonfile:
        json.dump(fuelCellBuilding, jsonfile, indent=4)

    return fuelCellBuilding, rack

def makePad(config, padType, left=None, top=None):
    pad = {'dimensions_mm': [0, 0, 0], 
           'cost': {'amount': -1, 'unit': 'usd'}, 
           'rating': {}, 
           'offset_mm': [0, 0],
           'grid': config[padType]['grid'],
           'unit': {'dimensions_mm': [0, 0, 0],
                    'spacing_mm': [0, 0, 0]}}
    unit = config[padType]['unit']
    grid = config[padType]['grid']
    
    pad['unit_count'] = grid[0] * grid[1]
                               
    # produce dimensions
    # unit dimensions
    if 'dimensions_with_space_mm' in unit.keys():
        dimensions_with_space_mm = copy.deepcopy(unit['dimensions_with_space_mm']) # needs a deepcopy to avoid overwriting unit when updating pad
    else:    
        dimensions_with_space_mm = [feetToMillimeters(unit['dimensions_with_space_ft'][0]), 
                                    feetToMillimeters(unit['dimensions_with_space_ft'][1]), 
                                    feetToMillimeters(unit['dimensions_with_space_ft'][2])]
    if 'dimensions_mm' in unit.keys():
        dimensions_mm = unit['dimensions_mm']
    else:
        dimensions_mm = [feetToMillimeters(unit['dimensions_ft'][0]),
                        feetToMillimeters(unit['dimensions_ft'][1]),
                        feetToMillimeters(unit['dimensions_ft'][2])]
    spacing_mm = [(dimensions_with_space_mm[0] - dimensions_mm[0]), 
                  (dimensions_with_space_mm[1] - dimensions_mm[1]), 
                  (dimensions_with_space_mm[2] - dimensions_mm[2])]
    pad['unit']['dimensions_mm'] = dimensions_mm
    pad['unit']['spacing_mm'] = spacing_mm

    # pad dimensions
    for count in range(grid[0]): # add all cols
        pad['dimensions_mm'][0] += dimensions_with_space_mm[0]
    for count in range(grid[1]): # add all rows
        pad['dimensions_mm'][1] += dimensions_with_space_mm[1]
    pad['dimensions_mm'][0] += spacing_mm[0]
    pad['dimensions_mm'][1] += spacing_mm[1]
    
    # add building area in square meters
    pad['area'] = {'amount': xymm2sqm(pad['dimensions_mm']), 'unit': 'sqm'}

    if 'cost' in unit.keys():
        # add costs
        pad['cost']['amount'] += unit['cost']['amount'] * pad['unit_count']
    
    if 'rating' in unit.keys():
        # cell cost
        pad['rating']['rating'] = unit['rating']['rating'] * pad['unit_count']
        pad['rating']['unit'] = 'kWe'

    # concrete pad cost based on square meters
    # pad['cost']['amount'] += pad['area']['amount'] * config['general']['pad']['cost_per_m2']['amount']

    # add offset from NW corner
    pad['offset_mm'][0] += config['general']['spacing_mm']
    pad['offset_mm'][1] += config['general']['spacing_mm']
    if left is not None:
        pad['offset_mm'][0] += left['offset_mm'][0] + left['dimensions_mm'][0]

    with open('{}Pad.json'.format(padType), 'w') as jsonfile:
        json.dump(pad, jsonfile, indent=4)
        
    return pad, unit

def makeLandPlot(config):
    land = {'dimensions_mm': [0, 0, 0], 
            'cost': {'amount': -1, 'unit': 'usd'}, 
                     'offset_mm': [0, 0]}
    
    print(coolingPad['dimensions_mm'][0], fuelCellBuilding['dimensions_mm'][0], inverterPad['dimensions_mm'][0], 
          transformerPad['dimensions_mm'][0] + config['general']['spacing_mm'])
    land['dimensions_mm'][0] = coolingPad['dimensions_mm'][0] +                                 fuelCellBuilding['dimensions_mm'][0] +                                 inverterPad['dimensions_mm'][0] +                                 transformerPad['dimensions_mm'][0] +                                 5 * config['general']['spacing_mm']
    print(land['dimensions_mm'][0])
    land['dimensions_mm'][1] = max(coolingPad['dimensions_mm'][1],
                                   fuelCellBuilding['dimensions_mm'][1],
                                   inverterPad['dimensions_mm'][1],
                                   transformerPad['dimensions_mm'][1]) + \
                                2 * config['general']['spacing_mm']
    
    land['area'] = {'amount': sqm2acres(xymm2sqm(land['dimensions_mm'])), 'unit': 'acre'}

    land['cost']['amount'] = config['general']['land']['cost_per_acre']['amount'] * land['area']['amount']

    with open('land.json', 'w') as jsonfile:
        json.dump(land, jsonfile, indent=4)
    return land


# ## Make Configurations for the Fuel Cell Building, All The Pads, and the Land

# In[671]:


with open("config.toml","rb") as toml:
    config = tomllib.load(toml)

coolingPad, pumps = makePad(config, 'cooling')
print(json.dumps(coolingPad, indent=4))

fuelCellBuilding, racks = makeFuelCellBuilding(config)
print(json.dumps(fuelCellBuilding, indent=4))

inverterPad, inverter = makePad(config, 'inverter', left=fuelCellBuilding)
print(json.dumps(inverterPad, indent=4))

transformerPad, transformer = makePad(config, 'transformer', left=inverterPad)
print(json.dumps(transformerPad, indent=4))

landPlot = makeLandPlot(config)
print(json.dumps(landPlot, indent=4))

config['fuel']['rack'] = racks
with open('parameters.json', 'w') as jsonfile:
    json.dump(config, jsonfile, indent=4)


# ## Make Geometries and Plot

# In[667]:


import geopandas as gpd
import matplotlib.pyplot as plt
import shapely

def metadata_mm2Rectangle_m(structure):
    # convert to meters
    dims = list(np.array(structure['dimensions_mm'])/1000)
    offset = list(np.array(structure['offset_mm'])/1000)
    # box definition of polygon (sufficient here)
    # xmin, ymin, xmax, ymax
    # print(offset, dims)
    poly = shapely.box(offset[0], dims[1]+offset[1], dims[0]+offset[0], offset[1])
    # direct definition of polygon
    # poly = shapely.Polygon([(offset[0], offset[1]), 
    #                         (offset[0], dims[1]+offset[1]), 
    #                         (dims[0]+offset[0], dims[1]+offset[1]), 
    #                         (dims[0]+offset[0], offset[1])])
    return poly

def addFuelRacksWithCells(racks):
    for rackX in range(racks['grid_racks'][0]):
        for rackY in range(racks['grid_racks'][1]):
            rack = {'dimensions_mm': racks['dimensions_mm'],
                    'spacing_mm': racks['spacing_mm'],
                    'offset_mm': [0, 0]}
            rack['offset_mm'][0] = fuelCellBuilding['offset_mm'][0] + rack['spacing_mm'] +                                 rackX * (rack['dimensions_mm'][0] + rack['spacing_mm'])
            rack['offset_mm'][1] = fuelCellBuilding['offset_mm'][1] + rack['spacing_mm'] +                                 rackY * (rack['dimensions_mm'][1] + rack['spacing_mm'])
            polys.append(metadata_mm2Rectangle_m(rack))
            colors.append('#aaaaaa')
            
            for cellX in range(racks['grid_per_rack'][0]):
                for cellY in range(racks['grid_per_rack'][1]):
                    cell = {'dimensions_mm': racks['cell']['dimensions_mm'],
                            'spacing_mm': racks['cell']['spacing_mm'],
                            'offset_mm': [0, 0]}
                    cell['offset_mm'][0] = rack['offset_mm'][0] + cell['spacing_mm'][0] +                                         cellX * (cell['dimensions_mm'][0] + cell['spacing_mm'][0])
                    cell['offset_mm'][1] = rack['offset_mm'][1] + cell['spacing_mm'][1] +                                         cellY * (cell['dimensions_mm'][1] + cell['spacing_mm'][1])
                    polys.append(metadata_mm2Rectangle_m(cell))
                    colors.append('#0088ff')

def addUnits(unitPad):
    for unitX in range(unitPad['grid'][0]):
        for unitY in range(unitPad['grid'][1]):
            unit = unitPad['unit']
            unit['offset_mm'] = [0, 0]
            unit['offset_mm'][0] = unitPad['offset_mm'][0] + unit['spacing_mm'][0] +                                    unitX * (unit['dimensions_mm'][0] + unit['spacing_mm'][0])
            unit['offset_mm'][1] = unitPad['offset_mm'][1] + unit['spacing_mm'][1] +                                    unitY * (unit['dimensions_mm'][1] + unit['spacing_mm'][1])
            polys.append(metadata_mm2Rectangle_m(unit))
            colors.append('#aaaaaa')


polys = [metadata_mm2Rectangle_m(landPlot), metadata_mm2Rectangle_m(coolingPad), 
         metadata_mm2Rectangle_m(fuelCellBuilding), metadata_mm2Rectangle_m(inverterPad),
         metadata_mm2Rectangle_m(transformerPad)]
colors = ['#aadd99', 'teal', 'white', '#999900', '#990000']

addFuelRacksWithCells(racks)
addUnits(coolingPad)
addUnits(inverterPad)
addUnits(transformerPad)

polys = gpd.GeoSeries(polys)
polys.plot(color=colors, figsize=[20,20])

# print(json.dumps(racks, indent=4))


# In[665]:


a = ['col']
print(a*3)


# In[666]:


(28041.6 - 24*630)/25.0


# In[ ]:




