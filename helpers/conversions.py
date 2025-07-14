import json

def feetToMillimeters(ft):
    return ft * 304.8

def inchesToMillimeters(inch):
    return inch * 25.4

def xymm2sqm(dims_mm):
    """Converts to x,y dimensions in mm to square meters"""
    return float(dims_mm[0] * dims_mm[1]) / 1000000

def sqm2acres(sqm):
    return sqm * 0.00024710538

def sqm_to_sqft(area_sqm):
    """
    Convert area from square meters to square feet.
    """
    return area_sqm * 10.7639

def m_to_ft(ft):
    """
    Convert meters to feet.
    """
    return ft * 3.28084