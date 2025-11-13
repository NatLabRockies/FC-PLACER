"""
File: conversions.py
Author: Andy Berres
Date: June 2025
Description: Helper functions for various conversions between units.
"""

import json


def in2mm(inch):
    """
    Converts from inches to millimeters.

    Args:
        in (num): dimensions in inches

    Returns:
        num: dimensions in millimeters
    """

    return inch * 25.4


def ft2mm(ft):
    """
    Converts from feet to millimeters.

    Args:
        ft (num): dimensions in feet

    Returns:
        num: dimensions in millimeters
    """

    return ft * 304.8


def m2ft(ft):
    """
    Convert meters to feet.

    Args:
        m [num]: value in meters

    Returns:
        num: value in feet
    """
    return ft * 3.28084


def sqft2sqmm(area_sqft):
    """
    Converts from square feet to square millimeters.

    Args:
        area_sqft (num): area in square feet

    Returns:
        num: area in square millimeters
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


def sqm2sqft(area_sqm):
    """
    Convert area from square meters to square feet.

    Args:
        area_sqm [num]: area in square meters

    Returns:
        num: area in square feet
    """
    return area_sqm * 10.7639


def sqm2acres(sqm):
    """
    Convert area from square meters to acres.

    Args:
        area_sqm [num]: area in square meters

    Returns:
        num: area in acres
    """
    return sqm * 0.00024710538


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
        meters['dimensions_m'] = [ft2mm(x)/1000 for x in config['dimensions_ft']]
    elif 'dimensions_mm' in config:
        meters['dimensions_m'] = [x / 1000 for x in config['dimensions_mm']]
    if 'spacing_ft' in config:
        meters['spacing_m'] = [ft2mm(x)/1000 for x in config['spacing_ft']]
    elif 'spacing_mm' in config:
        if isinstance(config['spacing_mm'], list):
            meters['spacing_m'] = [x / 1000 for x in config['spacing_mm']]
        else:
            meters['spacing_m'] = config['spacing_mm']/1000
    if 'spacing_to_building_mm' in config:
        meters['spacing_to_building_m'] = config['spacing_to_building_mm']/1000

    return meters